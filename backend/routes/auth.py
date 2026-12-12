import hmac
import secrets
import smtplib

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from mysql.connector import IntegrityError

from ..db import transaction
from ..schemas import Credentials, OtpInput
from ..security import (
    SESSION_COOKIE, SESSION_HOURS, clear_session_cookie, current_user,
    otp_hash, password_hash, password_matches, set_session_cookie, token_hash,
)
from ..services.otp import send_code

router = APIRouter(prefix="/auth")
dummy_password_hash = password_hash("not a usable account password")
VERIFY_EMAIL = "verify_email"
ADMIN_LOGIN = "admin_login"


def create_session(db, user_id):
    token = secrets.token_urlsafe(32)
    db.execute("""INSERT INTO sessions(token_hash,user_id,expires_at)
                  VALUES (%s,%s,UTC_TIMESTAMP()+INTERVAL %s HOUR)""",
               (token_hash(token),user_id,SESSION_HOURS))
    return token


def issue_code(user_id, email, purpose):
    challenge = secrets.token_hex(16)
    code = f"{secrets.randbelow(1000000):06d}"
    with transaction() as db:
        # Match verify()'s lock order: user first, then challenge.
        db.execute("SELECT id FROM users WHERE id=%s FOR UPDATE", (user_id,))
        db.fetchone()
        db.execute("""SELECT id FROM otp_challenges WHERE user_id=%s
                      AND created_at>UTC_TIMESTAMP()-INTERVAL 60 SECOND LIMIT 1""", (user_id,))
        if db.fetchone():
            raise HTTPException(429, "Wait a minute before requesting another code.")
        db.execute("UPDATE otp_challenges SET consumed=TRUE WHERE user_id=%s AND consumed=FALSE", (user_id,))
        db.execute("""INSERT INTO otp_challenges(id,user_id,code_hash,purpose,expires_at)
                      VALUES (%s,%s,%s,%s,UTC_TIMESTAMP()+INTERVAL 5 MINUTE)""",
                   (challenge,user_id,otp_hash(challenge,code),purpose))
    try:
        send_code(email, code)
    except (RuntimeError, OSError, smtplib.SMTPException):
        with transaction() as db:
            db.execute("DELETE FROM otp_challenges WHERE id=%s", (challenge,))
        raise HTTPException(503, "Email unavailable. Once SMTP works, sign in to request a new code.")
    return {"status":"otp_required", "challenge":challenge, "purpose":purpose}


@router.post("/register", status_code=201)
def register(body: Credentials):
    encoded = password_hash(body.password)
    try:
        with transaction() as db:
            db.execute("INSERT INTO users(email,password_hash) VALUES(%s,%s)", (body.email,encoded))
            user_id = db.lastrowid
    except IntegrityError as ex:
        if ex.errno != 1062:
            raise
        raise HTTPException(409, "Account already exists. Sign in to continue.") from ex
    return issue_code(user_id, body.email, VERIFY_EMAIL)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response):
    with transaction() as db:
        db.execute("SELECT id,password_hash,role,email_verified_at FROM users WHERE email=%s", (body.email,))
        user = db.fetchone()
    if not password_matches(body.password, user["password_hash"] if user else dummy_password_hash) or not user:
        raise HTTPException(401, "Incorrect email or password.")
    if user["role"] == "admin":
        return issue_code(user["id"], body.email, ADMIN_LOGIN)
    if user["email_verified_at"] is None:
        return issue_code(user["id"], body.email, VERIFY_EMAIL)
    with transaction() as db:
        token = create_session(db,user["id"])
    set_session_cookie(request,response,token)
    return {"status":"signed_in"}


@router.post("/verify")
def verify(body: OtpInput, request: Request, response: Response):
    failure = False
    token = None
    with transaction() as db:
        db.execute("SELECT user_id FROM otp_challenges WHERE id=%s", (body.challenge,))
        owner = db.fetchone()
        if not owner:
            raise HTTPException(400, "Code expired or unavailable. Sign in for a new code.")
        db.execute("SELECT role FROM users WHERE id=%s FOR UPDATE", (owner["user_id"],))
        user = db.fetchone()
        db.execute("""SELECT user_id,code_hash,purpose,attempts,consumed,expires_at>UTC_TIMESTAMP() AS valid
                      FROM otp_challenges WHERE id=%s FOR UPDATE""", (body.challenge,))
        row = db.fetchone()
        if not row or row["consumed"] or not row["valid"] or row["attempts"] >= 5:
            raise HTTPException(400, "Code expired or unavailable. Sign in for a new code.")
        expected = ADMIN_LOGIN if user["role"] == "admin" else VERIFY_EMAIL
        if row["purpose"] != expected:
            raise HTTPException(400, "Code expired or unavailable. Sign in for a new code.")
        if not hmac.compare_digest(row["code_hash"],otp_hash(body.challenge,body.code)):
            db.execute("UPDATE otp_challenges SET attempts=attempts+1 WHERE id=%s", (body.challenge,))
            failure = True
        else:
            db.execute("UPDATE otp_challenges SET consumed=TRUE WHERE id=%s", (body.challenge,))
            if row["purpose"] == VERIFY_EMAIL:
                db.execute("""UPDATE users SET email_verified_at=COALESCE(email_verified_at,UTC_TIMESTAMP())
                              WHERE id=%s AND role='customer'""", (row["user_id"],))
            else:
                token = create_session(db,row["user_id"])
    if failure:
        raise HTTPException(400, "Incorrect code.")
    if token:
        set_session_cookie(request,response,token)
        return {"status":"signed_in"}
    return {"status":"email_verified"}


@router.get("/me")
def me(response: Response, user=Depends(current_user)):
    response.headers["Cache-Control"] = "no-store"
    return user


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with transaction() as db:
            db.execute("DELETE FROM sessions WHERE token_hash=%s", (token_hash(token),))
    clear_session_cookie(request,response)
    return {"signed_out": True}
