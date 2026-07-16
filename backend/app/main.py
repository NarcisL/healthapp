# backend/app/main.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.database import SessionLocal, init_db
from app import models
from app.auth import create_token, get_current_user
from app.schemas import (ProfileIn, ResultOut, SnapshotIn, SnapshotOut,
                         RegisterIn, LoginIn, TokenOut, MeOut, AllergiesIn,
                         RecipeCreate, RecipeOut, RateIn)
from app.crud import (create_profile, get_latest, add_snapshot, list_snapshots,
                      create_user, authenticate_user, update_allergies,
                      create_recipe, list_recipes, get_recipe_out, rate_recipe)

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
    return MeOut(id=user.id, username=user.username, allergies=user.allergies or [])

@app.patch("/users/me/allergies", response_model=MeOut)
def patch_allergies(data: AllergiesIn,
                    user: models.User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    u = update_allergies(db, user.id, data.allergies)
    return MeOut(id=u.id, username=u.username, allergies=u.allergies or [])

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
                         exclude_allergens=final_exclude, q=q, user_id=user.id)

@app.post("/recipes", response_model=RecipeOut)
def recipes_post(data: RecipeCreate,
                  user: models.User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    r = create_recipe(db, data)
    return get_recipe_out(db, r.id, user.id)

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
