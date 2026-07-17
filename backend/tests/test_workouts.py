from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _tok():
    u = "wk_user"
    client.post("/auth/register", json={"username": u, "password": "workoutpass1", "confirm_password": "workoutpass1"})
    return client.post("/auth/login", json={"username": u, "password": "workoutpass1"}).json()["access_token"]


def test_create_workout_session():
    h = {"Authorization": f"Bearer {_tok()}"}
    body = {
        "date": "2026-07-17",
        "name": "Push Day",
        "exercises": [
            {"name": "Bench press", "sets": [
                {"reps": 10, "weight_kg": 60},
                {"reps": 8, "weight_kg": 65},
            ]},
            {"name": "Squat", "sets": [
                {"reps": 5, "weight_kg": 100},
            ]},
        ],
    }
    r = client.post("/workouts", json=body, headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["date"] == "2026-07-17"
    assert data["name"] == "Push Day"
    assert len(data["exercises"]) == 2
    bench = next(e for e in data["exercises"] if e["name"] == "Bench press")
    assert len(bench["sets"]) == 2
    assert bench["sets"][0]["reps"] == 10 and bench["sets"][0]["weight_kg"] == 60


def test_list_workout_sessions_nested():
    h = {"Authorization": f"Bearer {_tok()}"}
    lst = client.get("/workouts?date=2026-07-17", headers=h).json()
    assert len(lst) >= 1
    assert all("exercises" in s and isinstance(s["exercises"], list) for s in lst)


def test_workout_requires_auth():
    assert client.post("/workouts", json={"date": "2026-07-17", "exercises": []}).status_code == 401


def test_rename_workout_session():
    h = {"Authorization": f"Bearer {_tok()}"}
    s = client.post("/workouts", json={"date": "2026-07-17", "exercises": [
        {"name": "A", "sets": [{"reps": 5, "weight_kg": 20}]}]}, headers=h).json()
    r = client.patch(f"/workouts/{s['id']}", json={"name": "Push Day"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Push Day"


def test_get_single_workout_session():
    h = {"Authorization": f"Bearer {_tok()}"}
    s = client.post("/workouts", json={"date": "2026-07-17", "exercises": [
        {"name": "A", "sets": [{"reps": 5, "weight_kg": 20}]}]}, headers=h).json()
    one = client.get(f"/workouts/{s['id']}", headers=h).json()
    assert one["id"] == s["id"] and len(one["exercises"]) == 1
