# HealthApp Workout Clarity, Macro Budgets & UI Color — Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** Fix workout-tracker ambiguity (label reps/kg, kg↔lbs switch, rename sessions, load previous sessions as templates), add per-macro calorie budgets with colored progress bars, and give the whole app a logo + gradient/color polish.

**Architecture:** Two new user-facing fields need a SQLite reset: `WorkoutSession.name` (rename) and `User.unit_pref` (kg/lbs). Weight is always stored in kg canonically; the UI converts to/from lbs using 1 kg = 2.20462 lbs. The calorie budget endpoint gains macro targets (from the user's latest `CalcResult`) + today's macro intake so the UI can render 4 colored progress bars. Everything else is additive.

**Tech Stack:** FastAPI + SQLAlchemy (SQLite), Pydantic v2; React 19 + Vite. CSS in `frontend/src/index.css`.

---

## Current state (verified this turn)
- `WorkoutSet` has `reps` + `weight_kg`. UI shows `s.reps×s.weight_kg` with NO labels and no unit — that's the "don't know if kg or reps" confusion. `WorkoutSession` has no `name`. No "load previous" exists.
- `CalorieLog` stores kcal + protein_g/carbs_g/fat_g. `GET /calories/budget` returns ONLY `{base_target, rolling_target, today_kcal, remaining}` — no macro targets, no today's macros.
- `User.unit_pref` does not exist. `MeOut` has no unit. There is no unit PATCH.
- `latest_target_calories(db, user_id)` returns only kcal; `CalcResult` (protein_g/carbs_g/fat_g) exists but isn't surfaced.
- UI: plain white card, no logo, no gradient. `.macro-pill` and bar helpers already exist in CSS.

## Assumptions / decisions
- Unit preference stored on `User.unit_pref` ∈ {"kg","lbs"}, default "kg". Persisted via `PATCH /users/me/unit` and shown in `MeOut`.
- Workout weight always stored as kg. lbs shown/typed only in the UI when unit=lbs; convert at the API boundary.
- "Load template" = `GET /workouts/{session_id}` returns the session; frontend copies `exercises`/`sets` into the builder so the user re-enters only reps/weight (editable).
- Macro bar colors per request: **protein = yellow (#ffc83d), carbs = blue (#1cb0f6), fat = red (#e63946)**, kcal = green (existing `--green`).
- DB reset drops local data; reseed restores recipes/conditions/admin (dev app).

---

## Task 1: Backend schema — session name + unit pref
**Objective:** Add `name` to WorkoutSession and `unit_pref` to User.

**Files:** `backend/app/models.py` (WorkoutSession ~line 124; User ~line 35), `backend/app/schemas.py` (WorkoutSessionIn/Out ~130; MeOut ~63; add `UnitIn`)

**Step 1:** models.py — add `name` to WorkoutSession and `unit_pref` to User
```python
class User(Base):
    ...
    is_admin = Column(Boolean, default=False, nullable=False)
    unit_pref = Column(String(4), default="kg", nullable=False)  # "kg" | "lbs"

class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)
    name = Column(String(120), default="")          # NEW: renameable label
    exercises = relationship("WorkoutExercise", cascade="all, delete-orphan")
```

**Step 2:** schemas.py — `WorkoutSessionIn` add `name: str = ""`; `WorkoutSessionOut` add `name: str = ""`; `MeOut` add `unit_pref: str = "kg"`; add:
```python
class UnitIn(BaseModel):
    unit_pref: str  # "kg" | "lbs"
```

Commit: `git commit -m "feat: workout session name + user unit_pref schema"`

---

## Task 2: Backend — rename, get-one, macro targets, unit PATCH
**Objective:** Endpoints for rename, fetch one session (template), macro budget, unit pref.

**Files:** `backend/app/crud.py`, `backend/app/main.py`, `backend/app/schemas.py`

**Step 1: crud.py** — add helpers (after `list_workout_sessions`):
```python
def rename_workout_session(db, session_id, user_id, name):
    s = db.query(models.WorkoutSession).filter(
        models.WorkoutSession.id == session_id,
        models.WorkoutSession.user_id == user_id).first()
    if s is None:
        return None
    s.name = name
    db.commit(); db.refresh(s)
    return s

def latest_target_macros(db, user_id):
    from app import models as m
    p = db.query(m.UserProfile).filter(m.UserProfile.user_id == user_id)\
           .order_by(m.UserProfile.id.desc()).first()
    if p is None:
        return (0.0, 0.0, 0.0)
    r = db.query(m.CalcResult).filter(m.CalcResult.profile_id == p.id).first()
    if not r:
        return (0.0, 0.0, 0.0)
    return (r.protein_g, r.carbs_g, r.fat_g)

def set_unit_pref(db, user_id, unit):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if u is None:
        return None
    u.unit_pref = unit
    db.commit(); db.refresh(u)
    return u
```

**Step 2: main.py** — import `rename_workout_session, latest_target_macros, set_unit_pref`; add endpoints:
```python
@app.get("/workouts/{session_id}", response_model=WorkoutSessionOut)
def get_workout_session(session_id: int,
                        user: models.User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    s = db.query(models.WorkoutSession).filter(
        models.WorkoutSession.id == session_id,
        models.WorkoutSession.user_id == user.id).first()
    if s is None:
        raise HTTPException(status_code=404, detail="session not found")
    return WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date, name=s.name or "",
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises])

@app.patch("/workouts/{session_id}", response_model=WorkoutSessionOut)
def rename_workout(session_id: int, data: WorkoutSessionIn,
                   user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    s = rename_workout_session(db, session_id, user.id, data.name or "")
    if s is None:
        raise HTTPException(status_code=404, detail="session not found")
    return WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date, name=s.name or "",
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises])

@app.patch("/users/me/unit", response_model=MeOut)
def patch_unit(data: UnitIn,
               user: models.User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    u = set_unit_pref(db, user.id, data.unit_pref)
    return MeOut(id=u.id, username=u.username, is_admin=u.is_admin,
                 allergies=u.allergies or [], conditions=u.conditions or [],
                 unit_pref=u.unit_pref)
```
Also update the two existing `WorkoutSessionOut(...)` constructors in POST/GET `/workouts` to pass `name=s.name or ""`.

**Step 3: `GET /calories/budget`** — extend (main.py ~239):
```python
@app.get("/calories/budget")
def calorie_budget(user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    base = latest_target_calories(db, user.id)
    p_target, c_target, f_target = latest_target_macros(db, user.id)
    logs = list_calories(db, user.id, days=7)
    history = [c.kcal for c in logs]
    today = date.today().isoformat()
    today_row = next((c for c in logs if c.date == today), None)
    today_kcal = today_row.kcal if today_row else 0.0
    t_p = today_row.protein_g if today_row else 0.0
    t_c = today_row.carbs_g if today_row else 0.0
    t_f = today_row.fat_g if today_row else 0.0
    target = rolling_target(history, base, window=7)
    return {
        "base_target": base,
        "rolling_target": target,
        "today_kcal": today_kcal,
        "remaining": target - today_kcal,
        "macro_targets": {"protein_g": p_target, "carbs_g": c_target, "fat_g": f_target},
        "today_macros": {"protein_g": t_p, "carbs_g": t_c, "fat_g": t_f},
    }
```
Also pass `unit_pref=user.unit_pref` into the budget response so the UI can label weight if needed:
```python
        "unit_pref": user.unit_pref,
```

Commit: `git commit -m "feat: workout rename/get-one, macro budget, unit pref endpoint"`

---

## Task 3: Backend tests
**Objective:** Cover rename, get-one, budget macros, unit patch.

**Files:** `backend/tests/test_workouts.py` (append), `backend/tests/test_calories.py` (append)

```python
# test_workouts.py
def test_rename_workout_session():
    h = {"Authorization": f"Bearer {_tok()}"}
    s = client.post("/workouts", json={"date":"2026-07-17","exercises":[{"name":"A","sets":[{"reps":5,"weight_kg":20}]}]}, headers=h).json()
    r = client.patch(f"/workouts/{s['id']}", json={"name":"Push Day"}, headers=h)
    assert r.status_code == 200 and r.json()["name"] == "Push Day"

def test_get_single_workout_session():
    h = {"Authorization": f"Bearer {_tok()}"}
    s = client.post("/workouts", json={"date":"2026-07-17","exercises":[{"name":"A","sets":[{"reps":5,"weight_kg":20}]}]}, headers=h).json()
    one = client.get(f"/workouts/{s['id']}", headers=h).json()
    assert one["id"] == s["id"] and len(one["exercises"]) == 1
```
```python
# test_calories.py
def test_budget_includes_macros():
    h = {"Authorization": f"Bearer {_tok()}"}
    client.post("/calculate", json={"name":"M","gender":"male","age":30,"height_cm":180,"weight_kg":80,"goal":"maintain"}, headers=h)
    b = client.get("/calories/budget", headers=h).json()
    assert "macro_targets" in b and "today_macros" in b
    assert b["macro_targets"]["protein_g"] > 0
```
Run: `cd backend && source venv/Scripts/activate && python -m pytest tests/test_workouts.py tests/test_calories.py -q` → PASS.
Commit: `git commit -m "test: workout rename/get-one + macro budget"`

---

## Task 4: DB reset + reseed
**Objective:** Apply new columns/tables (SQLite can't ALTER).

```bash
cd backend && source venv/Scripts/activate
rm -f app.db
python -c "from app.database import init_db; init_db()"
python seed_recipes.py && python seed_conditions.py && python seed_admin.py
```
Run full suite: `python -m pytest -q` → ALL PASS. Commit: `git commit -m "chore: reset+reseed DB for session name + unit_pref"`

---

## Task 5: Frontend api.js helpers
**Objective:** Expose new backend calls.

**Files:** `frontend/src/api.js`

Append:
```js
export async function getWorkoutSession(id) {
  const res = await fetch(`${BASE}/workouts/${id}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load session");
  return res.json();
}
export async function renameWorkout(id, name) {
  const res = await fetch(`${BASE}/workouts/${id}`, { method: "PATCH",
    headers: jsonHeaders(), body: JSON.stringify({ name }) });
  if (!res.ok) throw new Error("Rename failed");
  return res.json();
}
export async function setUnit(unit_pref) {
  const res = await fetch(`${BASE}/users/me/unit`, { method: "PATCH",
    headers: jsonHeaders(), body: JSON.stringify({ unit_pref }) });
  if (!res.ok) throw new Error("Unit update failed");
  return res.json();
}
```
Commit: `git commit -m "feat: api helpers for workout template/rename + unit"`

---

## Task 6: WorkoutTab — labels, kg/lbs switch, rename, load template
**Objective:** Make sets unambiguous, add unit toggle, rename, and template loading.

**Files:** `frontend/src/components/WorkoutTab.jsx`, `frontend/src/api.js` (done), `frontend/src/App.jsx` (load unit_pref into a shared spot — simplest: fetch in WorkoutTab via getMe)

**Step 1:** Add constants + unit helpers at top of WorkoutTab.jsx:
```js
const KG_PER_LB = 2.20462;
const toKg = (v, unit) => (unit === "lbs" ? Number(v) / KG_PER_LB : Number(v));
const fromKg = (v, unit) => (unit === "lbs" ? Number(v) * KG_PER_LB : Number(v));
```

**Step 2:** State: `const [unit, setUnit] = useState("kg"); const [sessionName, setSessionName] = useState("");`
On mount, load unit from `getMe()`:
```js
useEffect(() => { getMe().then((m) => m.unit_pref && setUnit(m.unit_pref)).catch(()=>{}); }, []);
```

**Step 3:** In the set-builder, show explicit labels and convert:
- Weight input placeholder becomes `Weight (${unit})`; store kg via `toKg(curWeight, unit)`.
- Preview row renders: `Set {i+1}: {s.reps} reps · {Math.round(fromKg(s.weight_kg, unit)*10)/10} {unit}`.
- The "This session" exercise cards render each set as `{st.reps} reps · {fromKg(st.weight_kg, unit)} {unit}`.

**Step 4:** Unit toggle (top of tab):
```jsx
<label>Units:
  <select value={unit} onChange={async (e) => { const u = e.target.value; setUnit(u); try { await setUnit(u); } catch {} }}>
    <option value="kg">kg</option>
    <option value="lbs">lbs</option>
  </select>
</label>
```

**Step 5:** Session name field + rename on logged sessions:
```jsx
<input className="input" placeholder="Workout name (optional)" value={sessionName} onChange={(e)=>setSessionName(e.target.value)} />
```
In `submitSession`, send `name: sessionName` in the payload. For a logged session card, add a "Rename" button calling `renameWorkout(s.id, newName)` then `load()`.

**Step 6:** Load template — add a "Load previous as template" select of past sessions:
```jsx
{sessions.length > 0 && (
  <div>
    <label>Load template:
      <select onChange={async (e) => {
        if (!e.target.value) return;
        const tpl = await getWorkoutSession(Number(e.target.value));
        // copy exercises/sets into builder (reps editable, weight editable)
        setExercises(tpl.exercises.map((ex) => ({
          name: ex.name,
          sets: ex.sets.map((st) => ({ reps: st.reps, weight_kg: st.weight_kg })),
        })));
        setSessionName(tpl.name || "");
        e.target.value = "";
      }}>
        <option value="">Choose a past session…</option>
        {sessions.map((s) => <option key={s.id} value={s.id}>{s.name || s.date} ({s.date})</option>)}
      </select>
    </label>
  </div>
)}
```

**Step 7:** Build `cd frontend && npm run build` → success. Commit.

---

## Task 7: CalorieTab — macro budgets + colored bars
**Objective:** Show kcal + protein/carbs/fat budgets with red/blue/yellow bars.

**Files:** `frontend/src/components/CalorieTab.jsx`

**Step 1:** In `load()`, budget now has `macro_targets` + `today_macros`. Render four progress blocks:
```jsx
{budget && (
  <MacroBar label="Calories" color="var(--green)"
    value={budget.today_kcal} target={budget.rolling_target} unit="kcal" />
  <MacroBar label="Protein" color="#ffc83d"
    value={budget.today_macros.protein_g} target={budget.macro_targets.protein_g} unit="g" />
  <MacroBar label="Carbs" color="#1cb0f6"
    value={budget.today_macros.carbs_g} target={budget.macro_targets.carbs_g} unit="g" />
  <MacroBar label="Fat" color="#e63946"
    value={budget.today_macros.fat_g} target={budget.macro_targets.fat_g} unit="g" />
)}
```
Define a small `MacroBar` component in the same file:
```jsx
function MacroBar({ label, color, value, target, unit }) {
  const pct = target > 0 ? Math.min((value / target) * 100, 100) : 0;
  const over = target > 0 && value > target;
  return (
    <div style={{ margin: "10px 0", textAlign: "left" }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
        <span>{label}</span>
        <span>{Math.round(value)} / {Math.round(target)} {unit}</span>
      </div>
      <div style={{ background: "#eee", borderRadius: 999, height: 14, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: 14, background: over ? "#e63946" : color, borderRadius: 999 }} />
      </div>
    </div>
  );
}
```
Keep the existing kcal intake log form + 7-day history (with macro pill). Build → success. Commit.

---

## Task 8: UI polish — logo + gradient + color
**Objective:** Add a brand/logo header and a colorful gradient background; make the app less bland.

**Files:** `frontend/src/index.css`, `frontend/src/App.jsx`, `frontend/src/components/AuthScreen.jsx`

**Step 1: index.css** — replace `--bg`/body and add brand + gradient + colored accents:
```css
:root {
  --green: #58cc02; --green-dark: #46a302;
  --purple: #6c5ce7; --blue: #1cb0f6; --yellow: #ffc83d; --red: #e63946;
  --ink: #3c3c3c; --muted: #8a8a8a;
  --bg1: #e0f7fa; --bg2: #f1f8e9; --bg3: #fff3e0;
  --card: #ffffff; --radius: 18px; --shadow: 0 10px 30px rgba(0,0,0,0.10);
}
body {
  margin: 0; font-family: "Nunito","Baloo 2",system-ui,sans-serif;
  background: linear-gradient(135deg, var(--bg1), var(--bg2) 50%, var(--bg3));
  background-attachment: fixed; color: var(--ink); min-height: 100vh;
}
.app { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px; }
.card {
  background: var(--card); border-radius: var(--radius); box-shadow: var(--shadow);
  width: 100%; max-width: 480px; padding: 28px; text-align: center;
  border: 1px solid rgba(255,255,255,0.6);
}
.brand { display: flex; align-items: center; justify-content: center; gap: 10px; margin-bottom: 8px; }
.brand .logo {
  width: 40px; height: 40px; border-radius: 12px;
  background: linear-gradient(135deg, var(--green), var(--blue));
  display: grid; place-items: center; font-size: 22px; box-shadow: var(--shadow);
}
.brand h2 { margin: 0; font-size: 20px; font-weight: 900; letter-spacing: .3px; }
.tab.active { border-color: var(--blue); color: var(--blue); background: #eaf7ff; }
.btn.purple { background: var(--purple); box-shadow: 0 4px 0 #5649c4; }
.btn.blue { background: var(--blue); box-shadow: 0 4px 0 #1492cf; }
.btn.yellow { background: var(--yellow); color: #5a4500; box-shadow: 0 4px 0 #d9a521; }
.btn.red { background: var(--red); box-shadow: 0 4px 0 #b5302f; }
.tag-protein { background: #fff4d1; color: #9a7400; }
.tag-carbs { background: #e6f6ff; color: #0a6ca8; }
.tag-fat { background: #ffe3e3; color: #b5302f; }
```
(Merge with the existing `.recipe-grid`, `.tabs`, `.detail-modal`, `.macro-pill`, `.ingredient-row` rules already present — keep them, only ADD the above.)

**Step 2: App.jsx** — add brand header above the card content (inside `.card`, before tabs / AuthScreen):
```jsx
<div className="brand">
  <div className="logo">🥗</div>
  <h2>HealthApp</h2>
</div>
```
Place it once at top of `.card` (works for both logged-in and AuthScreen if you also add it there).

**Step 3: AuthScreen.jsx** — add the same `.brand` block at the top.

Build → success. Commit: `git commit -m "style: logo, gradient background, colored accents"`

---

## Task 9: Final verification
**Backend:** `cd backend && source venv/Scripts/activate && python -m pytest -q` → ALL PASS.
**Frontend:** `cd frontend && npm run build` → success.
**Runtime curl (ad-hoc):**
1. `PATCH /users/me/unit` {"unit_pref":"lbs"} → MeOut.unit_pref == "lbs".
2. `POST /workouts` with name "Push Day" → `GET /workouts/{id}` returns name; `PATCH` rename works.
3. `GET /calories/budget` returns `macro_targets` + `today_macros` with protein_g>0 after `/calculate`.
4. Workout set labels show "reps" and unit in UI (manual/visual; covered by build + logic).
Commit: `git commit -m "chore: finalize workout clarity, macro budgets, UI color"`

---

## Risks / open questions
- **DB reset wipes local data** (dev app) — expected; reseed restores recipes/conditions/admin.
- **Unit conversion edge:** lbs input rounds on display; stored kg is precise. Fine for fitness tracking.
- **Macro targets require a calculated profile** — if user has no profile, `macro_targets` are 0 and bars show empty (handled: `pct` guards `target>0`).
- **search_files errors on this repo path** — use terminal `grep` for inspection, not the search_files tool.
- Logo is an emoji (🥗) to avoid binary assets; swap for an SVG later if desired.
