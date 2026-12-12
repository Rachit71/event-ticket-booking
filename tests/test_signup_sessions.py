"""Exercise the auth API against a fresh SQL fixture. SMTP is captured, not sent."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import re
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend import security
from backend.main import app
from backend.routes import auth

PASSWORD = "fixture-only-password"
ADMIN = {"email":"admin@example.test","password":PASSWORD}
CUSTOMER = {"email":"guest@example.test","password":PASSWORD}
WRITE = {"X-Ticket-Desk":"1"}


@pytest.fixture
def auth_store(monkeypatch):
    db=sqlite3.connect(":memory:",check_same_thread=False)
    db.row_factory=sqlite3.Row
    db.executescript("""
        CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password_hash TEXT,
                           role TEXT DEFAULT 'customer',email_verified_at TEXT);
        CREATE TABLE otp_challenges(id TEXT PRIMARY KEY,user_id INTEGER,code_hash TEXT,purpose TEXT,
                                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,expires_at TEXT,
                                    attempts INTEGER DEFAULT 0,consumed INTEGER DEFAULT 0);
        CREATE TABLE sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER,expires_at TEXT);
    """)
    db.execute("INSERT INTO users(email,password_hash,role) VALUES (?,?,?)",
               (ADMIN["email"],security.password_hash(PASSWORD),"admin"))
    db.commit()

    class Cursor:
        def execute(self,sql,params):
            sql=sql.replace(" FOR UPDATE","")
            sql=sql.replace("CONCAT(DATE_FORMAT(s.expires_at,'%Y-%m-%dT%H:%i:%S'),'Z')",
                            "replace(s.expires_at,' ','T') || 'Z'")
            sql=re.sub(r"UTC_TIMESTAMP\(\)([+-])INTERVAL ([0-9]+|%s) (SECOND|MINUTE|HOUR)",
                       lambda m:"datetime('now', "+(f"'{m[1]}' || %s || ' hours'" if m[2]=="%s"
                                                  else f"'{m[1]}{m[2]} {m[3].lower()}s'")+")",sql)
            self.cursor=db.execute(sql.replace("UTC_TIMESTAMP()","CURRENT_TIMESTAMP").replace("%s","?"),params)
            self.lastrowid=self.cursor.lastrowid

        def fetchone(self):
            row=self.cursor.fetchone()
            return dict(row) if row is not None else None

    @contextmanager
    def transaction():
        try:
            yield Cursor()
            db.commit()
        except BaseException:
            db.rollback()
            raise

    outbox={}
    monkeypatch.setenv("APP_SECRET","fixture-secret-not-a-real-credential-123")
    monkeypatch.setattr(auth,"transaction",transaction)
    monkeypatch.setattr(security,"transaction",transaction)
    monkeypatch.setattr(auth,"send_code",lambda email,code: outbox.update({email:code}))
    yield db,outbox
    db.close()


def register_verified(client,auth_store):
    _,outbox=auth_store
    reply=client.post("/api/auth/register",json=CUSTOMER)
    assert reply.status_code==201
    pending=reply.json()
    assert pending["purpose"]=="verify_email"
    assert client.get("/api/auth/me").status_code==401
    body={"challenge":pending["challenge"],"code":outbox[CUSTOMER["email"]]}
    verify=client.post("/api/auth/verify",json=body)
    assert verify.json()=={"status":"email_verified"}
    assert "set-cookie" not in verify.headers
    assert client.post("/api/auth/verify",json=body).status_code==400


def test_customer_verifies_once_then_password_only_with_24h_cookie(client,auth_store):
    db,outbox=auth_store
    register_verified(client,auth_store)
    outbox.clear()
    assert client.post("/api/auth/login",json={**CUSTOMER,"password":"wrong-password"}).status_code==401
    login=client.post("/api/auth/login",json=CUSTOMER)
    assert login.json()=={"status":"signed_in"}
    assert not outbox
    cookie=login.headers["set-cookie"]
    for value in ("HttpOnly","Max-Age=86400","SameSite=lax","Path=/api"):
        assert value in cookie
    me=client.get("/api/auth/me")
    assert me.json()["email"]==CUSTOMER["email"]
    assert me.headers["cache-control"]=="no-store"
    remaining=datetime.fromisoformat(me.json()["expires_at"])-datetime.now(timezone.utc)
    assert timedelta(hours=23,minutes=59)<remaining<=timedelta(hours=24)
    assert db.execute("SELECT token_hash FROM sessions").fetchone()[0]!=client.cookies[security.SESSION_COOKIE]
    assert client.post("/api/auth/logout").status_code==403
    assert client.post("/api/auth/logout",headers={**WRITE,"Origin":"https://unrelated.example"}).status_code==403
    assert client.post("/api/auth/logout",headers=WRITE).status_code==200
    assert client.get("/api/auth/me").status_code==401
    assert db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]==0


def test_admin_requires_otp_before_session(client,auth_store):
    _,outbox=auth_store
    login=client.post("/api/auth/login",json=ADMIN)
    assert login.json()["purpose"]=="admin_login"
    assert "set-cookie" not in login.headers
    challenge=login.json()["challenge"]
    actual=outbox[ADMIN["email"]]
    wrong="111111" if actual!="111111" else "999999"
    assert client.post("/api/auth/verify",json={"challenge":challenge,"code":wrong}).status_code==400
    assert client.get("/api/auth/me").status_code==401
    verified=client.post("/api/auth/verify",json={"challenge":challenge,"code":actual})
    assert verified.json()=={"status":"signed_in"}
    assert client.get("/api/auth/me").json()["role"]=="admin"


def test_existing_customer_and_expired_session(client,auth_store):
    db,outbox=auth_store
    db.execute("INSERT INTO users(email,password_hash) VALUES (?,?)",(CUSTOMER["email"],security.password_hash(PASSWORD)))
    db.commit()
    login=client.post("/api/auth/login",json=CUSTOMER)
    assert login.json()["purpose"]=="verify_email"
    assert client.get("/api/auth/me").status_code==401
    assert client.post("/api/auth/login",json=CUSTOMER).status_code==429
    assert client.post("/api/auth/verify",json={"challenge":login.json()["challenge"],
                       "code":outbox[CUSTOMER["email"]]}).json()=={"status":"email_verified"}
    assert client.post("/api/auth/login",json=CUSTOMER).json()=={"status":"signed_in"}
    db.execute("UPDATE sessions SET expires_at='2000-01-01'")
    db.commit()
    assert client.get("/api/auth/me").status_code==401


def test_https_cookie_has_secure_flag(auth_store):
    db,_=auth_store
    db.execute("INSERT INTO users(email,password_hash,email_verified_at) VALUES (?,?,CURRENT_TIMESTAMP)",
               (CUSTOMER["email"],security.password_hash(PASSWORD)))
    db.commit()
    with TestClient(app,base_url="https://tickets.example") as https:
        login=https.post("/api/auth/login",json=CUSTOMER)
        assert "Secure" in login.headers["set-cookie"]
        assert https.get("/api/auth/me").json()["role"]=="customer"


def test_bad_registration_code_is_limited_and_does_not_activate(client,auth_store):
    db,outbox=auth_store
    pending=client.post("/api/auth/register",json=CUSTOMER).json()
    actual=outbox[CUSTOMER["email"]]
    bad="123456" if actual!="123456" else "654321"
    for _ in range(5):
        assert client.post("/api/auth/verify",json={"challenge":pending["challenge"],"code":bad}).status_code==400
    rejected=client.post("/api/auth/verify",json={"challenge":pending["challenge"],"code":actual})
    assert rejected.status_code==400
    assert db.execute("SELECT email_verified_at FROM users WHERE email=?",(CUSTOMER["email"],)).fetchone()[0] is None
    assert client.get("/api/auth/me").status_code==401
