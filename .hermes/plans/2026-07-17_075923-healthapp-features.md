# healthapp Feature Plan: Medication-safe recipes, Workout + Calorie trackers, Stronger registration

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Add (1) an admin-only recipe management UI so regular users never see add/edit/delete buttons, (2) condition-based recipe filtering (e.g. diabetes → hide sugary foods), (3) a workout tracker (exercise / sets / reps / weight), (4) a daily calorie tracker with a rolling budget that averages intake across days, and (5) stronger registration (username ≥ 6, password ≥ 8, confirm-password field).

**Architecture:** Extend the existing FastAPI + SQLAlchemy + SQLite backend with three new concepts: a `conditions` table + `recipe_conditions` link (recipe tag-style exclusions), `WorkoutLog` rows (per exercise), and `CalorieLog` rows (per day). A pure helper in `calculator.py` computes the rolling daily calorie budget (7-day rolling average vs. the user's target, capped). The React frontend adds an `AdminRecipesTab` (admin-only), `WorkoutTab`, `CalorieTab`, and a strengthened `AuthScreen`. DB reset + reseed is required because SQLite `create_all` cannot add columns to the existing `app.db`.

**Tech Stack:** FastAPI, SQLAlchemy 2.x, SQLite, Pydantic v2, pytest + TestClient; React 19 + Vite, `fetch` client. Project root: `C:\Users\narci\Desktop\healthapp`.

---

## Current context / assumptions

- `User` (`backend/app/models.py:24`): `id`, `username`, `password_hash`, `allergies` (JSON list), `is_admin`.
- `Recipe` (`backend/app/models.py:72`): `title`, `description`, `image_url`, `instructions`, `base_portions`, `created_at`, plus `tags`/`allergens` relationships. **No condition/diet-condition concept.**
- Recipe management API (`backend/app/main.py:131-154`): `POST/PUT/DELETE /recipes` already require `get_admin_user`. **The frontend has NO admin UI and no recipe-management buttons at all** — regular users already see no such buttons (matches the clarified requirement). We need to ADD an admin UI gated to `is_admin`.
- Registration (`backend/app/schemas.py:43-45`): `username` min_length=3, `password` min_length=6. No `confirm_password`. `AuthScreen.jsx` sends `{username, password}` only and does no client validation.
- Calorie target comes from `CalcResult.target_calories` (per profile); latest profile determines `target_calories` (`backend/app/crud.py:72-75`).
- There is **no** workout or calorie-intake logging anywhere.
- DB file is `backend/app.db`. `database.py` uses `sqlite:///./app.db`. Rebuild needed: delete `backend/app.db` then `init_db()` + reseed.
- Existing tests call `register` with `{"username": ..., "password": "pw123456"|"secret123"}` and expect 200 — these still pass after the new validation (≥6/≥8, confirm matches). **No test currently sends `confirm_password`, so every registration call in tests + frontend must be updated.**

---

## Key design decisions (locked)

- **Rolling calorie budget:** today's "remaining" budget = `target_calories` − `today_intake`, but `target_calories` itself is *dynamically allocated* using a 7-day rolling average of actual intake so a 600 kcal day yesterday and a 3000 kcal day before it "even out". Helper `rolling_target(intake_history, base_target, window=7) -> float`. Intake history is the list of `CalorieLog.kcal` for the current user over the last `window` days (oldest→newest). Rolling target = clamp(`mean(window_intakes)`, `0.8*base_target`, `1.2*base_target`). This caps extreme swings while still averaging out. (Open question documented at the end — adjustable.)
- **Conditions / medication filtering:** Add `conditions` table (`name` unique) and `recipe_conditions` link table (same pattern as `recipe_tags`). A `Condition` is something like `diabetes`, `hypertension`. Each condition maps to a set of **excluded diet-tags** (e.g. `diabetes` → exclude `sugary`). Add a `sugary` diet tag to seed recipes that are desserts/sweets. User picks conditions in Profile tab; `/recipes` accepts `?exclude_conditions=` and removes any recipe tagged with an excluded condition's diet-tags. This reuses the existing `exclude` allergen-exclusion machinery conceptually but is driven by conditions.
- **Admin recipe UI:** `AdminRecipesTab` shows a list with Edit/Delete buttons + a Create form. It calls the **existing** admin endpoints. It is rendered only when `me.is_admin` is true, as a 4th tab. Regular users never see it (requirement satisfied).
- **Workout tracker:** `WorkoutLog(user_id, date, exercise, sets, reps, weight_kg)`. UI: pick a date (default today), add rows (exercise name, sets, reps, weight), list today's entries, see per-exercise totals.
- **Calorie tracker:** `CalorieLog(user_id, date, kcal, note)`. UI: enter today's intake total (or per-meal rows), see today's kcal, the rolling target, and remaining. Optionally a small 7-day bar view.

---

## Step-by-step plan

> Conventions: backend paths relative to `backend/`. Run backend commands with:
> `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate`
> Frontend paths relative to `frontend/`. Run frontend dev with `cd C:\Users\narci\Desktop\healthapp\frontend && npm run dev`.
> Commit after every task. Project is a git repo (`git rev-parse` exists under `healthapp`).

---

### Task 1: Strengthen registration validation in schemas (backend)

**Objective:** Enforce username ≥ 6, password ≥ 8, and require `confirm_password`.

**Files:**
- Modify: `backend/app/schemas.py:43-45` (`RegisterIn`)

**Step 1: Replace `RegisterIn`**

```python
class RegisterIn(BaseModel):
    username: str = Field(..., min_length=6, max_length=60)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("passwords do not match")
        return self
```

Add the import at top of `schemas.py`: `from pydantic import BaseModel, Field, model_validator`.

**Step 2: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -c "from app.schemas import RegisterIn; print('ok')"`
Expected: `ok`

**Step 3: Write failing test for validation**

Create `backend/tests/test_register_validation.py`:

```python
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
    assert _count_register({"username": "validuser", "password": "validpass1", "confirm_password": "validpass1"}) == 200
```

**Step 4: Run the validation test**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -m pytest tests/test_register_validation.py -v`
Expected: PASS (4 passed).

**Step 5: Commit**

```bash
git add backend/app/schemas.py backend/tests/test_register_validation.py
git commit -m "feat: stronger registration validation (username>=6, password>=8, confirm)"
```

---

### Task 2: Update all existing registration callers to include `confirm_password` (backend tests)

**Objective:** Existing tests/auth callers break because `register` now requires `confirm_password`. Fix them so the full suite stays green.

**Files:**
- Modify: `backend/tests/test_api.py` (`_auth`, lines ~10-16)
- Modify: `backend/tests/test_recipes.py` (`_token`, lines ~8-12)
- Modify: `backend/tests/test_admin_recipes.py` (`_normal_token`, `_admin_token`, lines ~11-23)
- Modify: `backend/seed_admin.py` (if it calls register — it uses `create_admin` directly, so no change needed; verify)

**Step 1: Patch `_auth` in test_api.py**

Old:
```python
    client.post("/auth/register",
                json={"username": username, "password": "secret123"})
    tok = client.post("/auth/login",
                      json={"username": username, "password": "secret123"}).json()["access_token"]
```
New:
```python
    client.post("/auth/register",
                json={"username": username, "password": "secret123", "confirm_password": "secret123"})
    tok = client.post("/auth/login",
                      json={"username": username, "password": "secret123"}).json()["access_token"]
```

**Step 2: Patch `_token` in test_recipes.py** (same pattern, password `pw123456`)

**Step 3: Patch `_normal_token` / `_admin_token` in test_admin_recipes.py** (same pattern, password `pw123456` / `admin123`)

**Step 4: Run full backend suite**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -m pytest -q`
Expected: all pass (no 422 from missing `confirm_password`).

**Step 5: Commit**

```bash
git add backend/tests/test_api.py backend/tests/test_recipes.py backend/tests/test_admin_recipes.py
git commit -m "test: include confirm_password in existing registration callers"
```

---

### Task 3: Add `conditions` + `recipe_conditions` models (backend)

**Objective:** Let recipes be excluded for medical conditions (e.g. diabetes hides sugary foods).

**Files:**
- Modify: `backend/app/models.py` (add `condition_tags` table, `Condition` model, `recipe_conditions` link, link on `Recipe`)

**Step 1: Add near the other association tables (after `recipe_tags`, ~line 21)**

```python
condition_tags = Table(
    "condition_tags", Base.metadata,
    Column("condition_id", ForeignKey("conditions.id"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id"), primary_key=True),
)
recipe_conditions = Table(
    "recipe_conditions", Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("condition_id", ForeignKey("conditions.id"), primary_key=True),
)
```

**Step 2: Add `Condition` model (after `Tag`, ~line 70)**

```python
class Condition(Base):
    __tablename__ = "conditions"
    id = Column(Integer, primary_key=True)
    name = Column(String(40), unique=True, nullable=False)  # e.g. "diabetes"
    # diet tags that this condition must avoid, e.g. ["sugary"]
    excluded_tags = relationship("Tag", secondary=condition_tags)
```

**Step 3: Add the `conditions` relationship to `Recipe` (~line 82)**

```python
    conditions = relationship("Condition", secondary=recipe_conditions)
```

**Step 4: Verify import**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -c "from app import models; print(models.Condition, models.recipe_conditions)"`
Expected: two objects, no traceback.

**Step 5: Commit**

```bash
git add backend/app/models.py
git commit -m "feat: add Condition model + recipe_conditions link"
```

---

### Task 4: Seed conditions, map diabetes→sugary, tag sweet recipes `sugary` (backend)

**Objective:** Provide the condition data and mark sweet recipes so diabetes filtering works.

**Files:**
- Modify: `backend/seed_recipes.py` (add `sugary` tag to sweet items; create conditions)
- Create: `backend/seed_conditions.py`

**Step 1: In `seed_recipes.py`, add `"sugary"` to the tags of sweet recipes**

Identify sweet items: "Greek Yogurt Parfait" (has dairy already) and add `"sugary"`; optionally "Egg & Avocado Toast" no. Add `sugary` to Greek Yogurt Parfait tags list. (Keep change minimal — only genuinely sugary items.)

**Step 2: Create `seed_conditions.py`**

```python
# backend/seed_conditions.py
from app.database import SessionLocal, init_db
from app.crud import create_condition, link_condition_tag

def main():
    init_db()
    db = SessionLocal()
    create_condition(db, "diabetes", excluded_tags=["sugary"])
    db.close()
    print("seeded conditions")

if __name__ == "__main__":
    main()
```

**Step 3: Add CRUD helpers `create_condition` + `link_condition_tag` to `crud.py`** (next to tag helpers, ~line 121)

```python
def create_condition(db: Session, name: str, excluded_tags: list[str] = None):
    c = db.query(models.Condition).filter(models.Condition.name == name).first()
    if not c:
        c = models.Condition(name=name)
        db.add(c); db.flush()
    for t in (excluded_tags or []):
        c.excluded_tags.append(_get_or_create_tag(db, t))
    db.commit(); db.refresh(c)
    return c
```

(We only need `create_condition` for seeding; `link_condition_tag` is optional — implement `create_condition` only to honor YAGNI.)

**Step 4: Verify seed runs on fresh DB** (do a throwaway run after DB reset in Task 12, or trust import)

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -c "from app.crud import create_condition; print('ok')"`
Expected: `ok`

**Step 5: Commit**

```bash
git add backend/seed_recipes.py backend/seed_conditions.py backend/app/crud.py
git commit -m "feat: seed diabetes->sugary condition + mark sweet recipes"
```

---

### Task 5: Condition-based recipe filtering in CRUD + API (backend)

**Objective:** `GET /recipes?exclude_conditions=diabetes` removes recipes tagged `sugary`.

**Files:**
- Modify: `backend/app/crud.py` (`list_recipes` signature + body)
- Modify: `backend/app/main.py` (`/recipes` GET handler, ~line 116)

**Step 1: Extend `list_recipes` to accept `exclude_conditions`**

```python
def list_recipes(db, goal=None, diet=None, exclude_allergens=None,
                 q=None, user_id=None, exclude_conditions=None):
    qry = db.query(models.Recipe)
    if q:
        qry = qry.filter(models.Recipe.title.ilike(f"%{q}%"))
    recipes = qry.all()
    # Build the set of diet tags to exclude from the requested conditions.
    excluded_tag_set = set()
    if exclude_conditions:
        names = [c.strip() for c in exclude_conditions.split(",") if c.strip()]
        conds = db.query(models.Condition).filter(models.Condition.name.in_(names)).all()
        for cond in conds:
            for t in cond.excluded_tags:
                excluded_tag_set.add(t.name)
    out = []
    for r in recipes:
        tag_names = [t.name for t in r.tags]
        allergen_names = [a.name for a in r.allergens]
        if goal and goal not in tag_names:
            continue
        if diet and diet not in tag_names:
            continue
        if exclude_allergens and any(a in allergen_names for a in exclude_allergens):
            continue
        if excluded_tag_set and any(t in excluded_tag_set for t in tag_names):
            continue
        out.append(_recipe_to_out(db, r, user_id))
    return out
```

**Step 2: Pass `exclude_conditions` through the GET handler**

Old (~line 116):
```python
@app.get("/recipes", response_model=list[RecipeOut])
def recipes_get(goal: str | None = None, diet: str | None = None,
                exclude: str | None = None, q: str | None = None,
                user: models.User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    ...
    return list_recipes(db, goal=goal, diet=diet,
                         exclude_allergens=final_exclude, q=q, user_id=user.id)
```
New: add `exclude_conditions: str | None = None` param and pass `exclude_conditions=exclude_conditions`.

**Step 3: Write a test**

Append to `backend/tests/test_recipes.py`:
```python
def test_condition_excludes_sugary():
    tok = _token("cond1")
    h = {"Authorization": f"Bearer {tok}"}
    # Seed must have run; Greek Yogurt Parfait is sugary.
    normal = client.get("/recipes", headers=h).json()
    has_sugary_normal = any("sugary" in r["tags"] for r in normal)
    filtered = client.get("/recipes?exclude_conditions=diabetes", headers=h).json()
    assert all("sugary" not in r["tags"] for r in filtered)
    if has_sugary_normal:
        assert len(filtered) < len(normal)
```

**Step 4: Run targeted test** (after DB reset+reseed in Task 12 it will pass; for now ensure no import error)

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -m pytest tests/test_recipes.py::test_condition_excludes_sugary -v`
Expected: PASS after reseed; if DB not yet reseeded, mark it will pass post-Task 12.

**Step 5: Commit**

```bash
git add backend/app/crud.py backend/app/main.py backend/tests/test_recipes.py
git commit -m "feat: condition-based recipe exclusion (diabetes->sugary)"
```

---

### Task 6: Add `WorkoutLog` model + CRUD + endpoints (backend)

**Objective:** Persist per-exercise workout entries (sets/reps/weight) per user per day.

**Files:**
- Modify: `backend/app/models.py` (add `WorkoutLog`)
- Modify: `backend/app/schemas.py` (add `WorkoutIn`, `WorkoutOut`)
- Modify: `backend/app/crud.py` (add `create_workout`, `list_workouts`)
- Modify: `backend/app/main.py` (add `POST /workouts`, `GET /workouts`)

**Step 1: Add `WorkoutLog` model** (after `Rating`, ~line 100)

```python
class WorkoutLog(Base):
    __tablename__ = "workout_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    exercise = Column(String(120), nullable=False)
    sets = Column(Integer, nullable=False, default=1)
    reps = Column(Integer, nullable=False, default=1)
    weight_kg = Column(Float, nullable=False, default=0)
```

**Step 2: Add schemas**

```python
class WorkoutIn(BaseModel):
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    exercise: str = Field(..., min_length=1, max_length=120)
    sets: int = Field(..., ge=1, le=100)
    reps: int = Field(..., ge=1, le=1000)
    weight_kg: float = Field(..., ge=0, le=2000)

class WorkoutOut(WorkoutIn):
    id: int
    user_id: int
```

**Step 3: Add CRUD**

```python
def create_workout(db: Session, user_id: int, data) -> models.WorkoutLog:
    w = models.WorkoutLog(user_id=user_id, date=data.date, exercise=data.exercise,
                          sets=data.sets, reps=data.reps, weight_kg=data.weight_kg)
    db.add(w); db.commit(); db.refresh(w)
    return w

def list_workouts(db: Session, user_id: int, date: str | None = None):
    q = db.query(models.WorkoutLog).filter(models.WorkoutLog.user_id == user_id)
    if date:
        q = q.filter(models.WorkoutLog.date == date)
    return q.order_by(models.WorkoutLog.id.desc()).all()
```

**Step 4: Add endpoints** (after recipes block in `main.py`)

```python
@app.post("/workouts", response_model=WorkoutOut)
def create_workout_entry(data: WorkoutIn,
                         user: models.User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    w = create_workout(db, user.id, data)
    return WorkoutOut(id=w.id, user_id=w.user_id, date=w.date, exercise=w.exercise,
                      sets=w.sets, reps=w.reps, weight_kg=w.weight_kg)

@app.get("/workouts", response_model=list[WorkoutOut])
def get_workouts(date: str | None = None,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    rows = list_workouts(db, user.id, date=date)
    return [WorkoutOut(id=w.id, user_id=w.user_id, date=w.date, exercise=w.exercise,
                       sets=w.sets, reps=w.reps, weight_kg=w.weight_kg) for w in rows]
```

**Step 5: Write test** `backend/tests/test_workouts.py`

```python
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
```

**Step 6: Run** `python -m pytest tests/test_workouts.py -v` → PASS.

**Step 7: Commit**

```bash
git add backend/app/models.py backend/app/schemas.py backend/app/crud.py backend/app/main.py backend/tests/test_workouts.py
git commit -m "feat: workout tracker (WorkoutLog model + endpoints)"
```

---

### Task 7: Add `CalorieLog` model + CRUD + endpoints (backend)

**Objective:** Persist daily calorie intake per user.

**Files:**
- Modify: `backend/app/models.py` (`CalorieLog`)
- Modify: `backend/app/schemas.py` (`CalorieIn`, `CalorieOut`)
- Modify: `backend/app/crud.py` (`upsert_calorie`, `list_calories`)
- Modify: `backend/app/main.py` (`POST /calories`, `GET /calories`)

**Step 1: Add `CalorieLog` model**

```python
class CalorieLog(Base):
    __tablename__ = "calorie_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    kcal = Column(Float, nullable=False, default=0)
    note = Column(String(300), default="")
```

**Step 2: Add schemas**

```python
class CalorieIn(BaseModel):
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    kcal: float = Field(..., ge=0, le=20000)
    note: str = ""

class CalorieOut(CalorieIn):
    id: int
    user_id: int
```

**Step 3: Add CRUD (upsert per user+date)**

```python
def upsert_calorie(db: Session, user_id: int, data):
    existing = db.query(models.CalorieLog).filter(
        models.CalorieLog.user_id == user_id,
        models.CalorieLog.date == data.date,
    ).first()
    if existing:
        existing.kcal = data.kcal
        existing.note = data.note
        row = existing
    else:
        row = models.CalorieLog(user_id=user_id, date=data.date,
                                 kcal=data.kcal, note=data.note)
        db.add(row)
    db.commit(); db.refresh(row)
    return row

def list_calories(db: Session, user_id: int, days: int = 7):
    rows = db.query(models.CalorieLog).filter(
        models.CalorieLog.user_id == user_id
    ).order_by(models.CalorieLog.date.asc()).all()
    return rows[-days:] if days else rows
```

**Step 4: Add endpoints**

```python
@app.post("/calories", response_model=CalorieOut)
def log_calories(data: CalorieIn,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    c = upsert_calorie(db, user.id, data)
    return CalorieOut(id=c.id, user_id=c.user_id, date=c.date, kcal=c.kcal, note=c.note)

@app.get("/calories", response_model=list[CalorieOut])
def get_calories(days: int = 7,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    rows = list_calories(db, user.id, days=days)
    return [CalorieOut(id=c.id, user_id=c.user_id, date=c.date, kcal=c.kcal, note=c.note) for c in rows]
```

**Step 5: Write test** `backend/tests/test_calories.py`

```python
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
    # upsert same date
    r2 = client.post("/calories", json={"date": "2026-07-17", "kcal": 800}, headers=h)
    assert r2.json()["kcal"] == 800
    lst = client.get("/calories", headers=h).json()
    same_day = [c for c in lst if c["date"] == "2026-07-17"]
    assert len(same_day) == 1
```

**Step 6: Run** `python -m pytest tests/test_calories.py -v` → PASS.

**Step 7: Commit**

```bash
git add backend/app/models.py backend/app/schemas.py backend/app/crud.py backend/app/main.py backend/tests/test_calories.py
git commit -m "feat: daily calorie log (CalorieLog model + endpoints)"
```

---

### Task 8: Rolling calorie budget helper in `calculator.py` (backend)

**Objective:** Compute a dynamically allocated daily target that averages out under/over days (e.g. 600 yesterday, 3000 before → evens out).

**Files:**
- Modify: `backend/app/calculator.py` (add `rolling_target`)

**Step 1: Add the pure function**

```python
def rolling_target(intake_history: list[float], base_target: float, window: int = 7) -> float:
    """Dynamically allocate today's calorie budget.

    Uses the mean of the last `window` days of actual intake, clamped to
    [0.8, 1.2] * base_target, so a very low day and a very high day average out
    instead of each day being judged against the static target alone.
    Falls back to base_target when there is no history.
    """
    if not intake_history or base_target <= 0:
        return float(base_target)
    recent = intake_history[-window:]
    avg = sum(recent) / len(recent)
    low, high = 0.8 * base_target, 1.2 * base_target
    return float(min(max(avg, low), high))
```

**Step 2: Unit test** `backend/tests/test_calculator.py` (append)

```python
def test_rolling_target_averages_out():
    base = 2000.0
    # yesterday 600, day before 3000 -> avg 1800, within clamp -> ~1800
    assert math.isclose(rolling_target([3000.0, 600.0], base), 1800.0, rel_tol=1e-6)

def test_rolling_target_clamps_high():
    base = 2000.0
    # all 5000 -> avg 5000, clamp to 1.2*base=2400
    assert math.isclose(rolling_target([5000.0]*7, base), 2400.0, rel_tol=1e-6)

def test_rolling_target_empty_uses_base():
    assert math.isclose(rolling_target([], 2000.0), 2000.0, rel_tol=1e-6)
```

**Step 3: Run** `python -m pytest tests/test_calculator.py -v` → PASS (3 new + existing).

**Step 4: Commit**

```bash
git add backend/app/calculator.py backend/tests/test_calculator.py
git commit -m "feat: rolling calorie budget helper + tests"
```

---

### Task 9: Expose rolling budget endpoint (backend)

**Objective:** Frontend can fetch today's rolling target + remaining calories.

**Files:**
- Modify: `backend/app/main.py` (add `GET /calories/budget`)
- Modify: `backend/app/crud.py` (helper to get latest target for a user)

**Step 1: Add a helper in `crud.py` to read the user's latest `target_calories`**

```python
def latest_target_calories(db: Session, user_id: int) -> float:
    from app import models as m
    p = db.query(m.UserProfile).filter(m.UserProfile.user_id == user_id)\
           .order_by(m.UserProfile.id.desc()).first()
    if p is None:
        return 0.0
    r = db.query(m.CalcResult).filter(m.CalcResult.profile_id == p.id).first()
    return r.target_calories if r else 0.0
```

**Step 2: Add budget endpoint**

```python
from app.calculator import rolling_target

@app.get("/calories/budget")
def calorie_budget(user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    base = latest_target_calories(db, user.id)
    logs = list_calories(db, user.id, days=7)
    history = [c.kcal for c in logs]
    today = date.today().isoformat()
    today_kcal = next((c.kcal for c in logs if c.date == today), 0.0)
    target = rolling_target(history, base, window=7)
    return {
        "base_target": base,
        "rolling_target": target,
        "today_kcal": today_kcal,
        "remaining": target - today_kcal,
    }
```

Add `from datetime import date` to `main.py` imports.

**Step 3: Write test** `backend/tests/test_calories.py` (append)

```python
def test_budget_endpoint():
    h = {"Authorization": f"Bearer {_tok()}"}
    client.post("/calculate", json={"name": "C", "gender": "male", "age": 30,
        "height_cm": 180, "weight_kg": 80, "goal": "maintain"}, headers=h)
    client.post("/calories", json={"date": "2026-07-16", "kcal": 600}, headers=h)
    b = client.get("/calories/budget", headers=h).json()
    assert b["rolling_target"] > 0
    assert b["remaining"] == b["rolling_target"] - b["today_kcal"]
```

**Step 4: Run** `python -m pytest tests/test_calories.py -v` → PASS.

**Step 5: Commit**

```bash
git add backend/app/main.py backend/app/crud.py backend/tests/test_calories.py
git commit -m "feat: /calories/budget rolling target endpoint"
```

---

### Task 10: Reset + reseed the DB (backend, run once)

**Objective:** Apply new tables/columns (SQLite can't alter) and load seed data.

**Files:**
- Backend DB file `backend/app.db` (delete + recreate)

**Step 1: Stop any running backend server, then:**

```bash
cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate
rm -f app.db
python -c "from app.database import init_db; init_db()"
python seed_recipes.py
python seed_conditions.py
python seed_admin.py
```

Expected output: `seeded N recipes`, `seeded conditions`, `admin 'admin' created`.

**Step 2: Smoke-test the full suite on the fresh DB**

Run: `cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -m pytest -q`
Expected: all pass.

**Step 3: Commit** (no code change; DB is gitignored. Skip commit or note in PR.)

---

### Task 11: Frontend — strengthen `AuthScreen` (username≥6, password≥8, confirm)

**Objective:** Match backend validation on the client; add confirm-password field + inline errors.

**Files:**
- Modify: `frontend/src/components/AuthScreen.jsx`
- Modify: `frontend/src/api.js` (`register` to send `confirm_password`)

**Step 1: Update `register` in `api.js`**

Old: `body: JSON.stringify({ username, password }),`
New: `body: JSON.stringify({ username, password, confirm_password }),`

**Step 2: Rewrite `AuthScreen.jsx` register form**

```jsx
import { useState } from "react";
import { register, login } from "../api";

export default function AuthScreen({ onDone }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (mode === "register") {
      if (username.length < 6) { setError("Username must be at least 6 characters"); return; }
      if (password.length < 8) { setError("Password must be at least 8 characters"); return; }
      if (password !== confirm) { setError("Passwords do not match"); return; }
    }
    try {
      if (mode === "login") await login(username, password);
      else await register(username, password, confirm);
      onDone?.();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form onSubmit={submit}>
      <h1>{mode === "login" ? "Welcome back" : "Create account"}</h1>
      <input className="input" placeholder="Username (min 6)" value={username}
        onChange={(e) => setUsername(e.target.value)} />
      <input className="input" type="password" placeholder="Password (min 8)" value={password}
        onChange={(e) => setPassword(e.target.value)} />
      {mode === "register" && (
        <input className="input" type="password" placeholder="Confirm password" value={confirm}
          onChange={(e) => setConfirm(e.target.value)} />
      )}
      {error && <p style={{ color: "red" }}>{error}</p>}
      <button className="btn" type="submit">{mode === "login" ? "Log in" : "Sign up"}</button>
      <button className="btn ghost" type="button" onClick={() => { setError(""); setMode(mode === "login" ? "register" : "login"); }}>
        {mode === "login" ? "Need an account?" : "Have an account?"}
      </button>
    </form>
  );
}
```

**Step 3: Manual check (dev server):** register with short username/password → inline error; mismatch → error; valid → proceeds.

**Step 4: Commit**

```bash
git add frontend/src/components/AuthScreen.jsx frontend/src/api.js
git commit -m "feat: stronger registration UI (min lengths + confirm password)"
```

---

### Task 12: Frontend — expose `is_admin` + `me` in App and tabs (frontend)

**Objective:** Drive the admin-only recipe tab from `me.is_admin`; surface conditions selection.

**Files:**
- Modify: `frontend/src/App.jsx` (read `me`, store `isAdmin`, add Admin tab)
- Modify: `frontend/src/api.js` (no change needed; `getMe` already returns `is_admin`)

**Step 1: In `App.jsx`, load `is_admin` on login**

Add state `const [isAdmin, setIsAdmin] = useState(false);`. In `checkProfile`'s `getMe()` chain (or a new effect), set `setIsAdmin(me.is_admin)`. Simplest: extend the existing `useEffect` that calls `checkProfile` to also fetch `getMe()` and set `setIsAdmin(me.is_admin)`.

**Step 2: Render Admin tab only for admins**

```jsx
{isAdmin && (
  <button className={`tab ${view === "admin" ? "active" : ""}`} onClick={() => setView("admin")}>Admin</button>
)}
{view === "admin" && isAdmin && <AdminRecipesTab />}
```

(Import `AdminRecipesTab` at top.)

**Step 3: Commit**

```bash
git add frontend/src/App.jsx
git commit -m "feat: show admin tab only for admin users"
```

---

### Task 13: Frontend — `AdminRecipesTab` (add/edit/delete recipes, admin-only)

**Objective:** The admin can manage recipes via the existing admin endpoints. Regular users never see this (requirement satisfied).

**Files:**
- Create: `frontend/src/components/AdminRecipesTab.jsx`
- Modify: `frontend/src/api.js` (add `createRecipe`, `updateRecipe`, `deleteRecipe`, `getRecipes` already exists)

**Step 1: Add API helpers**

```js
export async function createRecipe(payload) {
  const res = await fetch(`${BASE}/recipes`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Create failed");
  return res.json();
}
export async function updateRecipe(id, payload) {
  const res = await fetch(`${BASE}/recipes/${id}`, { method: "PUT", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Update failed");
  return res.json();
}
export async function deleteRecipe(id) {
  const res = await fetch(`${BASE}/recipes/${id}`, { method: "DELETE", headers: jsonHeaders() });
  if (!res.ok) throw new Error("Delete failed");
  return res.json();
}
```

**Step 2: Build `AdminRecipesTab.jsx`** — list recipes (via `getRecipes`), each with Edit/Delete buttons; a form (title, description, base_portions, tags, allergens, ingredients) to create/edit; call the helpers above; reload list after each action. Gate is implicit because the tab only renders for admins. On 403 (non-admin), show "Not authorized".

**Step 3: Manual check (dev server, login as `admin`):** create a recipe → appears in list; edit → updates; delete → removed. Login as a normal user → no Admin tab, and calling `POST /recipes` directly returns 403.

**Step 4: Commit**

```bash
git add frontend/src/components/AdminRecipesTab.jsx frontend/src/api.js
git commit -m "feat: admin recipe management UI (add/edit/delete)"
```

---

### Task 14: Frontend — `WorkoutTab` (frontend)

**Objective:** Users log exercises with sets/reps/weight per day.

**Files:**
- Create: `frontend/src/components/WorkoutTab.jsx`
- Modify: `frontend/src/api.js` (add `logWorkout`, `getWorkouts`)
- Modify: `frontend/src/App.jsx` (add Workout tab for all logged-in users)

**Step 1: API helpers**

```js
export async function logWorkout(payload) {
  const res = await fetch(`${BASE}/workouts`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Log failed");
  return res.json();
}
export async function getWorkouts(date) {
  const qs = date ? `?date=${date}` : "";
  const res = await fetch(`${BASE}/workouts${qs}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
```

**Step 2: Build `WorkoutTab.jsx`** — date picker (default today), form (exercise, sets, reps, weight_kg), "Add" button → `logWorkout`; list today's entries grouped, showing total sets/volume per exercise.

**Step 3: Add tab in `App.jsx`** (all logged-in + hasProfile users): `<button ... onClick={() => setView("workout")}>Workout</button>` and `{view === "workout" && <WorkoutTab />}`.

**Step 4: Commit**

```bash
git add frontend/src/components/WorkoutTab.jsx frontend/src/api.js frontend/src/App.jsx
git commit -m "feat: workout tracker UI"
```

---

### Task 15: Frontend — `CalorieTab` with rolling budget (frontend)

**Objective:** Users log daily intake and see rolling target + remaining.

**Files:**
- Create: `frontend/src/components/CalorieTab.jsx`
- Modify: `frontend/src/api.js` (add `logCalories`, `getCalories`, `getBudget`)
- Modify: `frontend/src/App.jsx` (add Calorie tab)

**Step 1: API helpers**

```js
export async function logCalories(payload) {
  const res = await fetch(`${BASE}/calories`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Log failed");
  return res.json();
}
export async function getCalories(days = 7) {
  const res = await fetch(`${BASE}/calories?days=${days}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
export async function getBudget() {
  const res = await fetch(`${BASE}/calories/budget`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
```

**Step 2: Build `CalorieTab.jsx`** — on mount call `getBudget()` + `getCalories(7)`; show: base target, rolling target, today's kcal, remaining (color green if ≥0 else red). Input to log today's total kcal → `logCalories`; small 7-day bar list.

**Step 3: Add tab in `App.jsx`** (`Calorie`).

**Step 4: Commit**

```bash
git add frontend/src/components/CalorieTab.jsx frontend/src/api.js frontend/src/App.jsx
git commit -m "feat: calorie tracker UI with rolling budget"
```

---

### Task 16: Frontend — condition selection in ProfileTab (frontend)

**Objective:** Users pick conditions (e.g. diabetes) so recipe list auto-excludes sugary foods.

**Files:**
- Modify: `frontend/src/components/RecipesTab.jsx` (accept `exclude_conditions`)
- Modify: `frontend/src/components/ProfileTab.jsx` (add a conditions multi-select persisted to the user; reuse a new `/users/me/conditions` or store in `allergies`-style field)

**Decision (simplest, YAGNI):** Add a `conditions` JSON column to `User` (mirrors `allergies`), a `PATCH /users/me/conditions` endpoint, and have `RecipesTab` read `me.conditions` and pass `exclude_conditions`. This parallels the existing allergies flow exactly.

**Step 1 (backend):** Add `conditions = Column(JSON, default=list)` to `User`; add `ConditionsIn` + `PATCH /users/me/conditions` mirroring `allergies` (in `schemas.py`, `main.py`, `crud.update_conditions`). Reseed not required (new nullable column — but SQLite can't add columns; include in the Task 10 DB reset).

**Step 2 (frontend):** `ProfileTab` shows a checklist of conditions (diabetes, hypertension, …) loaded from `getMe()` and saved via `updateConditions`. `RecipesTab` reads `me.conditions` and appends `exclude_conditions=me.conditions.join(",")` to the recipes request.

**Step 3: Test** (manual + a backend test): with `conditions=["diabetes"]`, `GET /recipes?exclude_conditions=diabetes` returns no `sugary` recipes.

**Step 4: Commit**

```bash
git add backend/app/models.py backend/app/schemas.py backend/app/crud.py backend/app/main.py \
        frontend/src/components/ProfileTab.jsx frontend/src/components/RecipesTab.jsx frontend/src/api.js
git commit -m "feat: user conditions + recipe filtering by condition"
```

---

### Task 17: Full verification (backend + frontend)

**Objective:** Prove everything works end-to-end.

**Backend:**
```bash
cd C:\Users\narci\Desktop\healthapp\backend && source venv/Scripts/activate && python -m pytest -q
```
Expected: all pass (auth validation, conditions exclusion, workouts, calories, rolling budget).

**Frontend build:**
```bash
cd C:\Users\narci\Desktop\healthapp\frontend && npm run build
```
Expected: build succeeds with no errors.

**Manual (dev servers):**
1. Register with short username (<6) / short password (<8) / mismatch → blocked (UI + API 422).
2. Login as normal user → Calculator/Profile/Recipes/Workout/Calorie tabs; NO Admin tab; recipe list hides sugary when condition=diabetes.
3. Login as admin (`admin`/`admin123`) → Admin tab visible; create/edit/delete a recipe works.
4. Log a workout (Bench press, 3 sets, 10 reps, 60 kg) → appears in list.
5. Log calories 600 today, 3000 yesterday → budget/remaining reflects rolling average (e.g. ~1800 target, remaining ~1200).

---

## Files likely to change

Backend (`backend/`):
- `app/models.py` — `Condition`, `recipe_conditions`, `WorkoutLog`, `CalorieLog`, `User.conditions`
- `app/schemas.py` — `RegisterIn`, `WorkoutIn/Out`, `CalorieIn/Out`, `ConditionsIn`
- `app/crud.py` — `create_condition`, `create_workout`, `list_workouts`, `upsert_calorie`, `list_calories`, `latest_target_calories`, `update_conditions`
- `app/calculator.py` — `rolling_target`
- `app/main.py` — condition filter param, `/workouts`, `/calories`, `/calories/budget`, `PATCH /users/me/conditions`
- `seed_recipes.py`, `seed_conditions.py` (new), `seed_admin.py`
- `tests/test_register_validation.py` (new), `tests/test_workouts.py` (new), `tests/test_calories.py` (new); update `test_api.py`, `test_recipes.py`, `test_admin_recipes.py`

Frontend (`frontend/`):
- `src/App.jsx` — `isAdmin` state, Admin/Workout/Calorie tabs
- `src/api.js` — `register` confirm, recipe admin helpers, workout/calorie/budget helpers
- `src/components/AuthScreen.jsx` — validation + confirm
- `src/components/AdminRecipesTab.jsx` (new)
- `src/components/WorkoutTab.jsx` (new)
- `src/components/CalorieTab.jsx` (new)
- `src/components/ProfileTab.jsx`, `src/components/RecipesTab.jsx` — conditions

---

## Risks / tradeoffs / open questions

- **SQLite migration:** `create_all` won't add new columns to `app.db`. The plan deletes `app.db` and reseeds (Task 10). Any non-seed data is lost — acceptable for a dev app; flag if you have important local data.
- **Rolling budget formula:** The clamp `[0.8, 1.2] * base_target` is a suggested default. If you want stricter daily adherence (no averaging) or wider averaging, change `rolling_target` in `calculator.py`. Window is 7 days. **Open question: do you want the budget to be the rolling average of intake, or the rolling average of *remaining* (deficit/surplus carried forward)?** Current plan averages intake vs. target. Tell me if you'd prefer a "calorie deficit bank" model instead.
- **Conditions scope:** Plan implements `diabetes → sugary` as the proof case. More conditions (hypertension → `high_sodium`, etc.) follow the same `Condition.excluded_tags` pattern — add rows in `seed_conditions.py`.
- **`conditions` column + DB reset:** Adding `User.conditions` requires the Task 10 reset. Done there.
- **Admin UI auth:** The admin endpoints already enforce `get_admin_user`; the frontend Admin tab only renders for `is_admin`, and direct API calls by non-admins return 403. Regular users have no recipe-management buttons (your requirement).
- **Recipe create form completeness:** `AdminRecipesTab` should support ingredients/tags/allergens to match `RecipeCreate`; keep the form minimal but functional.

---

## Execution handoff

Plan complete. Ready to execute using subagent-driven-development — I'll dispatch a fresh subagent per task with two-stage review (spec compliance then code quality). **One open question before execution: the rolling calorie budget model (intake-average vs. deficit-bank).** Confirm or I'll proceed with the intake-average + clamp default.
