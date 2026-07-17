from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _tok():
    u = "cal_user"
    client.post("/auth/register", json={"username": u, "password": "caloriepass1", "confirm_password": "caloriepass1"})
    return client.post("/auth/login", json={"username": u, "password": "caloriepass1"}).json()["access_token"]


def test_upsert_calorie():
    h = {"Authorization": f"Bearer {_tok()}"}
    r1 = client.post("/calories", json={"date": "2026-07-17", "kcal": 600}, headers=h)
    assert r1.status_code == 200 and r1.json()["kcal"] == 600
    r2 = client.post("/calories", json={"date": "2026-07-17", "kcal": 800}, headers=h)
    assert r2.json()["kcal"] == 800
    lst = client.get("/calories", headers=h).json()
    same_day = [c for c in lst if c["date"] == "2026-07-17"]
    assert len(same_day) == 1


def test_budget_endpoint():
    h = {"Authorization": f"Bearer {_tok()}"}
    client.post("/calculate", json={"name": "C", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "maintain"}, headers=h)
    client.post("/calories", json={"date": "2026-07-16", "kcal": 600}, headers=h)
    b = client.get("/calories/budget", headers=h).json()
    assert b["rolling_target"] > 0
    assert b["remaining"] == b["rolling_target"] - b["today_kcal"]


def test_calorie_macros_persisted():
    h = {"Authorization": f"Bearer {_tok()}"}
    r = client.post("/calories", json={
        "date": "2026-07-15", "kcal": 600,
        "protein_g": 40, "carbs_g": 50, "fat_g": 15,
    }, headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["protein_g"] == 40 and data["carbs_g"] == 50 and data["fat_g"] == 15
    lst = client.get("/calories", headers=h).json()
    saved = next((c for c in lst if c["date"] == "2026-07-15"), None)
    assert saved is not None
    assert saved["protein_g"] == 40 and saved["carbs_g"] == 50 and saved["fat_g"] == 15


def test_budget_includes_macros():
    h = {"Authorization": f"Bearer {_tok()}"}
    client.post("/calculate", json={"name": "M", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "maintain"}, headers=h)
    b = client.get("/calories/budget", headers=h).json()
    assert "macro_targets" in b and "today_macros" in b
    assert b["macro_targets"]["protein_g"] > 0
    assert b["unit_pref"] in ("kg", "lbs")
