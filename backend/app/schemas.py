# backend/app/schemas.py
from typing import Literal, Optional
from pydantic import BaseModel, Field

GoalType = Literal["lose_weight", "gain_muscle", "body_recomp", "maintain"]
GenderType = Literal["male", "female"]
ActivityType = Literal["sedentary", "light", "moderate", "active", "very_active"]

class ProfileIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    gender: GenderType
    age: int = Field(..., ge=10, le=120)
    height_cm: float = Field(..., gt=50, le=250)
    weight_kg: float = Field(..., gt=20, le=400)
    goal: GoalType
    activity: ActivityType = "sedentary"

class SnapshotIn(BaseModel):
    height_cm: float = Field(..., gt=50, le=250)
    weight_kg: float = Field(..., gt=20, le=400)

class ResultOut(BaseModel):
    id: int
    name: str
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    created_at: Optional[str] = None
    allergies: list[str] = []

class SnapshotOut(BaseModel):
    id: int
    created_at: str
    height_cm: float
    weight_kg: float
    target_calories: float
    bmr: float
    tdee: float

class RegisterIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=6, max_length=128)

class LoginIn(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int

class MeOut(BaseModel):
    id: int
    username: str
    allergies: list[str] = []

class AllergiesIn(BaseModel):
    allergies: list[str] = []

class IngredientIn(BaseModel):
    name: str
    quantity: float
    unit: str = "g"

class RecipeCreate(BaseModel):
    title: str
    description: str = ""
    base_portions: int = 1
    ingredients: list[IngredientIn] = []
    tags: list[str] = []
    allergens: list[str] = []

class RecipeOut(BaseModel):
    id: int
    title: str
    description: str
    base_portions: int
    tags: list[str]
    allergens: list[str]
    avg_rating: Optional[float] = None
    rating_count: int = 0
    my_rating: Optional[int] = None

class RateIn(BaseModel):
    stars: int = Field(..., ge=1, le=5)
