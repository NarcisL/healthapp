# backend/app/models.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Table, JSON
from sqlalchemy.orm import relationship
from app.database import Base

user_allergens = Table(
    "user_allergens", Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("allergen_id", ForeignKey("allergens.id"), primary_key=True),
)
recipe_allergens = Table(
    "recipe_allergens", Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("allergen_id", ForeignKey("allergens.id"), primary_key=True),
)
recipe_tags = Table(
    "recipe_tags", Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    allergies = Column(JSON, default=list)  # list[str] e.g. ["nuts","dairy"]


class Allergen(Base):
    __tablename__ = "allergens"
    id = Column(Integer, primary_key=True)
    name = Column(String(40), unique=True, nullable=False)


class UserProfile(Base):
    __tablename__ = "user_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    gender = Column(String(20), nullable=False)
    age = Column(Integer, nullable=False)
    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    goal = Column(String(20), nullable=False)
    activity = Column(String(20), nullable=False, default="sedentary")
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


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


class Tag(Base):
    __tablename__ = "tags"
    id = Column(Integer, primary_key=True)
    category = Column(String(20), nullable=False)  # "goal" | "diet"
    name = Column(String(40), nullable=False, unique=True)


class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    description = Column(String(600), default="")
    base_portions = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    tags = relationship("Tag", secondary=recipe_tags)
    allergens = relationship("Allergen", secondary=recipe_allergens)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    id = Column(Integer, primary_key=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=False)
    name = Column(String(120), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="g")


class Rating(Base):
    __tablename__ = "ratings"
    id = Column(Integer, primary_key=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    stars = Column(Integer, nullable=False)  # 1..5
