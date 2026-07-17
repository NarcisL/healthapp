from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _tok():
    u = "wk_user"
    client.post("/auth/register", json={"username": u, "password": "workoutpass1", "confirm_password": "workoutpass1"})
    return client.post("/auth/login", json={"username": u, "password": "workoutpass1"}).json()["access_token"]


def test_create_and_list_workout():
    h = {"Authorization": f"Bearer {_tok()}"}
    body = {"date": "2026-07-17", "exercise": "Bench press", "sets": 3, "reps": 10, "weight_kg": 60}
    r = client.post("/workouts", json=body, headers=h)
    assert r.status_code == 200 and r.json()["exercise"] == "Bench press"
    lst = client.get("/workouts?date=2026-07-17", headers=h).json()
    assert len(lst) >= 1 and lst[0]["sets"] == 3


def test_workout_requires_auth():
    assert client.post("/workouts", json={"date": "2026-07-17", "exercise": "x", "sets": 1, "reps": 1, "weight_kg": 0}).status_code == 401
