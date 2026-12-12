from backend.main import app
from backend.security import current_user

def test_non_admin_cannot_list_private_events(client):
    app.dependency_overrides[current_user]=lambda:{"id":1,"role":"customer"}
    try:
        assert client.get("/api/admin/events").status_code==403
    finally:
        app.dependency_overrides.clear()
