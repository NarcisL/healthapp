# Fitness Calorie & Macro Calculator

A sleek, Duolingo/Liftoff-style web app that computes your daily calorie needs
and macro split from your name, gender, age, height, weight, and fitness goal.

## Stack
- Frontend: React + Vite (plain CSS design system)
- Backend: FastAPI + SQLAlchemy + SQLite
- Math: Mifflin-St Jeor BMR, sedentary TDEE, goal-based adjustment

## Run

### Backend
```bash
cd backend
python -m venv venv
source venv/Scripts/activate        # git-bash on Windows
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# open http://localhost:5173
```

## Tests
```bash
cd backend && source venv/Scripts/activate && pytest -v
```

## How it works
- BMR via Mifflin-St Jeor (male/female)
- TDEE = BMR × 1.2 (sedentary default)
- Goal adjustment: lose weight −20%, gain muscle +15%, recomp/maintain at maintenance
- Macros: protein 1.6–2.0 g/kg by goal, fat 25% of calories, remainder carbs
- Each submission is persisted to `health.db` (SQLite)
