import hashlib
import hmac
import secrets
import os
from fastapi import Depends, HTTPException, Request, Response
from .config import required
from .db import transaction

SESSION_COOKIE = "ticket_desk_session"
SESSION_HOURS = 24
SESSION_SECONDS = SESSION_HOURS * 60 * 60


def secure_cookie(request: Request):
    return request.url.scheme == "https" or os.getenv("COOKIE_SECURE", "").lower() in ("1", "true")


def set_session_cookie(request: Request, response: Response, token: str):
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                        secure=secure_cookie(request), samesite="lax", path="/api")
    response.headers["Cache-Control"] = "no-store"


def clear_session_cookie(request: Request, response: Response):
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=secure_cookie(request),
                           samesite="lax", path="/api")
    response.headers["Cache-Control"] = "no-store"

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return f"{salt}:{digest.hex()}"

def password_matches(password, encoded):
    return hmac.compare_digest(password_hash(password, encoded.split(":")[0]), encoded)

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def otp_hash(challenge, code):
    secret = required("APP_SECRET")
    if len(secret) < 32:
        raise RuntimeError("APP_SECRET must be at least 32 characters")
    return hmac.new(secret.encode(), f"{challenge}:{code}".encode(), hashlib.sha256).hexdigest()

def current_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(401, "Sign in first.")
    with transaction() as db:
        db.execute("""SELECT u.id,u.email,u.role,
                      CONCAT(DATE_FORMAT(s.expires_at,'%Y-%m-%dT%H:%i:%S'),'Z') AS expires_at
                      FROM sessions s JOIN users u ON u.id=s.user_id
                      WHERE s.token_hash=%s AND s.expires_at>UTC_TIMESTAMP()
                      AND (u.role='admin' OR u.email_verified_at IS NOT NULL)""", (token_hash(token),))
        user = db.fetchone()
    if not user:
        raise HTTPException(401, "Session expired. Sign in again.")
    return user

def admin_user(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required.")
    return user
