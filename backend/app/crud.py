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
