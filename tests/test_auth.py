from backend.security import password_hash,password_matches,otp_hash

def test_password_hash():
    a=password_hash("correct horse battery")
    b=password_hash("correct horse battery")
    assert a!=b
    assert password_matches("correct horse battery",a)
    assert not password_matches("incorrect password",a)

def test_otp_hash_binds_challenge(monkeypatch):
    monkeypatch.setenv("APP_SECRET","test-only-secret-that-is-long-enough")
    assert otp_hash("a","123456")!=otp_hash("b","123456")

def test_bad_otp_rejected(client):
    assert client.post("/api/auth/verify",json={"challenge":"bad","code":"123456"}).status_code==422

def test_auth_required(client):
    assert client.get("/api/auth/me").status_code==401
