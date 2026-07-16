# Fitness Calorie & Macro Calculator — Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task.

**Goal:** A sleek, Duolingo/Liftoff-style web app that asks the user for name, gender, age, height, weight, and fitness goal, then computes and displays their daily calorie needs and macro split (protein/carbs/fat) using a Python + SQL backend and a React frontend.

**Architecture:** React (Vite) single-page wizard collects inputs and POSTs to a FastAPI backend. The backend runs the Mifflin-St Jeor BMR formula + activity + goal adjustment to get target calories, derives macros, persists the profile + result in a SQLite DB (via SQLAlchemy), and returns JSON. Frontend renders a playful results screen with a big calorie number and macro bars.

**Tech Stack:**
- Frontend: React 18 + Vite, plain CSS (design system with CSS variables — no Tailwind, to stay self-contained)
- Backend: Python 3.11+ FastAPI + SQLAlchemy 2 + SQLite + Pydantic v2
- Testing: pytest (backend unit + API tests), no frontend test framework required (manual verify)

---

## 1. Calculations (the core math)

All values metric (kg, cm). Activity defaults to **sedentary 1.2** (no activity question in spec — documented default).

**BMR — Mifflin-St Jeor**
- Male:   `10*weight + 6.25*height - 5*age + 5`
- Female: `10*weight + 6.25*height - 5*age - 161`

**TDEE** = `BMR * 1.2` (sedentary default)

**Goal → calorie target** (applied to TDEE)
- `lose_weight`      → `TDEE * 0.80`  (20% deficit)
- `gain_muscle`      → `TDEE * 1.15`  (15% surplus)
- `body_recomp`      → `TDEE * 1.00`  (maintenance)
- `maintain`         → `TDEE * 1.00`

**Macros** (grams/day), protein based on goal & body weight:
- `protein_g` = `protein_factor * weight`, where factor = 2.0 (lose_weight, body_recomp), 1.8 (gain_muscle), 1.6 (maintain)
- `fat_g` = `(target_calories * 0.25) / 9`
- `carbs_g` = `(target_calories - protein_g*4 - fat_g*9) / 4` (clamped ≥ 0)

Calories are rounded to nearest 10 for display friendliness in the JSON (keep raw too).

---

## 2. Project layout

```
healthapp/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── calculator.py      # PURE functions (the math) — fully unit-tested
│   │   ├── database.py        # engine, SessionLocal, Base, init_db()
│   │   ├── models.py          # SQLAlchemy ORM: UserProfile, CalcResult
│   │   ├── schemas.py         # Pydantic: ProfileIn, ResultOut
│   │   ├── crud.py            # create_profile(), get_profile()
│   │   └── main.py            # FastAPI app + CORS + POST /calculate
│   ├── tests/
│   │   ├── test_calculator.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api.js
│       ├── styles.css
│       └── components/
│           ├── ProgressBar.jsx
│           ├── StepName.jsx
│           ├── StepGender.jsx
│           ├── StepAge.jsx
│           ├── StepHeight.jsx
│           ├── StepWeight.jsx
│           ├── StepGoal.jsx
│           ├── StepLoading.jsx
│           └── StepResult.jsx
└── README.md
```

---

## 3. Tasks

> Run every command from the repo root `C:\Users\narci\desktop\healthapp`. Use `bash`/git-bash syntax. Create a Python venv in `backend/venv`.

### Task 1: Scaffold backend directory & venv

**Objective:** Create the backend folder structure and an isolated Python environment.

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`

**Step 1: Write `backend/requirements.txt`**
```
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
pydantic==2.9.2
pytest==8.3.2
httpx==0.27.0
```

**Step 2: Create venv and install**
```bash
cd backend
python -m venv venv
source venv/Scripts/activate    # git-bash on Windows
pip install -r requirements.txt
```
Expected: packages install with no errors.

**Step 3: Commit**
```bash
git add backend/requirements.txt backend/app/__init__.py
git commit -m "chore: scaffold backend venv and deps"
```

---

### Task 2: Write `calculator.py` pure functions

**Objective:** Implement the calorie + macro math as pure, testable functions.

**Files:**
- Create: `backend/app/calculator.py`

**Step 1: Write the module**
```python
# backend/app/calculator.py
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class MacroResult:
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float


def calc_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender.lower() == "male" else base - 161


def goal_multiplier(goal: str) -> float:
    return {
        "lose_weight": 0.80,
        "gain_muscle": 1.15,
        "body_recomp": 1.00,
        "maintain": 1.00,
    }[goal]


def protein_factor(goal: str) -> float:
    return {
        "lose_weight": 2.0,
        "gain_muscle": 1.8,
        "body_recomp": 2.0,
        "maintain": 1.6,
    }[goal]


def calculate(weight_kg: float, height_cm: float, age: int,
              gender: str, goal: str, activity: float = 1.2) -> MacroResult:
    bmr = calc_bmr(weight_kg, height_cm, age, gender)
    tdee = bmr * activity
    target = tdee * goal_multiplier(goal)
    protein_g = protein_factor(goal) * weight_kg
    fat_g = (target * 0.25) / 9
    carbs_g = max((target - protein_g * 4 - fat_g * 9) / 4, 0)
    return MacroResult(
        bmr=round(bmr, 1),
        tdee=round(tdee, 1),
        target_calories=round(target, 1),
        protein_g=round(protein_g, 1),
        carbs_g=round(carbs_g, 1),
        fat_g=round(fat_g, 1),
    )
```

**Step 2: Commit**
```bash
git add backend/app/calculator.py
git commit -m "feat: implement BMR/TDEE/macro calculator (pure functions)"
```

---

### Task 3: TDD — unit tests for `calculator.py`

**Objective:** Prove the math is correct with known expected values.

**Files:**
- Create: `backend/tests/test_calculator.py`

**Step 1: Write failing-then-passing tests**
```python
# backend/tests/test_calculator.py
import math
from app.calculator import calc_bmr, calculate

# Known reference: male, 30y, 180cm, 80kg
# BMR = 10*80 + 6.25*180 - 5*30 + 5 = 800 + 1125 - 150 + 5 = 1780
def test_calc_bmr_male():
    assert math.isclose(calc_bmr(80, 180, 30, "male"), 1780.0, rel_tol=1e-6)

# Female: 800 + 1125 - 150 - 161 = 1614
def test_calc_bmr_female():
    assert math.isclose(calc_bmr(80, 180, 30, "female"), 1614.0, rel_tol=1e-6)

def test_calculate_lose_weight():
    r = calculate(80, 180, 30, "male", "lose_weight")
    assert math.isclose(r.bmr, 1780.0, rel_tol=1e-6)
    assert math.isclose(r.tdee, 1780 * 1.2, rel_tol=1e-6)
    # 20% deficit
    assert math.isclose(r.target_calories, 1780 * 1.2 * 0.80, rel_tol=1e-6)
    # protein 2.0 g/kg
    assert math.isclose(r.protein_g, 160.0, rel_tol=1e-6)
    # fat 25% of target /9
    assert math.isclose(r.fat_g, (r.target_calories * 0.25) / 9, rel_tol=1e-3)
    assert r.carbs_g >= 0

def test_calculate_gain_muscle_surplus():
    r = calculate(80, 180, 30, "male", "gain_muscle")
    assert math.isclose(r.target_calories, 1780 * 1.2 * 1.15, rel_tol=1e-6)
    assert math.isclose(r.protein_g, 80 * 1.8, rel_tol=1e-6)

def test_calculate_body_recomp_is_maintenance():
    r = calculate(80, 180, 30, "male", "body_recomp")
    assert math.isclose(r.target_calories, 1780 * 1.2, rel_tol=1e-6)
```

**Step 2: Run tests (expect PASS)**
```bash
cd backend && source venv/Scripts/activate
pytest tests/test_calculator.py -v
```
Expected: 5 passed.

**Step 3: Commit**
```bash
git add backend/tests/test_calculator.py
git commit -m "test: unit tests for calculator math"
```

---

### Task 4: Database layer (SQLAlchemy + SQLite)

**Objective:** Define ORM models and a DB session/engine.

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/app/models.py`

**Step 1: `backend/app/database.py`**
```python
# backend/app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./health.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db():
    import app.models  # noqa: F401  (register models)
    Base.metadata.create_all(bind=engine)
```

**Step 2: `backend/app/models.py`**
```python
# backend/app/models.py
from sqlalchemy import Column, Integer, String, Float
from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    gender = Column(String(20), nullable=False)
    age = Column(Integer, nullable=False)
    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    goal = Column(String(20), nullable=False)


class CalcResult(Base):
    __tablename__ = "calc_results"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, nullable=False)
    bmr = Column(Float)
    tdee = Column(Float)
    target_calories = Column(Float)
    protein_g = Column(Float)
    carbs_g = Column(Float)
    fat_g = Column(Float)
```

**Step 3: Smoke-test DB creation**
```bash
cd backend && source venv/Scripts/activate
python -c "from app.database import init_db; init_db(); print('ok')"
```
Expected: prints `ok` and creates `backend/health.db`.

**Step 4: Commit**
```bash
git add backend/app/database.py backend/app/models.py
git commit -m "feat: SQLAlchemy models and sqlite engine"
```

---

### Task 5: Pydantic schemas + CRUD

**Objective:** Define request/response contracts and persistence helpers.

**Files:**
- Create: `backend/app/schemas.py`
- Create: `backend/app/crud.py`

**Step 1: `backend/app/schemas.py`**
```python
# backend/app/schemas.py
from pydantic import BaseModel, Field

class ProfileIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    gender: str  # "male" | "female"
    age: int = Field(..., ge=10, le=120)
    height_cm: float = Field(..., gt=50, le=250)
    weight_kg: float = Field(..., gt=20, le=400)
    goal: str  # lose_weight|gain_muscle|body_recomp|maintain

class ResultOut(BaseModel):
    id: int
    name: str
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
```

**Step 2: `backend/app/crud.py`**
```python
# backend/app/crud.py
from sqlalchemy.orm import Session
from app import models
from app.calculator import calculate


def create_profile(db: Session, data) -> models.UserProfile:
    profile = models.UserProfile(
        name=data.name, gender=data.gender, age=data.age,
        height_cm=data.height_cm, weight_kg=data.weight_kg, goal=data.goal,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    r = calculate(data.weight_kg, data.height_cm, data.age, data.gender, data.goal)
    result = models.CalcResult(
        profile_id=profile.id, bmr=r.bmr, tdee=r.tdee,
        target_calories=r.target_calories, protein_g=r.protein_g,
        carbs_g=r.carbs_g, fat_g=r.fat_g,
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return profile
```

**Step 3: Commit**
```bash
git add backend/app/schemas.py backend/app/crud.py
git commit -m "feat: pydantic schemas and CRUD persistence"
```

---

### Task 6: FastAPI app + `/calculate` endpoint (TDD API test)

**Objective:** Expose the calculation over HTTP with CORS for the React app.

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/tests/test_api.py`

**Step 1: Write the API test first (`backend/tests/test_api.py`)**
```python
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
```

**Step 2: Write `backend/app/main.py`**
```python
# backend/app/main.py
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.database import SessionLocal, init_db
from app.schemas import ProfileIn, ResultOut
from app.crud import create_profile

init_db()
app = FastAPI(title="Fitness Calorie API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/calculate", response_model=ResultOut)
def calculate_endpoint(data: ProfileIn, db: Session = Depends(get_db)):
    profile = create_profile(db, data)
    # reload latest result
    from app import models
    result = db.query(models.CalcResult).filter(
        models.CalcResult.profile_id == profile.id
    ).first()
    return ResultOut(
        id=profile.id, name=profile.name, bmr=result.bmr, tdee=result.tdee,
        target_calories=result.target_calories, protein_g=result.protein_g,
        carbs_g=result.carbs_g, fat_g=result.fat_g,
    )

@app.get("/health")
def health():
    return {"status": "ok"}
```

**Step 3: Run API tests (expect PASS)**
```bash
cd backend && source venv/Scripts/activate
pytest tests/ -v
```
Expected: all tests pass (calculator + api).

**Step 4: Commit**
```bash
git add backend/app/main.py backend/tests/test_api.py
git commit -m "feat: FastAPI /calculate endpoint with CORS + API tests"
```

---

### Task 7: Run backend server (verification)

**Objective:** Confirm the API serves real requests.

**Step 1: Start server in background**
```bash
cd backend && source venv/Scripts/activate
uvicorn app.main:app --reload --port 8000
```

**Step 2: Curl it (separate terminal)**
```bash
curl -s -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"name":"Alex","gender":"male","age":30,"height_cm":180,"weight_kg":80,"goal":"gain_muscle"}'
```
Expected: JSON with `target_calories` ~ 2458 (1780*1.2*1.15) and macro grams.

> Leave server running for frontend dev, or restart as needed.

---

### Task 8: Scaffold React + Vite frontend

**Objective:** Create the SPA project.

**Step 1: Scaffold with Vite**
```bash
cd C:\Users\narci\desktop\healthapp
npm create vite@latest frontend -- --template react
cd frontend
npm install
```

**Step 2: Install nothing extra (plain CSS). Verify dev server boots**
```bash
npm run dev
```
Expected: Vite serves on http://localhost:5173.

**Step 3: Commit**
```bash
cd .. && git add frontend && git commit -m "chore: scaffold React+Vite frontend"
```

---

### Task 9: Design system CSS (Duolingo/Liftoff look)

**Objective:** A playful, rounded, high-contrast theme.

**Files:**
- Modify: `frontend/src/index.css` → replace with design system
- Create: `frontend/src/styles.css` (or keep in index.css)

**Step 1: Write `frontend/src/index.css`**
```css
:root {
  --green: #58cc02;
  --green-dark: #46a302;
  --purple: #6c5ce7;
  --blue: #1cb0f6;
  --ink: #3c3c3c;
  --muted: #afafaf;
  --bg: #f7f9fb;
  --card: #ffffff;
  --radius: 16px;
  --shadow: 0 4px 0 rgba(0,0,0,0.08);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: "Nunito", "Baloo 2", system-ui, -apple-system, sans-serif;
  background: var(--bg);
  color: var(--ink);
}
.app {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}
.card {
  background: var(--card);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  width: 100%;
  max-width: 460px;
  padding: 28px;
  text-align: center;
}
h1 { font-size: 28px; margin: 0 0 8px; }
.sub { color: var(--muted); margin: 0 0 24px; }
.btn {
  display: block;
  width: 100%;
  border: none;
  border-radius: 12px;
  padding: 16px;
  font-size: 17px;
  font-weight: 800;
  color: #fff;
  background: var(--green);
  box-shadow: 0 4px 0 var(--green-dark);
  cursor: pointer;
  margin-top: 12px;
  transition: transform .05s ease;
}
.btn:active { transform: translateY(2px); box-shadow: 0 2px 0 var(--green-dark); }
.btn.purple { background: var(--purple); box-shadow: 0 4px 0 #5649c4; }
.btn.blue { background: var(--blue); box-shadow: 0 4px 0 #1492cf; }
.btn.ghost { background: #e5e5e5; color: var(--ink); box-shadow: 0 4px 0 #c9c9c9; }
.input {
  width: 100%;
  border: 2px solid #e5e5e5;
  border-radius: 12px;
  padding: 14px;
  font-size: 18px;
  margin-top: 8px;
  outline: none;
}
.input:focus { border-color: var(--blue); }
.choice-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.choice {
  border: 2px solid #e5e5e5;
  border-radius: 14px;
  padding: 18px 10px;
  font-weight: 800;
  cursor: pointer;
  background: #fff;
}
.choice.selected { border-color: var(--green); background: #f0ffe6; }
.progress {
  height: 12px;
  background: #e5e5e5;
  border-radius: 999px;
  overflow: hidden;
  margin-bottom: 24px;
}
.progress > div {
  height: 100%;
  background: var(--green);
  transition: width .3s ease;
}
.calorie-hero {
  font-size: 56px;
  font-weight: 900;
  color: var(--green);
  margin: 12px 0;
}
.macro {
  text-align: left;
  margin: 14px 0;
}
.macro .label { display: flex; justify-content: space-between; font-weight: 700; margin-bottom: 6px; }
.bar { height: 14px; border-radius: 999px; background: #eef; overflow: hidden; }
.bar > div { height: 100%; }
.bar.protein > div { background: var(--green); }
.bar.carbs   > div { background: var(--blue); }
.bar.fat     > div { background: var(--purple); }
```

**Step 2: Commit**
```bash
git add frontend/src/index.css
git commit -m "style: Duolingo-style design system"
```

---

### Task 10: API client + App state machine

**Objective:** Wire a small fetch wrapper and the wizard state in `App.jsx`.

**Files:**
- Create: `frontend/src/api.js`
- Modify: `frontend/src/App.jsx` (full rewrite)
- Modify: `frontend/src/main.jsx` (ensure imports index.css)

**Step 1: `frontend/src/api.js`**
```js
const BASE = "http://localhost:8000";
export async function calculateProfile(payload) {
  const res = await fetch(`${BASE}/calculate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Calculation failed");
  return res.json();
}
```

**Step 2: `frontend/src/App.jsx`** (state-machine wizard)
```jsx
import { useState } from "react";
import ProgressBar from "./components/ProgressBar";
import StepName from "./components/StepName";
import StepGender from "./components/StepGender";
import StepAge from "./components/StepAge";
import StepHeight from "./components/StepHeight";
import StepWeight from "./components/StepWeight";
import StepGoal from "./components/StepGoal";
import StepLoading from "./components/StepLoading";
import StepResult from "./components/StepResult";
import { calculateProfile } from "./api";

const TOTAL = 7;

export default function App() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ name: "", gender: "", age: "", height_cm: "", weight_kg: "", goal: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const update = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const next = () => setStep((s) => s + 1);
  const back = () => setStep((s) => Math.max(0, s - 1));

  const submit = async () => {
    setStep(7); // loading
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        height_cm: Number(form.height_cm),
        weight_kg: Number(form.weight_kg),
      };
      const res = await calculateProfile(payload);
      setResult(res);
      setStep(8);
    } catch (e) {
      setError(e.message);
      setStep(6);
    }
  };

  const restart = () => {
    setForm({ name: "", gender: "", age: "", height_cm: "", weight_kg: "", goal: "" });
    setResult(null); setStep(0);
  };

  return (
    <div className="app">
      <div className="card">
        {step < 7 && <ProgressBar current={step} total={TOTAL} />}
        {step === 0 && <StepName value={form.name} onChange={(v) => update("name", v)} onNext={next} />}
        {step === 1 && <StepGender value={form.gender} onChange={(v) => update("gender", v)} onNext={next} onBack={back} />}
        {step === 2 && <StepAge value={form.age} onChange={(v) => update("age", v)} onNext={next} onBack={back} />}
        {step === 3 && <StepHeight value={form.height_cm} onChange={(v) => update("height_cm", v)} onNext={next} onBack={back} />}
        {step === 4 && <StepWeight value={form.weight_kg} onChange={(v) => update("weight_kg", v)} onNext={next} onBack={back} />}
        {step === 5 && <StepGoal value={form.goal} onChange={(v) => update("goal", v)} onNext={next} onBack={back} />}
        {step === 6 && (
          <StepLoading form={form} onSubmit={submit} onBack={back} error={error} />
        )}
        {step === 7 && <div className="sub">Crunching your numbers…</div>}
        {step === 8 && result && <StepResult result={result} onRestart={restart} />}
      </div>
    </div>
  );
}
```

**Step 3: `frontend/src/main.jsx`** ensure:
```jsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode><App /></React.StrictMode>
);
```

**Step 4: Commit**
```bash
git add frontend/src/App.jsx frontend/src/api.js frontend/src/main.jsx
git commit -m "feat: wizard state machine and API client"
```

---

### Task 11: Step components

**Objective:** Build each onboarding screen. All live in `frontend/src/components/`.

**Step 1: `ProgressBar.jsx`**
```jsx
export default function ProgressBar({ current, total }) {
  const pct = Math.round((current / total) * 100);
  return (
    <div className="progress"><div style={{ width: `${pct}%` }} /></div>
  );
}
```

**Step 2: `StepName.jsx`**
```jsx
export default function StepName({ value, onChange, onNext }) {
  return (
    <>
      <h1>Hey, what's your name?</h1>
      <p className="sub">We'll personalize your plan.</p>
      <input className="input" placeholder="Your name" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value.trim()} onClick={onNext}>Continue</button>
    </>
  );
}
```

**Step 3: `StepGender.jsx`**
```jsx
export default function StepGender({ value, onChange, onNext, onBack }) {
  const opts = [["male", "Male"], ["female", "Female"]];
  return (
    <>
      <h1>Choose your gender</h1>
      <p className="sub">Used for the calorie formula.</p>
      <div className="choice-grid">
        {opts.map(([v, label]) => (
          <div key={v} className={`choice ${value === v ? "selected" : ""}`}
            onClick={() => onChange(v)}>{label}</div>
        ))}
      </div>
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 4: `StepAge.jsx`**
```jsx
export default function StepAge({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>How old are you?</h1>
      <p className="sub">In years.</p>
      <input className="input" type="number" placeholder="30" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 5: `StepHeight.jsx`**
```jsx
export default function StepHeight({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>Your height?</h1>
      <p className="sub">In centimeters (cm).</p>
      <input className="input" type="number" placeholder="180" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 6: `StepWeight.jsx`**
```jsx
export default function StepWeight({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>Your weight?</h1>
      <p className="sub">In kilograms (kg).</p>
      <input className="input" type="number" placeholder="80" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 7: `StepGoal.jsx`**
```jsx
const GOALS = [
  ["lose_weight", "Lose weight", "blue"],
  ["gain_muscle", "Build muscle", "purple"],
  ["body_recomp", "Body recomp", "green"],
  ["maintain", "Maintain", "ghost"],
];
export default function StepGoal({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>What's your goal?</h1>
      <p className="sub">We'll tune calories & macros.</p>
      <div className="choice-grid">
        {GOALS.map(([v, label, color]) => (
          <div key={v} className={`choice ${value === v ? "selected" : ""}`}
            onClick={() => onChange(v)}>{label}</div>
        ))}
      </div>
      <button className={`btn ${GOALS.find(g => g[0] === value)?.[2] || ""}`}
        disabled={!value} onClick={onNext}>See my plan</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 8: `StepLoading.jsx`** (review + submit)
```jsx
const GOAL_LABEL = {
  lose_weight: "Lose weight", gain_muscle: "Build muscle",
  body_recomp: "Body recomp", maintain: "Maintain",
};
export default function StepLoading({ form, onSubmit, onBack, error }) {
  return (
    <>
      <h1>Ready?</h1>
      <p className="sub">
        {form.name}, {form.gender}, {form.age}y · {form.height_cm}cm · {form.weight_kg}kg
        <br />Goal: {GOAL_LABEL[form.goal]}
      </p>
      {error && <p style={{ color: "red" }}>{error}</p>}
      <button className="btn" onClick={onSubmit}>Calculate my plan</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
```

**Step 9: `StepResult.jsx`**
```jsx
export default function StepResult({ result, onRestart }) {
  const total = result.protein_g * 4 + result.carbs_g * 4 + result.fat_g * 9;
  const pPct = Math.round((result.protein_g * 4 / total) * 100);
  const cPct = Math.round((result.carbs_g * 4 / total) * 100);
  const fPct = Math.round((result.fat_g * 9 / total) * 100);
  return (
    <>
      <h1>Your daily plan, {result.name}!</h1>
      <div className="calorie-hero">{Math.round(result.target_calories)}</div>
      <p className="sub">calories per day</p>

      <div className="macro">
        <div className="label"><span>🥩 Protein</span><span>{Math.round(result.protein_g)} g · {pPct}%</span></div>
        <div className="bar protein"><div style={{ width: `${pPct}%` }} /></div>
      </div>
      <div className="macro">
        <div className="label"><span>🍚 Carbs</span><span>{Math.round(result.carbs_g)} g · {cPct}%</span></div>
        <div className="bar carbs"><div style={{ width: `${cPct}%` }} /></div>
      </div>
      <div className="macro">
        <div className="label"><span>🥑 Fat</span><span>{Math.round(result.fat_g)} g · {fPct}%</span></div>
        <div className="bar fat"><div style={{ width: `${fPct}%` }} /></div>
      </div>

      <p className="sub" style={{ marginTop: 16 }}>
        BMR {Math.round(result.bmr)} · TDEE {Math.round(result.tdee)}
      </p>
      <button className="btn ghost" onClick={onRestart}>Start over</button>
    </>
  );
}
```

**Step 10: Commit**
```bash
git add frontend/src/components
git commit -m "feat: onboarding step components + results screen"
```

---

### Task 12: Optional — load web fonts for the playful look

**Objective:** Use a rounded font (Nunito / Baloo 2) to match Duolingo/Liftoff.

**Files:**
- Modify: `frontend/index.html` — add `<link>` to Google Fonts in `<head>`:
```html
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&display=swap" rel="stylesheet" />
```

**Step 1: Commit**
```bash
git add frontend/index.html
git commit -m "style: add rounded web font"
```

---

### Task 13: End-to-end manual verification

**Objective:** Prove the full stack works together.

**Step 1: Start backend** (Terminal A)
```bash
cd backend && source venv/Scripts/activate
uvicorn app.main:app --port 8000
```

**Step 2: Start frontend** (Terminal B)
```bash
cd frontend && npm run dev
```

**Step 3: Open http://localhost:5173, walk the wizard:**
- Enter name → gender → age 30 → height 180 → weight 80 → goal "Build muscle"
- Click "Calculate my plan"
- Expect: big number ~2458 kcal, protein ~144g, carbs/fat bars, BMR 1780 / TDEE 2136.

**Step 4: Verify DB persisted**
```bash
cd backend && source venv/Scripts/activate
python -c "from app.database import SessionLocal; from app import models; \
db=SessionLocal(); print(db.query(models.UserProfile).count(), 'profiles'); print(db.query(models.CalcResult).first().target_calories)"
```

---

### Task 14: README + final commit

**Objective:** Document how to run.

**Files:**
- Create: `README.md`

**Step 1: Write `README.md`**
```markdown
# Fitness Calorie & Macro Calculator

A sleek, Duolingo/Liftoff-style web app that computes your daily calorie needs
and macro split from your name, gender, age, height, weight, and fitness goal.

## Stack
- Frontend: React + Vite (plain CSS design system)
- Backend: FastAPI + SQLAlchemy + SQLite
- Math: Mifflin-St Jeor BMR, sedentary TDEE, goal-based adjustment

## Run

### Backend
cd backend
python -m venv venv && source venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000

### Frontend
cd frontend
npm install
npm run dev
# open http://localhost:5173

## Tests
cd backend && source venv/Scripts/activate && pytest -v
```

**Step 2: Final commit**
```bash
git add README.md
git commit -m "docs: README with run instructions"
```

---

## 4. Tests / validation summary

| Layer | Command | Expect |
|-------|---------|--------|
| Calculator unit | `pytest backend/tests/test_calculator.py -v` | 5 passed |
| API + calc | `pytest backend/tests/ -v` | all passed |
| Backend live | `curl -X POST /calculate` | JSON calories > 0 |
| Frontend E2E | browser walkthrough | results screen renders |

## 5. Risks / tradeoffs / open questions

- **Activity level not in spec** → defaulted to sedentary (1.2). If the user later wants an activity question, add a `StepActivity` between weight and goal and pass `activity` into `calculate()`.
- **Gender is binary** in the BMR formula (Mifflin-St Jeor). "Other" would need a documented assumption; kept Male/Female per the standard equation.
- **CORS** is hardcoded to `localhost:5173`. Change `allow_origins` in `main.py` if frontend runs elsewhere.
- **SQLite file** `backend/health.db` is created at runtime; add to `.gitignore`.
- **No auth / multi-user** — every submission is a new profile row (YAGNI for a personal tool). Name is just for the greeting.
- **Units** are metric only (cm/kg). Imperial would need a unit toggle — out of scope.
