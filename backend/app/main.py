# backend/app/main.py
from datetime import date
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.database import SessionLocal, init_db
from app import models
from app.auth import create_token, get_current_user, get_admin_user
from app.schemas import (ProfileIn, ResultOut, SnapshotIn, SnapshotOut,
                         RegisterIn, LoginIn, TokenOut, MeOut, AllergiesIn,
                         ConditionsIn,
                         RecipeCreate, RecipeOut, RateIn,
                         WorkoutSessionIn, WorkoutSessionOut, WorkoutExerciseOut, WorkoutSetOut, WorkoutRenameIn, UnitIn, CalorieIn, CalorieOut)
from app.crud import (create_profile, get_latest, add_snapshot, list_snapshots,
                      create_user, authenticate_user, update_allergies,
                      update_conditions,
                      create_recipe, list_recipes, get_recipe_out, rate_recipe,
                      update_recipe, delete_recipe,
                      create_condition, create_workout_session, list_workout_sessions,
                      rename_workout_session, latest_target_macros, set_unit_pref,
                      upsert_calorie, list_calories, latest_target_calories)
from app.calculator import rolling_target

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

# ---------- auth ----------
@app.post("/auth/register", response_model=TokenOut)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    user = create_user(db, data.username, data.password)
    if user is None:
        raise HTTPException(status_code=409, detail="Username taken")
    return TokenOut(access_token=create_token(user.id), user_id=user.id)

@app.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = authenticate_user(db, data.username, data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Bad username or password")
    return TokenOut(access_token=create_token(user.id), user_id=user.id)

@app.get("/users/me", response_model=MeOut)
def me(user: models.User = Depends(get_current_user)):
    return MeOut(id=user.id, username=user.username, is_admin=user.is_admin,
                 allergies=user.allergies or [], conditions=user.conditions or [],
                 unit_pref=user.unit_pref or "kg")

@app.patch("/users/me/allergies", response_model=MeOut)
def patch_allergies(data: AllergiesIn,
                    user: models.User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    u = update_allergies(db, user.id, data.allergies)
    return MeOut(id=u.id, username=u.username, is_admin=u.is_admin,
                 allergies=u.allergies or [], conditions=u.conditions or [],
                 unit_pref=u.unit_pref or "kg")

@app.patch("/users/me/conditions", response_model=MeOut)
def patch_conditions(data: ConditionsIn,
                     user: models.User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    u = update_conditions(db, user.id, data.conditions)
    return MeOut(id=u.id, username=u.username, is_admin=u.is_admin,
                 allergies=u.allergies or [], conditions=u.conditions or [],
                 unit_pref=u.unit_pref or "kg")

@app.patch("/users/me/unit", response_model=MeOut)
def patch_unit(data: UnitIn,
               user: models.User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    u = set_unit_pref(db, user.id, data.unit_pref)
    return MeOut(id=u.id, username=u.username, is_admin=u.is_admin,
                 allergies=u.allergies or [], conditions=u.conditions or [],
                 unit_pref=u.unit_pref or "kg")

# ---------- profile (auth + user-scoped) ----------
@app.post("/calculate", response_model=ResultOut)
def calculate_endpoint(data: ProfileIn,
                       user: models.User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    profile = create_profile(db, user.id, data)
    from app import models as m
    result = db.query(m.CalcResult).filter(
        m.CalcResult.profile_id == profile.id
    ).first()
    return ResultOut(
        id=profile.id, name=profile.name, bmr=result.bmr, tdee=result.tdee,
        target_calories=result.target_calories, protein_g=result.protein_g,
        carbs_g=result.carbs_g, fat_g=result.fat_g,
        created_at=str(profile.created_at), allergies=user.allergies or [],
    )

@app.get("/profile/latest", response_model=ResultOut)
def profile_latest(user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    from app import models as m
    p = get_latest(db, user.id)
    if p is None:
        return JSONResponse(status_code=404, content={"detail": "no profile"})
    r = db.query(m.CalcResult).filter(
        m.CalcResult.profile_id == p.id
    ).first()
    return ResultOut(
        id=p.id, name=p.name, bmr=r.bmr, tdee=r.tdee,
        target_calories=r.target_calories, protein_g=r.protein_g,
        carbs_g=r.carbs_g, fat_g=r.fat_g, created_at=str(p.created_at),
        allergies=user.allergies or [],
    )

@app.post("/profile/snapshot", response_model=ResultOut)
def profile_snapshot(data: SnapshotIn,
                      user: models.User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    try:
        profile, result = add_snapshot(db, user.id, data.height_cm, data.weight_kg)
    except ValueError:
        return JSONResponse(status_code=404, content={"detail": "no profile"})
    return ResultOut(
        id=profile.id, name=profile.name, bmr=result.bmr, tdee=result.tdee,
        target_calories=result.target_calories, protein_g=result.protein_g,
        carbs_g=result.carbs_g, fat_g=result.fat_g,
        created_at=str(profile.created_at), allergies=user.allergies or [],
    )

@app.get("/profile/history", response_model=list[SnapshotOut])
def profile_history(user: models.User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    return list_snapshots(db, user.id)

# ---------- recipes ----------
@app.get("/recipes", response_model=list[RecipeOut])
def recipes_get(goal: str | None = None, diet: str | None = None,
                exclude: str | None = None, q: str | None = None,
                exclude_conditions: str | None = None,
                user: models.User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    # Auto-exclude the user's own allergens by default, merged with any explicit param.
    exclude_list = []
    if user.allergies:
        exclude_list.extend(user.allergies)
    if exclude:
        exclude_list.extend([a.strip() for a in exclude.split(",") if a.strip()])
    final_exclude = exclude_list or None
    return list_recipes(db, goal=goal, diet=diet,
                         exclude_allergens=final_exclude, q=q,
                         user_id=user.id, exclude_conditions=exclude_conditions)

@app.get("/recipes/{recipe_id}", response_model=RecipeOut)
def recipe_detail(recipe_id: int,
                  user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    out = get_recipe_out(db, recipe_id, user.id)
    if out is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return out

@app.post("/recipes", response_model=RecipeOut)
def recipes_post(data: RecipeCreate,
                 user: models.User = Depends(get_admin_user),
                 db: Session = Depends(get_db)):
    r = create_recipe(db, data)
    return get_recipe_out(db, r.id, None)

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

@app.post("/recipes/{recipe_id}/rate", response_model=RecipeOut)
def recipes_rate(recipe_id: int, data: RateIn,
                  user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    rate_recipe(db, recipe_id, user.id, data.stars)
    out = get_recipe_out(db, recipe_id, user.id)
    if out is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return out

@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- workout log ----------
@app.post("/workouts", response_model=WorkoutSessionOut)
def create_workout_entry(data: WorkoutSessionIn,
                         user: models.User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    s = create_workout_session(db, user.id, data)
    return WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date, name=s.name or "",
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises])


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
def rename_workout(session_id: int, data: WorkoutRenameIn,
                   user: models.User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    s = rename_workout_session(db, session_id, user.id, data.name or "")
    if s is None:
        raise HTTPException(status_code=404, detail="session not found")
    return WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date, name=s.name or "",
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises])


@app.get("/workouts", response_model=list[WorkoutSessionOut])
def get_workouts(date: str | None = None,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    rows = list_workout_sessions(db, user.id, date=date)
    return [WorkoutSessionOut(id=s.id, user_id=s.user_id, date=s.date, name=s.name or "",
        exercises=[WorkoutExerciseOut(id=e.id, name=e.name,
            sets=[WorkoutSetOut(id=st.id, reps=st.reps, weight_kg=st.weight_kg) for st in e.sets])
            for e in s.exercises]) for s in rows]


# ---------- calorie log ----------
@app.post("/calories", response_model=CalorieOut)
def log_calories(data: CalorieIn,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    c = upsert_calorie(db, user.id, data)
    return CalorieOut(id=c.id, user_id=c.user_id, date=c.date, kcal=c.kcal,
                      protein_g=c.protein_g, carbs_g=c.carbs_g, fat_g=c.fat_g, note=c.note)


@app.get("/calories", response_model=list[CalorieOut])
def get_calories(days: int = 7,
                 user: models.User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    rows = list_calories(db, user.id, days=days)
    return [CalorieOut(id=c.id, user_id=c.user_id, date=c.date, kcal=c.kcal,
                       protein_g=c.protein_g, carbs_g=c.carbs_g, fat_g=c.fat_g, note=c.note) for c in rows]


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
        "unit_pref": user.unit_pref or "kg",
    }
