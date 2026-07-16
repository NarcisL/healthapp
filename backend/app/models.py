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
