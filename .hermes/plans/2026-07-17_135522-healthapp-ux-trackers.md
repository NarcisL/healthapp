# HealthApp UX & Tracker Enhancements — Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Add a recipe detail view (image, ingredients, instructions, rating), rebuild the workout logger to capture whole sessions with multiple exercises + sets, add macro tracking to the calorie logger, and tidy up the UI.

**Architecture:** The recipe detail endpoint already has backend support (`get_recipe_out` exists in `crud.py`); we only add the GET route + a click-to-open detail panel. The workout and calorie features require **schema changes** (new `WorkoutSession`/`WorkoutSet` tables; macro columns on `CalorieLog`), so the SQLite DB must be reset and reseeded once. Frontend logging is rebuilt in React local state and submitted as a single session.

**Tech Stack:** FastAPI + SQLAlchemy (SQLite), Pydantic v2; React 19 + Vite; CSS variables in `frontend/src/index.css`.

---

## Current state (verified this turn)
- `RecipeOut` already returns `image_url`, `instructions`, `ingredients`, `avg_rating`, `rating_count`, `my_rating`. `crud.get_recipe_out(db, recipe_id, user_id)` already exists but is NOT exposed via a GET route.
- `WorkoutLog` is one row per exercise (flushed per rep). The new requirement is a **session** = many exercises, each with many sets. This needs new tables.
- `CalorieLog` has `kcal` + `note` only. Macros (protein/carbs/fat) need new columns.
- `RecipeCard` currently does NOT render `image_url`.

## Assumptions / decisions
- Workout: keep it simple — a session is a `date` + list of `{exercise, sets:[{reps,weight_kg}]}`. Persist as `WorkoutSession` (1 row) + `WorkoutSet` (N rows). `GET /workouts` returns sessions with nested sets.
- Calorie macros are optional per entry (default 0). UI accepts protein/carbs/fat grams.
- Recipe detail opens inline (expand in place) to avoid routing changes — keeps it KISS.
- DB reset drops all local data; reseed restores the 8 recipes + conditions + admin. (Dev app.)

---

## Task 1: Recipe detail GET endpoint (backend)
**Objective:** Expose a single-recipe endpoint so the frontend can show everything about one recipe.

**Files:**
- Modify: `backend/app/main.py` (after the `/recipes` GET, ~line 146)
- Test: `backend/tests/test_recipes.py`

**Step 1: Write failing test**
```python
def test_get_single_recipe():
    tok = _token("singleuser1")
    h = {"Authorization": f"Bearer {tok}"}
    all_r = client.get("/recipes", headers=h).json()
    rid = all_r[0]["id"]
    one = client.get(f"/recipes/{rid}", headers=h).json()
    assert one["id"] == rid
    assert "instructions" in one
    assert isinstance(one["ingredients"], list)
```
Run: `python -m pytest tests/test_recipes.py::test_get_single_recipe -q` → FAIL (404, route missing)

**Step 2: Add the route in `main.py`**
```python
@app.get("/recipes/{recipe_id}", response_model=RecipeOut)
def recipe_detail(recipe_id: int,
                  user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    out = get_recipe_out(db, recipe_id, user.id)
    if out is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return out
```

**Step 3: Run test** → PASS. Commit: `git commit -m "feat: GET /recipes/{id} detail endpoint"`

---

## Task 2: Render recipe image in the list (frontend)
**Objective:** Show `image_url` thumbnail on each recipe card in the list.

**Files:**
- Modify: `frontend/src/components/RecipeCard.jsx`
- Style: `frontend/src/index.css` (add `.recipe-img`)

**Step 1: Add CSS class** (append to `index.css`)
```css
.recipe-img { width: 100%; height: 160px; object-fit: cover; border-radius: 12px; margin: 8px 0; background: #eef; }
```

**Step 2: Render image in RecipeCard** (after `<h3>`)
```jsx
{recipe.image_url && (
  <img className="recipe-img" src={recipe.image_url} alt={recipe.title} />
)}
```

**Step 3: Build** `cd frontend && npm run build` → success. Commit.

---

## Task 3: Recipe detail panel (frontend)
**Objective:** Clicking a recipe opens its full detail (image, description, ingredients scaled by portions, instructions, rating).

**Files:**
- Modify: `frontend/src/components/RecipesTab.jsx` (track `open` recipe id, pass `onOpen`)
- Modify: `frontend/src/components/RecipeCard.jsx` (accept `onOpen`, clickable)
- Create: `frontend/src/api.js` add `getRecipe(id)`

**Step 1: Add api helper**
```js
export async function getRecipe(id) {
  const res = await fetch(`${BASE}/recipes/${id}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load recipe");
  return res.json();
}
```

**Step 2: RecipeCard becomes clickable**
```jsx
export default function RecipeCard({ recipe, myAllergens = [], onOpen }) {
  // ... keep existing state/handlers ...
  return (
    <div className="recipe-card" onClick={() => onOpen?.(recipe.id)} style={{ cursor: "pointer" }}>
      {/* existing content */}
    </div>
  );
}
```
(Keep rating stars working — stop propagation so clicking a star doesn't open detail: wrap star onClick with `e.stopPropagation()`.)

**Step 3: RecipesTab fetches detail on open**
```jsx
const [openId, setOpenId] = useState(null);
const [detail, setDetail] = useState(null);
const openRecipe = async (id) => {
  setOpenId(id);
  try { setDetail(await getRecipe(id)); } catch (e) { setError(e.message); }
};
// render:
{openId && detail && (
  <RecipeDetail recipe={detail} myAllergens={myAllergens} onClose={() => setOpenId(null)} />
)}
```
Create `frontend/src/components/RecipeDetail.jsx`: shows image, description, ingredients (with portions selector), instructions, tags, allergens, and the existing star rating (reuse rate logic — accept `onRated` to refresh).

**Step 4: Build** → success. Commit.

---

## Task 4: Workout schema — new models (backend)
**Objective:** Replace per-exercise logging with session-based logging (many exercises, each with many sets).

**Files:**
- Modify: `backend/app/models.py` (add `WorkoutSession`, `WorkoutSet`; keep `WorkoutLog` removed after reset)
- Modify: `backend/app/schemas.py` (add `WorkoutSetIn`, `WorkoutExerciseIn`, `WorkoutSessionIn`, `WorkoutSetOut`, `WorkoutExerciseOut`, `WorkoutSessionOut`)

**Step 1: models.py** (replace the `WorkoutLog` class with these two)
```python
class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)          # YYYY-MM-DD
    exercises = relationship("WorkoutExercise", cascade="all, delete-orphan")

class WorkoutExercise(Base):
    __tablename__ = "workout_exercises"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("workout_sessions.id"), nullable=False)
    name = Column(String(120), nullable=False)
    order_idx = Column(Integer, default=0)
    sets = relationship("WorkoutSet", cascade="all, delete-orphan")

class WorkoutSet(Base):
    __tablename__ = "workout_sets"
    id = Column(Integer, primary_key=True)
    exercise_id = Column(Integer, ForeignKey("workout_exercises.id"), nullable=False)
    reps = Column(Integer, nullable=False, default=1)
    weight_kg = Column(Float, nullable=False, default=0)
```

**Step 2: schemas.py** (replace `WorkoutIn`/`WorkoutOut`)
```python
class WorkoutSetIn(BaseModel):
    reps: int = Field(..., ge=1, le=1000)
    weight_kg: float = Field(0, ge=0, le=2000)

class WorkoutExerciseIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    sets: list[WorkoutSetIn] = []

class WorkoutSessionIn(BaseModel):
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    exercises: list[WorkoutExerciseIn] = []

class WorkoutSetOut(BaseModel):
    id: int
    reps: int
    weight_kg: float

class WorkoutExerciseOut(BaseModel):
    id: int
    name: str
    sets: list[WorkoutSetOut] = []

class WorkoutSessionOut(BaseModel):
    id: int
    user_id: int
    date: str
    exercises: list[WorkoutExerciseOut] = []
```

**Step 3: Commit schemas/models** (no run yet — reset happens in Task 8).

---

## Task 5: Workout CRUD + endpoints (backend)
**Objective:** Persist and return sessions with nested exercises/sets.

**Files:**
- Modify: `backend/app/crud.py` (replace `create_workout`/`list_workouts` with session versions)
- Modify: `backend/app/main.py` (replace `/workouts` POST+GET with session versions)
- Test: `backend/tests/test_workouts.py` (rewrite)

**Step 1: crud.py**
```python
def create_workout_session(db, user_id, data):
    s = models.WorkoutSession(user_id=user_id, date=data.date)
    db.add(s); db.flush()
    for i, ex in enumerate(data.exercises):
        e = models.WorkoutExercise(session_id=s.id, name=ex.name, order_idx=i)
        db.add(e); db.flush()
        for st in ex.sets:
            db.add(models.WorkoutSet(exercise_id=e.id, reps=st.reps, weight_kg=st.weight_kg))
    db.commit(); db.refresh(s)
    return s

def list_workout_sessions(db, user_id, date=None):
    q = db.query(models.WorkoutSession).filter(models.WorkoutSession.user_id == user_id)
    if date:
        q = q.filter(models.WorkoutSession.date == date)
    return q.order_by(models.WorkoutSession.date.desc()).all()
```

**Step 2: main.py** (replace both `/workouts` routes)
```python
@app.post("/workouts", response_model=WorkoutSessionOut)
def create_session(data: WorkoutSessionIn,
                   user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    s = create_workout_session(db, user.id, data)
    return WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date,
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises])

@app.get("/workouts", response_model=list[WorkoutSessionOut])
def get_sessions(date: str | None = None,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    rows = list_workout_sessions(db, user.id, date=date)
    return [WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date,
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises]) for s in rows]
```

**Step 3: Rewrite `test_workouts.py`** — cover: post a session with 2 exercises × multiple sets, list returns nested structure, requires auth.

**Step 4: Run** `python -m pytest tests/test_workouts.py -q` → after reset (Task 8) PASS. Commit.

---

## Task 6: Calorie macros — schema + CRUD + endpoint (backend)
**Objective:** Track protein/carbs/fat grams alongside kcal.

**Files:**
- Modify: `backend/app/models.py` (`CalorieLog` add `protein_g`, `carbs_g`, `fat_g`)
- Modify: `backend/app/schemas.py` (`CalorieIn`/`CalorieOut` add macros)
- Modify: `backend/app/crud.py` (`upsert_calorie` persist macros)
- Test: `backend/tests/test_calories.py`

**Step 1: models.py CalorieLog** — add after `kcal`:
```python
    protein_g = Column(Float, nullable=False, default=0)
    carbs_g = Column(Float, nullable=False, default=0)
    fat_g = Column(Float, nullable=False, default=0)
```

**Step 2: schemas.py** — add to `CalorieIn`:
```python
    protein_g: float = Field(0, ge=0, le=2000)
    carbs_g: float = Field(0, ge=0, le=2000)
    fat_g: float = Field(0, ge=0, le=2000)
```
and to `CalorieOut`: same three fields.

**Step 3: crud.upsert_calorie** — set `row.protein_g = data.protein_g` etc. in both branches.

**Step 4: test** — `test_calorie_macros_persisted`: log `{kcal:600, protein_g:40, carbs_g:50, fat_g:15}`, GET returns those values.

**Step 5: Run** (after reset) PASS. Commit.

---

## Task 7: Frontend — workout session builder
**Objective:** Build a whole session locally (add exercise, add sets, add more exercises) then log once.

**Files:**
- Rewrite: `frontend/src/components/WorkoutTab.jsx`
- Modify: `frontend/src/api.js` (`logWorkout` → send session shape)

**Step 1: api.js logWorkout** (unchanged signature, new payload)
```js
export async function logWorkout(payload) {
  const res = await fetch(`${BASE}/workouts`, { method: "POST", headers: jsonHeaders(),
    body: JSON.stringify(payload) });  // payload = { date, exercises:[{name, sets:[{reps,weight_kg}]}] }
  if (!res.ok) throw new Error("Log failed");
  return res.json();
}
```

**Step 2: WorkoutTab local state**
```jsx
const [exercises, setExercises] = useState([]);          // [{name, sets:[{reps,weight_kg}]}]
const [curName, setCurName] = useState("");
const [curReps, setCurReps] = useState(10);
const [curWeight, setCurWeight] = useState(0);
const [curSets, setCurSets] = useState([]);               // temp sets for the exercise being built

const addSetToExercise = () => setCurSets([...curSets, { reps: Number(curReps), weight_kg: Number(curWeight) }]);
const addExercise = () => {
  if (!curName.trim() || curSets.length === 0) { setError("Add a name and at least one set"); return; }
  setExercises([...exercises, { name: curName.trim(), sets: curSets }]);
  setCurName(""); setCurSets([]);
};
const removeExercise = (i) => setExercises(exercises.filter((_, idx) => idx !== i));
const submitSession = async (e) => {
  e.preventDefault();
  if (exercises.length === 0) { setError("Add at least one exercise"); return; }
  await logWorkout({ date, exercises });
  setExercises([]); setMsg("Workout logged");
  await load();
};
```
Render: exercise-name input + reps/weight + "Add set" (appends to `curSets` preview) + "Add exercise" (appends to `exercises` list). Below, list added exercises with their sets; a "Log entire workout" button submits all. Also show previously logged sessions from `getWorkouts(date)` (already returns nested).

**Step 3: Build** → success. Commit.

---

## Task 8: Frontend — calorie macro inputs + DB reset/reseed
**Objective:** Let users enter macros; reset the DB so new tables/columns exist.

**Files:**
- Modify: `frontend/src/components/CalorieTab.jsx` (add protein/carbs/fat inputs)
- Terminal: reset + reseed backend DB

**Step 1: CalorieTab inputs** — add three number inputs bound to `protein`/`carbs`/`fat`; include in `logCalories({ date, kcal, protein_g, carbs_g, fat_g })`. Show macros in the 7-day list (e.g. `${c.protein_g?.toFixed?.(0)}P/${c.carbs_g?.toFixed?.(0)}C/${c.fat_g?.toFixed?.(0)}F`).

**Step 2: DB reset + reseed (backend dir)**
```bash
cd backend && source venv/Scripts/activate
rm -f app.db
python -c "from app.database import init_db; init_db()"
python seed_recipes.py
python seed_conditions.py
python seed_admin.py
```
(Note: `seed_admin.py` already exists and creates admin/admin123. If missing, create it mirroring `crud.create_admin`.)

**Step 3: Run full suite** `python -m pytest -q` → ALL PASS. Commit.

---

## Task 9: UI tidy-up (CSS + layout)
**Objective:** Make the app less bland — better spacing, card grid for recipes, sticky tab bar, subtle motion.

**Files:**
- Modify: `frontend/src/index.css`
- Modify: `frontend/src/App.jsx` (wrap recipe list in a grid container; small layout tweaks)

**Step 1: index.css enhancements** (append)
```css
.recipe-grid { display: grid; grid-template-columns: 1fr; gap: 14px; }
@media (min-width: 520px) { .recipe-grid { grid-template-columns: 1fr 1fr; } }
.tabs { position: sticky; top: 0; background: var(--card); z-index: 5; padding-bottom: 8px; }
.tab { transition: all .15s ease; }
.card { animation: pop .25s ease; }
@keyframes pop { from { transform: scale(.98); opacity: .6; } to { transform: scale(1); opacity: 1; } }
.recipe-card:hover { border-color: var(--blue); }
.detail-modal { text-align: left; border: 2px solid #eee; border-radius: 16px; padding: 18px; margin: 12px 0; }
.ingredient-row { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #f0f0f0; }
.macro-pill { display:inline-block; background:#eaf7ff; color:#1a73e8; border-radius:999px; padding:2px 8px; font-size:12px; font-weight:800; margin:2px; }
```

**Step 2: App.jsx** — wrap `<RecipesTab/>` content or add a `.recipe-grid` wrapper inside RecipesTab around the map. Simplest: in RecipesTab, change `<div>` around the cards to `<div className="recipe-grid">`.

**Step 3: Build** `npm run build` → success. Commit.

---

## Task 10: Final verification
**Objective:** Prove every feature works end-to-end.

**Backend:** `cd backend && source venv/Scripts/activate && python -m pytest -q` → expect ALL PASS.
**Frontend:** `cd frontend && npm run build` → expect success (no errors).
**Runtime (ad-hoc curl):**
1. `GET /recipes/{id}` returns instructions + ingredients.
2. `POST /workouts` with 2 exercises × multiple sets → `GET /workouts` returns nested sets.
3. `POST /calories` with macros → `GET /calories` returns macros.
4. Recipe list JSON includes `image_url`.
Commit: `git commit -m "chore: finalize recipe detail, session workouts, calorie macros, UI polish"`.

---

## Risks / open questions
- **DB reset wipes local data** — expected for dev. If production data matters, use Alembic migrations instead (out of scope).
- **Recipe detail "expand vs route"** — plan uses inline expand (KISS). If user prefers a real page, switch to react-router later.
- **Macro accuracy** — user-entered macros are raw grams; no validation against kcal (4/4/9 rule). Keep simple per YAGNI.
- **`seed_admin.py` existence** — verify it exists; if not, create it (it was referenced in prior turn's reset command).
- search_files tool errors on this repo path — use `terminal grep` for inspections, not the search_files tool.
