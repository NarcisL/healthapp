from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _register(username):
    r = client.post("/auth/register",
                    json={"username": username, "password": "secret123", "confirm_password": "secret123"})
    return r.json()["access_token"]


def test_register_then_login():
    import uuid
    u = f"tester_{uuid.uuid4().hex[:10]}"
    r = client.post("/auth/register", json={"username": u, "password": "secret123", "confirm_password": "secret123"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    lg = client.post("/auth/login", json={"username": u, "password": "secret123"})
    assert lg.status_code == 200


def test_duplicate_username_rejected():
    client.post("/auth/register", json={"username": "dupuser", "password": "secret123", "confirm_password": "secret123"})
    again = client.post("/auth/register", json={"username": "dupuser", "password": "otherpass1", "confirm_password": "otherpass1"})
    assert again.status_code == 409


def test_bad_login_rejected():
    client.post("/auth/register", json={"username": "badlogin", "password": "secret123", "confirm_password": "secret123"})
    r = client.post("/auth/login", json={"username": "badlogin", "password": "wrong"})
    assert r.status_code == 401


def test_profile_requires_auth():
    r = client.get("/profile/latest")
    assert r.status_code == 401
