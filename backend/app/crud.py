# backend/app/crud.py
from sqlalchemy.orm import Session
from app import models
from app.calculator import calculate, activity_multiplier
from app.auth import hash_password, verify_password

# ---------- auth ----------
def create_user(db: Session, username: str, password: str):
    if db.query(models.User).filter(models.User.username == username).first():
        return None
    user = models.User(username=username, password_hash=hash_password(password))
    db.add(user); db.commit(); db.refresh(user)
    return user


def create_admin(db: Session, username: str, password: str) -> models.User | None:
    if db.query(models.User).filter(models.User.username == username).first():
        return None
    user = models.User(
        username=username,
        password_hash=hash_password(password),
        is_admin=True,
    )
    db.add(user); db.commit(); db.refresh(user)
    return user

def authenticate_user(db: Session, username: str, password: str):
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user

def update_allergies(db: Session, user_id: int, allergies: list[str]):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        return None
    user.allergies = allergies
    db.commit(); db.refresh(user)
    return user


# ---------- profile (user-scoped) ----------
def _build_result(db: Session, profile: models.UserProfile) -> models.CalcResult:
    r = calculate(
        profile.weight_kg, profile.height_cm, profile.age,
        profile.gender, profile.goal, activity_multiplier(profile.activity),
    )
    result = models.CalcResult(
        profile_id=profile.id, bmr=r.bmr, tdee=r.tdee,
        target_calories=r.target_calories, protein_g=r.protein_g,
        carbs_g=r.carbs_g, fat_g=r.fat_g,
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def create_profile(db: Session, user_id: int, data) -> models.UserProfile:
    profile = models.UserProfile(
        user_id=user_id, name=data.name, gender=data.gender, age=data.age,
        height_cm=data.height_cm, weight_kg=data.weight_kg,
        goal=data.goal, activity=data.activity,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    _build_result(db, profile)
    return profile


def get_latest(db: Session, user_id: int):
    return db.query(models.UserProfile).filter(
        models.UserProfile.user_id == user_id
    ).order_by(models.UserProfile.id.desc()).first()


def add_snapshot(db: Session, user_id: int, height_cm: float, weight_kg: float):
    latest = get_latest(db, user_id)
    if latest is None:
        raise ValueError("no_profile")
    profile = models.UserProfile(
        user_id=user_id, name=latest.name, gender=latest.gender, age=latest.age,
        height_cm=height_cm, weight_kg=weight_kg,
        goal=latest.goal, activity=latest.activity,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    result = _build_result(db, profile)
    return profile, result


def list_snapshots(db: Session, user_id: int):
    profiles = db.query(models.UserProfile).filter(
        models.UserProfile.user_id == user_id
    ).order_by(models.UserProfile.id.asc()).all()
    out = []
    for p in profiles:
        r = db.query(models.CalcResult).filter(
            models.CalcResult.profile_id == p.id
        ).first()
        out.append({
            "id": p.id,
            "created_at": str(p.created_at),
            "height_cm": p.height_cm,
            "weight_kg": p.weight_kg,
            "target_calories": r.target_calories if r else 0,
            "bmr": r.bmr if r else 0,
            "tdee": r.tdee if r else 0,
        })
    return out


# ---------- recipes ----------
def _classify_tag(name: str) -> str:
    goal_tags = {"lose_weight", "gain_muscle", "body_recomp", "maintain"}
    return "goal" if name in goal_tags else "diet"


def _get_or_create_tag(db: Session, name: str):
    t = db.query(models.Tag).filter(models.Tag.name == name).first()
    if not t:
        t = models.Tag(name=name, category=_classify_tag(name))
        db.add(t)
    return t


def _get_or_create_allergen(db: Session, name: str):
    a = db.query(models.Allergen).filter(models.Allergen.name == name).first()
    if not a:
        a = models.Allergen(name=name)
        db.add(a)
    return a


def create_recipe(db: Session, data) -> models.Recipe:
    r = models.Recipe(title=data.title, description=data.description,
                      image_url=data.image_url, instructions=data.instructions,
                      base_portions=data.base_portions)
    db.add(r)
    db.flush()  # assign r.id before linking children
    for ing in data.ingredients:
        db.add(models.RecipeIngredient(recipe_id=r.id, name=ing.name,
                                      quantity=ing.quantity, unit=ing.unit))
    for tag_name in data.tags:
        r.tags.append(_get_or_create_tag(db, tag_name))
    for a in data.allergens:
        r.allergens.append(_get_or_create_allergen(db, a))
    db.commit()
    db.refresh(r)
    return r


def update_recipe(db: Session, recipe_id: int, data) -> models.Recipe | None:
    r = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if r is None:
        return None
    r.title = data.title
    r.description = data.description
    r.image_url = data.image_url
    r.instructions = data.instructions
    r.base_portions = data.base_portions
    # replace ingredients
    db.query(models.RecipeIngredient).filter(
        models.RecipeIngredient.recipe_id == recipe_id
    ).delete()
    for ing in data.ingredients:
        db.add(models.RecipeIngredient(
            recipe_id=r.id, name=ing.name,
            quantity=ing.quantity, unit=ing.unit,
        ))
    # replace tags + allergens
    r.tags.clear()
    for tag_name in data.tags:
        r.tags.append(_get_or_create_tag(db, tag_name))
    r.allergens.clear()
    for a in data.allergens:
        r.allergens.append(_get_or_create_allergen(db, a))
    db.commit(); db.refresh(r)
    return r


def delete_recipe(db: Session, recipe_id: int) -> bool:
    r = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if r is None:
        return False
    db.delete(r)  # ingredients cascade via relationship cascade="all, delete-orphan"
    db.commit()
    return True


def _recipe_to_out(db: Session, r: models.Recipe, user_id: int | None):
    tag_names = [t.name for t in r.tags]
    allergen_names = [a.name for a in r.allergens]
    ingredients = [
        {"name": i.name, "quantity": i.quantity, "unit": i.unit}
        for i in r.ingredients
    ]
    ratings = db.query(models.Rating).filter(models.Rating.recipe_id == r.id).all()
    avg = round(sum(x.stars for x in ratings) / len(ratings), 1) if ratings else None
    my = next((x.stars for x in ratings if x.user_id == user_id), None)
    return {
        "id": r.id, "title": r.title, "description": r.description,
        "image_url": r.image_url or "", "instructions": r.instructions or "",
        "base_portions": r.base_portions, "ingredients": ingredients,
        "tags": tag_names, "allergens": allergen_names, "avg_rating": avg,
        "rating_count": len(ratings), "my_rating": my,
    }


def list_recipes(db: Session, goal=None, diet=None, exclude_allergens=None,
                 q=None, user_id=None, exclude_conditions=None):
    qry = db.query(models.Recipe)
    if q:
        qry = qry.filter(models.Recipe.title.ilike(f"%{q}%"))
    recipes = qry.all()
    # Build the set of diet tags to exclude from the requested conditions.
    excluded_tag_set = set()
    if exclude_conditions:
        names = [c.strip() for c in exclude_conditions.split(",") if c.strip()]
        conds = db.query(models.Condition).filter(models.Condition.name.in_(names)).all()
        for cond in conds:
            for t in cond.excluded_tags:
                excluded_tag_set.add(t.name)
    out = []
    for r in recipes:
        tag_names = [t.name for t in r.tags]
        allergen_names = [a.name for a in r.allergens]
        if goal and goal not in tag_names:
            continue
        if diet and diet not in tag_names:
            continue
        if exclude_allergens and any(a in allergen_names for a in exclude_allergens):
            continue
        if excluded_tag_set and any(t in excluded_tag_set for t in tag_names):
            continue
        out.append(_recipe_to_out(db, r, user_id))
    return out


def get_recipe_out(db: Session, recipe_id: int, user_id: int | None):
    r = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if r is None:
        return None
    return _recipe_to_out(db, r, user_id)


def update_conditions(db: Session, user_id: int, conditions: list[str]):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        return None
    user.conditions = conditions
    db.commit(); db.refresh(user)
    return user


# ---------- conditions ----------
def create_condition(db: Session, name: str, excluded_tags: list[str] = None):
    c = db.query(models.Condition).filter(models.Condition.name == name).first()
    if not c:
        c = models.Condition(name=name)
        db.add(c); db.flush()
    for t in (excluded_tags or []):
        c.excluded_tags.append(_get_or_create_tag(db, t))
    db.commit(); db.refresh(c)
    return c


# ---------- workout log ----------
def create_workout_session(db: Session, user_id: int, data) -> models.WorkoutSession:
    s = models.WorkoutSession(user_id=user_id, date=data.date, name=data.name or "")
    db.add(s); db.flush()
    for i, ex in enumerate(data.exercises):
        e = models.WorkoutExercise(session_id=s.id, name=ex.name, order_idx=i)
        db.add(e); db.flush()
        for st in ex.sets:
            db.add(models.WorkoutSet(exercise_id=e.id, reps=st.reps, weight_kg=st.weight_kg))
    db.commit(); db.refresh(s)
    return s


def list_workout_sessions(db: Session, user_id: int, date: str | None = None):
    q = db.query(models.WorkoutSession).filter(models.WorkoutSession.user_id == user_id)
    if date:
        q = q.filter(models.WorkoutSession.date == date)
    return q.order_by(models.WorkoutSession.date.desc()).all()


def rename_workout_session(db, session_id, user_id, name):
    s = db.query(models.WorkoutSession).filter(
        models.WorkoutSession.id == session_id,
        models.WorkoutSession.user_id == user_id).first()
    if s is None:
        return None
    s.name = name
    db.commit(); db.refresh(s)
    return s


def latest_target_macros(db, user_id):
    from app import models as m
    p = db.query(m.UserProfile).filter(m.UserProfile.user_id == user_id)\
           .order_by(m.UserProfile.id.desc()).first()
    if p is None:
        return (0.0, 0.0, 0.0)
    r = db.query(m.CalcResult).filter(m.CalcResult.profile_id == p.id).first()
    if not r:
        return (0.0, 0.0, 0.0)
    return (r.protein_g, r.carbs_g, r.fat_g)


def set_unit_pref(db, user_id, unit):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if u is None:
        return None
    u.unit_pref = unit
    db.commit(); db.refresh(u)
    return u


# ---------- calorie log ----------
def upsert_calorie(db: Session, user_id: int, data):
    existing = db.query(models.CalorieLog).filter(
        models.CalorieLog.user_id == user_id,
        models.CalorieLog.date == data.date,
    ).first()
    if existing:
        existing.kcal = data.kcal
        existing.protein_g = data.protein_g
        existing.carbs_g = data.carbs_g
        existing.fat_g = data.fat_g
        existing.note = data.note
        row = existing
    else:
        row = models.CalorieLog(user_id=user_id, date=data.date,
                                 kcal=data.kcal, protein_g=data.protein_g,
                                 carbs_g=data.carbs_g, fat_g=data.fat_g, note=data.note)
        db.add(row)
    db.commit(); db.refresh(row)
    return row


def list_calories(db: Session, user_id: int, days: int = 7):
    rows = db.query(models.CalorieLog).filter(
        models.CalorieLog.user_id == user_id
    ).order_by(models.CalorieLog.date.asc()).all()
    return rows[-days:] if days else rows


def rate_recipe(db: Session, recipe_id: int, user_id: int, stars: int):
    existing = db.query(models.Rating).filter(
        models.Rating.recipe_id == recipe_id,
        models.Rating.user_id == user_id,
    ).first()
    if existing:
        existing.stars = stars
    else:
        db.add(models.Rating(recipe_id=recipe_id, user_id=user_id, stars=stars))
    db.commit()


def latest_target_calories(db: Session, user_id: int) -> float:
    from app import models as m
    p = db.query(m.UserProfile).filter(m.UserProfile.user_id == user_id)\
           .order_by(m.UserProfile.id.desc()).first()
    if p is None:
        return 0.0
    r = db.query(m.CalcResult).filter(m.CalcResult.profile_id == p.id).first()
    return r.target_calories if r else 0.0
