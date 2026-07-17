from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _count_register(body):
    return client.post("/auth/register", json=body).status_code


def test_short_username_rejected():
    assert _count_register({"username": "ab", "password": "longenough1", "confirm_password": "longenough1"}) == 422


def test_short_password_rejected():
    assert _count_register({"username": "longenough", "password": "short", "confirm_password": "short"}) == 422


def test_password_mismatch_rejected():
    assert _count_register({"username": "longenough", "password": "longenough1", "confirm_password": "different12"}) == 422


def test_valid_registration_accepted():
    import uuid
    u = "valid_" + uuid.uuid4().hex[:8]
    assert _count_register({"username": u, "password": "validpass1", "confirm_password": "validpass1"}) == 200
