"""Regression tests for history across sessions, against a fresh SQL fixture."""
from contextlib import contextmanager

import pytest

from backend.routes import admin, bookings, events
from backend.services import booking, show_cancellation
from test_signup_sessions import ADMIN,CUSTOMER,WRITE,auth_store,register_verified


@pytest.fixture
def bookings_store(auth_store,monkeypatch):
    db,_=auth_store
    db.executescript("""
        CREATE TABLE events(id INTEGER PRIMARY KEY,title TEXT,city TEXT,capacity INTEGER,
                            price_paise INTEGER,archived BOOLEAN DEFAULT FALSE,starts_at TEXT, description TEXT DEFAULT '');
        CREATE TABLE bookings(id INTEGER PRIMARY KEY,event_id INTEGER,user_id INTEGER,
                              seats_json TEXT,total_paise INTEGER,canceled BOOLEAN DEFAULT FALSE,
                              hidden BOOLEAN DEFAULT FALSE);
        CREATE TABLE reserved_seats(event_id INTEGER,seat INTEGER,booking_id INTEGER,
                                    PRIMARY KEY(event_id,seat));
        CREATE TABLE event_cancellations(event_id INTEGER PRIMARY KEY,reason TEXT NOT NULL);
        CREATE TABLE cancellation_notices(event_id INTEGER,user_id INTEGER,sent_at TEXT,
                                          PRIMARY KEY(event_id,user_id));
        INSERT INTO events(id,title,city,capacity,price_paise,archived,starts_at) VALUES (1,'Upcoming show','Mohali',8,29900,FALSE,'2099-01-01 00:00:00');
        INSERT INTO events(id,title,city,capacity,price_paise,archived,starts_at) VALUES (2,'Past show','Chandigarh',8,29900,FALSE,'2000-01-01 00:00:00');
    """)

    class Cursor:
        def execute(self,statement,params=()):
            sql=statement.replace(" FOR UPDATE","").replace("UTC_TIMESTAMP()","CURRENT_TIMESTAMP").replace("%s","?")
            sql=sql.replace("CONCAT(DATE_FORMAT(e.starts_at,'%Y-%m-%dT%H:%i:%S'),'Z')",
                            "replace(e.starts_at,' ','T') || 'Z'")
            self.cursor=db.execute(sql,params)

        def executemany(self,statement,params):
            self.cursor=db.executemany(statement.replace("%s","?"),params)

        @property
        def lastrowid(self):
            return self.cursor.lastrowid

        @property
        def rowcount(self):
            return self.cursor.rowcount

        def fetchone(self):
            row=self.cursor.fetchone()
            return dict(row) if row else None

        def fetchall(self):
            return [dict(row) for row in self.cursor.fetchall()]

    @contextmanager
    def transaction():
        try:
            yield Cursor()
            db.commit()
        except BaseException:
            db.rollback()
            raise

    monkeypatch.setattr(bookings,"transaction",transaction)
    monkeypatch.setattr(booking,"transaction",transaction)
    for module in (admin, events, show_cancellation):
        monkeypatch.setattr(module,"transaction",transaction)
    return db


def sign_in(client):
    assert client.post("/api/auth/login",json=CUSTOMER).json()=={"status":"signed_in"}


def test_hidden_booking_can_be_cancelled_and_restored_after_sign_in(client,auth_store,bookings_store):
    register_verified(client,auth_store)
    sign_in(client)
    created=client.post("/api/bookings",json={"event_id":1,"seats":[1]},headers=WRITE)
    assert created.status_code==201
    booking_id=created.json()["id"]
    base=f"/api/bookings/{booking_id}"
    assert client.post(base+"/hide",headers=WRITE).status_code==200
    assert bookings_store.execute("SELECT COUNT(*) FROM reserved_seats").fetchone()[0]==1
    assert client.post("/api/auth/logout",headers=WRITE).status_code==200
    assert client.get("/api/bookings?visibility=hidden").status_code==401
    sign_in(client)
    assert client.get("/api/bookings").json()==[]
    hidden=client.get("/api/bookings?visibility=hidden").json()
    assert [(row["id"],row["can_cancel"]) for row in hidden]==[(booking_id,1)]
    assert client.post(base+"/cancel",headers=WRITE).status_code==200
    assert bookings_store.execute("SELECT COUNT(*) FROM reserved_seats").fetchone()[0]==0
    assert client.post(base+"/restore",headers=WRITE).status_code==200
    assert client.get("/api/bookings?visibility=hidden").json()==[]
    assert client.get("/api/bookings").json()[0]["canceled"]==1


def test_past_booking_remains_in_history_and_other_account_cannot_restore(client,auth_store,bookings_store):
    register_verified(client,auth_store)
    sign_in(client)
    user=client.get("/api/auth/me").json()["id"]
    bookings_store.execute("INSERT INTO bookings VALUES(51,2,?,'[1]',29900,FALSE,FALSE)",(user,))
    bookings_store.commit()
    row=client.get("/api/bookings").json()[0]
    assert row["id"]==51 and not row["upcoming"] and not row["can_cancel"]
    assert client.post("/api/bookings/51/cancel",headers=WRITE).status_code==409
    assert client.post("/api/bookings/51/hide",headers=WRITE).status_code==200
    assert client.post("/api/auth/logout",headers=WRITE).status_code==200
    admin=client.post("/api/auth/login",json=ADMIN).json()
    assert client.post("/api/auth/verify",json={"challenge":admin["challenge"],"code":auth_store[1][ADMIN["email"]]}).status_code==200
    assert client.get("/api/bookings?visibility=hidden").json()==[]
    assert client.post("/api/bookings/51/restore",headers=WRITE).status_code==404
