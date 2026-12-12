from contextlib import contextmanager
from backend.main import app
from backend.security import current_user
from backend.services import booking

def test_bookings_require_auth(client):
    response=client.post("/api/bookings",json={"event_id":1,"seats":[1]})
    assert response.status_code==401

def test_duplicate_seats_rejected(client):
    app.dependency_overrides[current_user]=lambda:{"id":1}
    try:
        assert client.post("/api/bookings",json={"event_id":1,"seats":[1,1]}).status_code==422
    finally:
        app.dependency_overrides.clear()

def test_reservation_conflict_does_not_insert(client,monkeypatch):
    class Cursor:
        def execute(self,query,params):
            assert "INSERT" not in query
            self.query=query
        def fetchone(self):
            if "event_cancellations" in self.query: return None
            return {"capacity":10,"price_paise":500,"archived":0,"open":1}
        def fetchall(self):
            return [{"seat":1}]
    @contextmanager
    def fake_transaction():
        yield Cursor()
    monkeypatch.setattr(booking,"transaction",fake_transaction)
    app.dependency_overrides[current_user]=lambda:{"id":1}
    try:
        response=client.post("/api/bookings",json={"event_id":1,"seats":[1]})
        assert response.status_code==409
    finally:
        app.dependency_overrides.clear()
