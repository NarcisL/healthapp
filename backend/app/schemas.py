# backend/app/schemas.py
from typing import Literal
from pydantic import BaseModel, Field

GoalType = Literal["lose_weight", "gain_muscle", "body_recomp", "maintain"]
GenderType = Literal["male", "female"]

class ProfileIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    gender: GenderType
    age: int = Field(..., ge=10, le=120)
    height_cm: float = Field(..., gt=50, le=250)
    weight_kg: float = Field(..., gt=20, le=400)
    goal: GoalType

class ResultOut(BaseModel):
    id: int
    name: str
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
