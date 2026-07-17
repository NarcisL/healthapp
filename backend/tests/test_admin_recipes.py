import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, SessionLocal
from app.crud import create_admin

init_db()
client = TestClient(app)


def _normal_token():
    u = f"u_{uuid.uuid4().hex[:8]}"
    client.post("/auth/register", json={"username": u, "password": "pw123456", "confirm_password": "pw123456"})
    return client.post("/auth/login",
                       json={"username": u, "password": "pw123456"}).json()["access_token"]


def _admin_token():
    db = SessionLocal()
    create_admin(db, "admin", "admin123")
    db.close()
    return client.post("/auth/login",
                       json={"username": "admin", "password": "admin123"}).json()["access_token"]


def test_non_admin_cannot_create_recipe():
    h = {"Authorization": f"Bearer {_normal_token()}"}
    r = client.post("/recipes", json={"title": "x"}, headers=h)
    assert r.status_code == 403


def test_admin_can_create_recipe_with_full_fields():
    h = {"Authorization": f"Bearer {_admin_token()}"}
    body = {
        "title": "Veggie Omelette",
        "description": "Fluffy and quick",
        "image_url": "https://example.com/om.jpg",
        "instructions": "1. Beat eggs. 2. Cook. 3. Serve.",
        "base_portions": 1,
        "ingredients": [{"name": "Eggs", "quantity": 3, "unit": "pc"}],
        "tags": ["maintain"], "allergens": ["egg"],
    }
    r = client.post("/recipes", json=body, headers=h)
    assert r.status_code == 200
    d = r.json()
    assert d["image_url"] == "https://example.com/om.jpg"
    assert d["instructions"].startswith("1. Beat eggs")
    assert d["ingredients"][0]["name"] == "Eggs"


def test_admin_can_update_recipe():
    h = {"Authorization": f"Bearer {_admin_token()}"}
    rid = client.post("/recipes", json={"title": "Old", "image_url": ""}, headers=h).json()["id"]
    upd = client.put(f"/recipes/{rid}",
                     json={"title": "New", "image_url": "https://x/y.jpg",
                           "instructions": "boil", "base_portions": 2,
                           "ingredients": [{"name": "Water", "quantity": 1, "unit": "L"}],
                           "tags": [], "allergens": []}, headers=h)
    assert upd.status_code == 200
    assert upd.json()["title"] == "New"
    assert upd.json()["image_url"] == "https://x/y.jpg"


def test_admin_can_delete_recipe():
    h = {"Authorization": f"Bearer {_admin_token()}"}
    rid = client.post("/recipes", json={"title": "ToDelete"}, headers=h).json()["id"]
    d = client.delete(f"/recipes/{rid}", headers=h)
    assert d.status_code == 200 and d.json()["deleted"] == rid
    # confirm it's gone from the list
    lst = client.get("/recipes", headers=h).json()
    assert all(r["id"] != rid for r in lst)
