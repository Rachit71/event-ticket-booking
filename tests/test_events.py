from backend.routes import events
from contextlib import contextmanager

def test_search_and_filter(client,monkeypatch):
    class Cursor:
        def execute(self,query,params):
            assert params==("%Music%","%Music%","Mohali","Mohali")
        def fetchall(self):
            return [{"id":1,"title":"Music Night","city":"Mohali","remaining":4}]
    @contextmanager
    def fake_transaction():
        yield Cursor()
    monkeypatch.setattr(events,"transaction",fake_transaction)
    response=client.get("/api/events",params={"q":"Music","city":"Mohali"})
    assert response.status_code==200
    assert response.json()[0]["title"]=="Music Night"
