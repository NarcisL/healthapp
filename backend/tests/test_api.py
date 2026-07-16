# backend/tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db

init_db()
client = TestClient(app)

def test_calculate_endpoint():
    payload = {
        "name": "Alex", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "lose_weight",
    }
    res = client.post("/calculate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Alex"
    assert body["target_calories"] > 0
    assert body["protein_g"] > 0
    assert body["carbs_g"] >= 0
    assert body["fat_g"] > 0

def test_invalid_goal_rejected():
    payload = {
        "name": "Alex", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "teleport",
    }
    res = client.post("/calculate", json=payload)
    assert res.status_code == 422  # pydantic validation error
