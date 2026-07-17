# backend/tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db

init_db()
client = TestClient(app)


def _auth(username):
    """Register (idempotent) + login, return a Bearer Authorization header dict."""
    client.post("/auth/register",
                 json={"username": username, "password": "secret123", "confirm_password": "secret123"})
    tok = client.post("/auth/login",
                      json={"username": username, "password": "secret123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_calculate_endpoint():
    h = _auth("api_alex")
    payload = {
        "name": "Alex", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "lose_weight",
    }
    res = client.post("/calculate", json=payload, headers=h)
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Alex"
    assert body["target_calories"] > 0
    assert body["protein_g"] > 0
    assert body["carbs_g"] >= 0
    assert body["fat_g"] > 0

def test_invalid_goal_rejected():
    h = _auth("api_alex2")
    payload = {
        "name": "Alex", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "teleport",
    }
    res = client.post("/calculate", json=payload, headers=h)
    assert res.status_code == 422  # pydantic validation error

def test_activity_affects_tdee():
    h = _auth("api_sam")
    base = {"name": "Sam", "gender": "male", "age": 30,
            "height_cm": 180, "weight_kg": 80, "goal": "maintain"}
    low = client.post("/calculate", json={**base, "activity": "sedentary"}, headers=h).json()
    high = client.post("/calculate", json={**base, "activity": "very_active"}, headers=h).json()
    assert high["tdee"] > low["tdee"]

def test_profile_latest_and_history():
    h = _auth("api_lee")
    client.post("/calculate", json={"name": "Lee", "gender": "female", "age": 25,
        "height_cm": 165, "weight_kg": 60, "goal": "lose_weight", "activity": "light"}, headers=h)
    latest = client.get("/profile/latest", headers=h)
    assert latest.status_code == 200
    assert latest.json()["name"] == "Lee"
    hist = client.get("/profile/history", headers=h)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

def test_snapshot_updates_weight_and_grows_history():
    h = _auth("api_jo")
    client.post("/calculate", json={"name": "Jo", "gender": "male", "age": 40,
        "height_cm": 175, "weight_kg": 90, "goal": "gain_muscle", "activity": "moderate"}, headers=h)
    before = client.get("/profile/history", headers=h).json()
    snap = client.post("/profile/snapshot", json={"height_cm": 175, "weight_kg": 85}, headers=h)
    assert snap.status_code == 200
    assert snap.json()["id"] != before[-1]["id"]
    after = client.get("/profile/history", headers=h).json()
    assert len(after) == len(before) + 1
    assert after[-1]["weight_kg"] == 85
