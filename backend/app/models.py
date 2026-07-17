# backend/app/models.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Table, JSON, Boolean, Text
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

condition_tags = Table(
    "condition_tags", Base.metadata,
    Column("condition_id", ForeignKey("conditions.id"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id"), primary_key=True),
)
recipe_conditions = Table(
    "recipe_conditions", Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("condition_id", ForeignKey("conditions.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    allergies = Column(JSON, default=list)  # list[str] e.g. ["nuts","dairy"]
    conditions = Column(JSON, default=list)  # list[str] e.g. ["diabetes"]
    is_admin = Column(Boolean, default=False, nullable=False)
    unit_pref = Column(String(4), default="kg", nullable=False)  # "kg" | "lbs"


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


class Condition(Base):
    __tablename__ = "conditions"
    id = Column(Integer, primary_key=True)
    name = Column(String(40), unique=True, nullable=False)  # e.g. "diabetes"
    # diet tags this condition must avoid, e.g. ["sugary"]
    excluded_tags = relationship("Tag", secondary=condition_tags)


class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    description = Column(String(600), default="")
    image_url = Column(String(500), default="")        # title image
    instructions = Column(Text, default="")            # how to cook it
    base_portions = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    tags = relationship("Tag", secondary=recipe_tags)
    allergens = relationship("Allergen", secondary=recipe_allergens)
    conditions = relationship("Condition", secondary=recipe_conditions)
    ingredients = relationship("RecipeIngredient", cascade="all, delete-orphan")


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


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    name = Column(String(120), default="")     # renameable label
    exercises = relationship("WorkoutExercise", cascade="all, delete-orphan")


class WorkoutExercise(Base):
    __tablename__ = "workout_exercises"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("workout_sessions.id"), nullable=False)
    name = Column(String(120), nullable=False)
    order_idx = Column(Integer, default=0)
    sets = relationship("WorkoutSet", cascade="all, delete-orphan")


class WorkoutSet(Base):
    __tablename__ = "workout_sets"
    id = Column(Integer, primary_key=True)
    exercise_id = Column(Integer, ForeignKey("workout_exercises.id"), nullable=False)
    reps = Column(Integer, nullable=False, default=1)
    weight_kg = Column(Float, nullable=False, default=0)


class CalorieLog(Base):
    __tablename__ = "calorie_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    kcal = Column(Float, nullable=False, default=0)
    protein_g = Column(Float, nullable=False, default=0)
    carbs_g = Column(Float, nullable=False, default=0)
    fat_g = Column(Float, nullable=False, default=0)
    note = Column(String(300), default="")
