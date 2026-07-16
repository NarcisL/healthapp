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
