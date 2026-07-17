# Admin Account + Richer Recipe Model Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Add an `admin` role that can manage (create / update / delete) all recipes via dedicated admin-only API endpoints, and extend the Recipe model with a title image, ingredients, and cooking instructions so every recipe is self-contained and edible.

**Architecture:** A boolean `is_admin` flag on `User` (no separate table). A new `get_admin_user` dependency enforces admin-only access. Recipe management endpoints (`POST/PUT/DELETE /recipes`) require admin. The `Recipe` model gains `image_url` (title image) and `instructions` (text) columns; ingredients are already a child table and will now be surfaced in the recipe response. SQLite + SQLAlchemy `create_all` cannot alter existing tables, so we reset the local DB and re-seed.

**Tech Stack:** FastAPI, SQLAlchemy 2.x ORM, SQLite, Pydantic v2, pytest + TestClient, passlib/bcrypt, python-jose JWT.

**Project root:** `C:\Users\narci\Desktop\healthapp\backend` (all paths below are relative to it).

---

## Current Context / Assumptions

- `User` (`app/models.py:24`) has `id`, `username`, `password_hash`, `allergies`. No role.
- `Recipe` (`app/models.py:71`) has `title`, `description`, `base_portions`, `created_at`, plus `tags`/`allergens` relationships. No image, no instructions.
- `RecipeIngredient` (`app/models.py:82`) stores `recipe_id`, `name`, `quantity`, `unit`.
- `RecipeOut` (`app/schemas.py:77`) returns `id, title, description, base_portions, tags, allergens, avg_rating, rating_count, my_rating` — **not** ingredients/image/instructions.
- `POST /recipes` (`app/main.py:128`) is open to any authenticated user; there is **no** `PUT` or `DELETE` for recipes.
- Auth is JWT; `get_current_user` (`app/auth.py:40`) decodes the token and returns the `User`.
- Two SQLite files exist: `backend/app.db` and `backend/health.db`. `database.py` points at `sqlite:///./app.db`. **We will delete both and re-seed** because `create_all` will not add new columns to an existing SQLite file.
- `seed_recipes.py` calls `create_recipe` directly (bypasses auth), so seeding still works after locking `POST /recipes` to admin.

---

## Step-by-step Plan

### Task 1: Add `is_admin` flag to `User` model

**Objective:** Give users an admin role via a boolean column.

**Files:**
- Modify: `app/models.py:24-29` (User class)

**Step 1: Add the import and column**

In `app/models.py`, add `Boolean` to the sqlalchemy import and add the field to `User`:

```python
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Table, JSON, Boolean, Text
```

```python
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    allergies = Column(JSON, default=list)  # list[str] e.g. ["nuts","dairy"]
    is_admin = Column(Boolean, default=False, nullable=False)
```

**Step 2: Verify it imports without error**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app import models; print(models.User.is_admin)"`
Expected: `<sqlalchemy.orm.attributes.InstrumentedAttribute object ...>` (no traceback)

**Step 3: Commit**

```bash
git add app/models.py
git commit -m "feat: add is_admin flag to User model"
```

---

### Task 2: Add `image_url` + `instructions` to `Recipe` model and ingredients relationship

**Objective:** Let recipes carry a title image and cooking instructions; expose ingredients via a relationship.

**Files:**
- Modify: `app/models.py:71-88` (Recipe + RecipeIngredient classes)

**Step 1: Add columns + relationship on Recipe**

```python
class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    description = Column(String(600), default="")
    image_url = Column(String(500), default="")        # title image
    instructions = Column(Text, default="")            # how to cook it
    base_portions = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    tags = relationship("Tag", secondary=recipe_tags)
    allergens = relationship("Allergen", secondary=recipe_allergens)
    ingredients = relationship("RecipeIngredient", cascade="all, delete-orphan")
```

**Step 2: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app import models; print(models.Recipe.image_url, models.Recipe.instructions)"`
Expected: two InstrumentedAttribute objects, no traceback.

**Step 3: Commit**

```bash
git add app/models.py
git commit -m "feat: add image_url + instructions to Recipe, link ingredients"
```

---

### Task 3: Update schemas (`RecipeCreate`, `RecipeOut`, `MeOut`)

**Objective:** Accept and return the new recipe fields including a full ingredients list.

**Files:**
- Modify: `app/schemas.py:43-89`

**Step 1: Extend `RecipeCreate`**

```python
class RecipeCreate(BaseModel):
    title: str
    description: str = ""
    image_url: str = ""
    instructions: str = ""
    base_portions: int = 1
    ingredients: list[IngredientIn] = []
    tags: list[str] = []
    allergens: list[str] = []
```

**Step 2: Extend `RecipeOut`**

```python
class RecipeOut(BaseModel):
    id: int
    title: str
    description: str
    image_url: str = ""
    instructions: str = ""
    base_portions: int
    ingredients: list[IngredientIn] = []
    tags: list[str]
    allergens: list[str]
    avg_rating: Optional[float] = None
    rating_count: int = 0
    my_rating: Optional[int] = None
```

**Step 3: Add `is_admin` to `MeOut`**

```python
class MeOut(BaseModel):
    id: int
    username: str
    is_admin: bool = False
    allergies: list[str] = []
```

**Step 4: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app.schemas import RecipeCreate, RecipeOut, MeOut; print('ok')"`
Expected: `ok`

**Step 5: Commit**

```bash
git add app/schemas.py
git commit -m "feat: extend recipe + me schemas with image/instructions/ingredients/admin"
```

---

### Task 4: Surface ingredients in recipe output

**Objective:** `_recipe_to_out` must include the ingredients list in API responses.

**Files:**
- Modify: `app/crud.py:142-153` (`_recipe_to_out`)

**Step 1: Add ingredients to the returned dict**

```python
def _recipe_to_out(db: Session, r: models.Recipe, user_id: int | None):
    tag_names = [t.name for t in r.tags]
    allergen_names = [a.name for a in r.allergens]
    ingredients = [
        {"name": i.name, "quantity": i.quantity, "unit": i.unit}
        for i in r.ingredients
    ]
    ratings = db.query(models.Rating).filter(models.Rating.recipe_id == r.id).all()
    avg = round(sum(x.stars for x in ratings) / len(ratings), 1) if ratings else None
    my = next((x.stars for x in ratings if x.user_id == user_id), None)
    return {
        "id": r.id, "title": r.title, "description": r.description,
        "image_url": r.image_url or "", "instructions": r.instructions or "",
        "base_portions": r.base_portions, "ingredients": ingredients,
        "tags": tag_names, "allergens": allergen_names, "avg_rating": avg,
        "rating_count": len(ratings), "my_rating": my,
    }
```

**Step 2: Verify no syntax error**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "import app.crud; print('ok')"`
Expected: `ok`

**Step 3: Commit**

```bash
git add app/crud.py
git commit -m "feat: include ingredients in recipe output"
```

---

### Task 5: Seed/create an admin account

**Objective:** Provide a way to create the admin user (used by tests and by first boot).

**Files:**
- Modify: `app/crud.py` (add `create_admin`)
- Create: `seed_admin.py` (root of backend)

**Step 1: Add `create_admin` to crud.py (near `create_user`)**

```python
def create_admin(db: Session, username: str, password: str) -> models.User | None:
    if db.query(models.User).filter(models.User.username == username).first():
        return None
    user = models.User(
        username=username,
        password_hash=hash_password(password),
        is_admin=True,
    )
    db.add(user); db.commit(); db.refresh(user)
    return user
```

**Step 2: Create `seed_admin.py`** (reads creds from env, sane defaults for local dev)

```python
# backend/seed_admin.py
import os
from app.database import SessionLocal, init_db
from app.crud import create_admin

def main():
    init_db()
    db = SessionLocal()
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "admin123")
    user = create_admin(db, username, password)
    db.close()
    if user:
        print(f"admin '{username}' created")
    else:
        print(f"admin '{username}' already exists")

if __name__ == "__main__":
    main()
```

**Step 3: Verify admin creation (fresh DB)**

Run (after DB reset in Task 11, or on a throwaway db):
```bash
cd C:\Users\narci\Desktop\healthapp\backend && python seed_admin.py
```
Expected: `admin 'admin' created`

**Step 4: Commit**

```bash
git add app/crud.py seed_admin.py
git commit -m "feat: add create_admin crud + seed_admin script"
```

---

### Task 6: Add `get_admin_user` dependency

**Objective:** Enforce admin-only access on recipe management endpoints.

**Files:**
- Modify: `app/auth.py` (add `get_admin_user`)

**Step 1: Add import for HTTPException (already imported) and the dependency**

```python
def get_admin_user(token: str = Depends(oauth2_scheme),
                   db: Session = Depends(get_db_session)) -> models.User:
    user = get_current_user(token, db)
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    return user
```

**Step 2: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app.auth import get_admin_user; print('ok')"`
Expected: `ok`

**Step 3: Commit**

```bash
git add app/auth.py
git commit -m "feat: add get_admin_user dependency"
```

---

### Task 7: Add `update_recipe` + `delete_recipe` CRUD

**Objective:** Give admins the ability to edit and remove recipes (and their ingredients) in the DB.

**Files:**
- Modify: `app/crud.py` (add two functions after `create_recipe`)

**Step 1: Write `update_recipe`**

```python
def update_recipe(db: Session, recipe_id: int, data) -> models.Recipe | None:
    r = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if r is None:
        return None
    r.title = data.title
    r.description = data.description
    r.image_url = data.image_url
    r.instructions = data.instructions
    r.base_portions = data.base_portions
    # replace ingredients
    db.query(models.RecipeIngredient).filter(
        models.RecipeIngredient.recipe_id == recipe_id
    ).delete()
    for ing in data.ingredients:
        db.add(models.RecipeIngredient(
            recipe_id=r.id, name=ing.name,
            quantity=ing.quantity, unit=ing.unit,
        ))
    # replace tags + allergens
    r.tags.clear()
    for tag_name in data.tags:
        r.tags.append(_get_or_create_tag(db, tag_name))
    r.allergens.clear()
    for a in data.allergens:
        r.allergens.append(_get_or_create_allergen(db, a))
    db.commit(); db.refresh(r)
    return r
```

**Step 2: Write `delete_recipe`**

```python
def delete_recipe(db: Session, recipe_id: int) -> bool:
    r = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if r is None:
        return False
    db.delete(r)  # ingredients cascade via relationship cascade="all, delete-orphan"
    db.commit()
    return True
```

**Step 3: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "import app.crud; print('ok')"`
Expected: `ok`

**Step 4: Commit**

```bash
git add app/crud.py
git commit -m "feat: add update_recipe + delete_recipe crud"
```

---

### Task 8: Lock `POST /recipes` to admin

**Objective:** Only an admin may create recipes.

**Files:**
- Modify: `app/main.py:1-14` (imports) and `app/main.py:128-133` (POST handler)

**Step 1: Update imports**

```python
from app.auth import create_token, get_current_user, get_admin_user
from app.crud import (create_profile, get_latest, add_snapshot, list_snapshots,
                      create_user, authenticate_user, update_allergies,
                      create_recipe, list_recipes, get_recipe_out, rate_recipe,
                      update_recipe, delete_recipe)
```

**Step 2: Replace the POST handler**

```python
@app.post("/recipes", response_model=RecipeOut)
def recipes_post(data: RecipeCreate,
                 user: models.User = Depends(get_admin_user),
                 db: Session = Depends(get_db)):
    r = create_recipe(db, data)
    return get_recipe_out(db, r.id, None)
```

**Step 3: Verify import + app boots**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app.main import app; print('ok')"`
Expected: `ok`

**Step 4: Commit**

```bash
git add app/main.py
git commit -m "feat: restrict recipe creation to admin"
```

---

### Task 9: Add admin `PUT /recipes/{recipe_id}` and `DELETE /recipes/{recipe_id}`

**Objective:** Admins can update and remove any recipe.

**Files:**
- Modify: `app/main.py` (add two routes after `recipes_post`)

**Step 1: Add the two endpoints**

```python
@app.put("/recipes/{recipe_id}", response_model=RecipeOut)
def recipes_update(recipe_id: int, data: RecipeCreate,
                   user: models.User = Depends(get_admin_user),
                   db: Session = Depends(get_db)):
    r = update_recipe(db, recipe_id, data)
    if r is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return get_recipe_out(db, r.id, None)


@app.delete("/recipes/{recipe_id}")
def recipes_delete(recipe_id: int,
                   user: models.User = Depends(get_admin_user),
                   db: Session = Depends(get_db)):
    ok = delete_recipe(db, recipe_id)
    if not ok:
        raise HTTPException(status_code=404, detail="recipe not found")
    return {"deleted": recipe_id}
```

**Step 2: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -c "from app.main import app; print(len([r for r in app.routes if r.path.startswith('/recipes')]))"`
Expected: `4` (GET list, POST, PUT, DELETE)

**Step 3: Commit**

```bash
git add app/main.py
git commit -m "feat: add admin update + delete recipe endpoints"
```

---

### Task 10: Write tests for admin recipe management

**Objective:** Prove non-admins are blocked and admins can fully manage recipes with the new fields.

**Files:**
- Create: `tests/test_admin_recipes.py`

**Step 1: Write the test file**

```python
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, SessionLocal
from app.crud import create_admin

init_db()
client = TestClient(app)


def _normal_token():
    u = f"u_{uuid.uuid4().hex[:8]}"
    client.post("/auth/register", json={"username": u, "password": "pw123456"})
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
```

**Step 2: Run the new tests**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -m pytest tests/test_admin_recipes.py -v`
Expected: 4 passed (after DB reset in Task 11).

**Step 3: Commit**

```bash
git add tests/test_admin_recipes.py
git commit -m "test: admin recipe create/update/delete + field coverage"
```

---

### Task 11: Reset DB, seed admin + recipes, run full suite

**Objective:** Apply the new schema (SQLite can't ALTER, so recreate) and confirm everything works end-to-end.

**Files:**
- No code changes; operational steps.

**Step 1: Delete stale SQLite files**

```bash
cd C:\Users\narci\Desktop\healthapp\backend && rm -f app.db health.db
```

**Step 2: Create schema + seed admin + seed recipes**

```bash
cd C:\Users\narci\Desktop\healthapp\backend && \
python seed_admin.py && \
python seed_recipes.py
```
Expected:
```
admin 'admin' created
seeded 8 recipes
```

**Step 3: Run the whole test suite**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && python -m pytest -q`
Expected: all tests pass (auth, recipes, calculator, admin).

**Step 4: Manual smoke test with the admin token**

```bash
cd C:\Users\narci\Desktop\healthapp\backend && \
TOKEN=$(python -c "import requests; print(requests.post('http://127.0.0.1:8000/auth/login', json={'username':'admin','password':'admin123'}).json()['access_token'])") && \
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/recipes | python -m json.tool | head -40
```
Expected: a JSON array of recipes, each with `image_url`, `instructions`, and `ingredients`.

**Step 5: Commit (nothing to commit if only db files; just confirm working tree clean of code changes)**

```bash
git status
```

---

## Files likely to change

| File | Change |
|------|--------|
| `app/models.py` | `is_admin` on User; `image_url`, `instructions`, `ingredients` relationship on Recipe |
| `app/schemas.py` | `RecipeCreate`, `RecipeOut`, `MeOut` extended |
| `app/crud.py` | `create_admin`, `update_recipe`, `delete_recipe`, ingredients in output |
| `app/auth.py` | `get_admin_user` dependency |
| `app/main.py` | `POST /recipes` admin-only; new `PUT`/`DELETE` admin endpoints |
| `seed_admin.py` | NEW — creates the admin user |
| `tests/test_admin_recipes.py` | NEW — admin management tests |

---

## Tests / Validation

- `tests/test_admin_recipes.py` (new): non-admin blocked (403), admin create/update/delete, new fields present.
- Full suite: `python -m pytest -q` from `backend/`.
- Manual: login as admin, `GET /recipes` shows image/instructions/ingredients; `PUT`/`DELETE` succeed.

---

## Risks, Tradeoffs, Open Questions

- **SQLite can't ALTER:** `create_all` won't add `is_admin`/`image_url`/`instructions` to an existing DB. We delete `app.db`/`health.db` and re-seed (Task 11). If production data must be preserved, a real migration (Alembic) is needed — out of scope here.
- **Plain image URL:** `image_url` stores a link/string only; no file upload endpoint. If the admin needs to *upload* images, that's a follow-up (multipart upload + static serving). Confirm with user whether URL is enough.
- **Admin creds:** `seed_admin.py` defaults to `admin`/`admin123` for local dev; override via `ADMIN_USERNAME`/`ADMIN_PASSWORD` env vars. In production these MUST come from env/secret, never defaults.
- **`POST /recipes` is now admin-only:** any existing client code (non-admin) that created recipes will start getting 403. Existing `seed_recipes.py` is unaffected (calls CRUD directly).
- **Cascade delete:** `Recipe.ingredients` uses `cascade="all, delete-orphan"`, so deleting a recipe removes its `RecipeIngredient` rows. Ratings on a deleted recipe are NOT cascaded (no FK from Rating to Recipe with cascade) — minor orphan risk, acceptable for now.
- **Open question:** Should non-admins still be able to *create* personal recipes, or is all recipe content admin-managed? This plan assumes admin-managed only, per the request.
