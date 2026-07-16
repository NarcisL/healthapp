from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
init_db()
client = TestClient(app)


def _token(username):
    client.post("/auth/register",
                json={"username": username, "password": "pw123456"})
    return client.post("/auth/login",
                       json={"username": username, "password": "pw123456"}).json()["access_token"]


def test_recipe_filter_by_diet():
    tok = _token("cook1")
    h = {"Authorization": f"Bearer {tok}"}
    vegan = client.get("/recipes?diet=vegan", headers=h)
    assert vegan.status_code == 200
    assert all("vegan" in r["tags"] for r in vegan.json())


def test_recipe_allergen_exclusion():
    tok = _token("cook2")
    h = {"Authorization": f"Bearer {tok}"}
    safe = client.get("/recipes?exclude=fish", headers=h)
    assert all("fish" not in r["allergens"] for r in safe.json())


def test_rate_recipe_updates_avg():
    tok = _token("cook3")
    h = {"Authorization": f"Bearer {tok}"}
    recipes = client.get("/recipes", headers=h).json()
    rid = recipes[0]["id"]
    client.post(f"/recipes/{rid}/rate", json={"stars": 5}, headers=h)
    again = client.get("/recipes", headers=h).json()
    rated = next(r for r in again if r["id"] == rid)
    assert rated["avg_rating"] == 5.0 and rated["rating_count"] == 1


def test_recipe_requires_auth():
    assert client.get("/recipes").status_code == 401
