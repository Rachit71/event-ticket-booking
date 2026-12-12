import smtplib
from backend.services import show_cancellation
from test_history_recovery import bookings_store, sign_in
from test_signup_sessions import ADMIN, CUSTOMER, WRITE, auth_store, register_verified

def login_admin(client, auth_store):
    assert client.post("/api/auth/logout",headers=WRITE).status_code==200
    challenge=client.post("/api/auth/login",json=ADMIN).json()["challenge"]
    assert client.post("/api/auth/verify",json={"challenge":challenge,"code":auth_store[1][ADMIN["email"]]}).status_code==200

def test_cancel_show_releases_seats_notifies_once_and_keeps_history(client,auth_store,bookings_store,monkeypatch):
    sent=[]
    monkeypatch.setattr(show_cancellation,"send_notice",lambda *args:sent.append(args))
    register_verified(client,auth_store)
    sign_in(client)
    base="/api/admin/events/1"
    assert client.post(base+"/cancel",json={"reason":"Venue closed"},headers=WRITE).status_code==403
    for seat in (1,2):
        assert client.post("/api/bookings",json={"event_id":1,"seats":[seat]},headers=WRITE).status_code==201
    login_admin(client,auth_store)
    assert client.delete(base,headers=WRITE).status_code==409
    assert client.post(base+"/cancel",json={"reason":"   "},headers=WRITE).status_code==422
    result=client.post(base+"/cancel",json={"reason":" Venue closed "},headers=WRITE)
    assert result.json()=={"bookings_cancelled":2,"emails_sent":1,"emails_pending":0}
    assert sent==[(CUSTOMER["email"],"Upcoming show","Venue closed")]
    assert bookings_store.execute("SELECT COUNT(*) FROM reserved_seats").fetchone()[0]==0
    assert client.get("/api/events/1").status_code==404
    assert client.get("/api/events").json()==[]
    assert client.post("/api/bookings",json={"event_id":1,"seats":[1]},headers=WRITE).status_code==409
    assert client.post(base+"/cancel",json={"reason":"Duplicate"},headers=WRITE).status_code==409
    assert client.post(base+"/retry-notices",headers=WRITE).json()=={"emails_sent":0,"emails_pending":0}
    assert len(sent)==1
    assert client.delete(base,headers=WRITE).json()=={"archived":True}
    assert client.post("/api/auth/logout",headers=WRITE).status_code==200
    sign_in(client)
    rows=client.get("/api/bookings/history").json()
    assert len(rows)==2 and all(r["canceled"] and r["archived"] and not r["can_cancel"] and r["cancellation_reason"]=="Venue closed" for r in rows)

def test_smtp_failure_leaves_notice_pending_and_retry_unlocks_delete(client,auth_store,bookings_store,monkeypatch):
    register_verified(client,auth_store)
    sign_in(client)
    assert client.post("/api/bookings",json={"event_id":1,"seats":[1]},headers=WRITE).status_code==201
    login_admin(client,auth_store)
    def failed(*args):
        raise smtplib.SMTPException("test failure")
    monkeypatch.setattr(show_cancellation,"send_notice",failed)
    base="/api/admin/events/1"
    result=client.post(base+"/cancel",json={"reason":"Schedule change"},headers=WRITE)
    assert result.json()=={"bookings_cancelled":1,"emails_sent":0,"emails_pending":1}
    admin_rows=client.get("/api/admin/events").json()
    assert next(r for r in admin_rows if r["id"]==1)["emails_pending"]==1
    assert bookings_store.execute("SELECT COUNT(*) FROM reserved_seats").fetchone()[0]==0
    assert client.delete(base,headers=WRITE).status_code==409
    sent=[]
    monkeypatch.setattr(show_cancellation,"send_notice",lambda *args:sent.append(args))
    assert client.post(base+"/retry-notices",headers=WRITE).json()=={"emails_sent":1,"emails_pending":0}
    assert client.delete(base,headers=WRITE).json()=={"archived":True}
    assert len(sent)==1
