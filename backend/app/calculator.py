# backend/app/calculator.py
from __future__ import annotations
from dataclasses import dataclass


ACTIVITY_LEVELS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}


def activity_multiplier(activity: str) -> float:
    return ACTIVITY_LEVELS.get(activity, 1.2)


@dataclass
class MacroResult:
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float


def calc_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender.lower() == "male" else base - 161


def goal_multiplier(goal: str) -> float:
    return {
        "lose_weight": 0.80,
        "gain_muscle": 1.15,
        "body_recomp": 1.00,
        "maintain": 1.00,
    }[goal]


def protein_factor(goal: str) -> float:
    return {
        "lose_weight": 2.0,
        "gain_muscle": 1.8,
        "body_recomp": 2.0,
        "maintain": 1.6,
    }[goal]


def calculate(weight_kg: float, height_cm: float, age: int,
              gender: str, goal: str, activity: float = 1.2) -> MacroResult:
    bmr = calc_bmr(weight_kg, height_cm, age, gender)
    tdee = bmr * activity
    target = tdee * goal_multiplier(goal)
    protein_g = protein_factor(goal) * weight_kg
    fat_g = (target * 0.25) / 9
    carbs_g = max((target - protein_g * 4 - fat_g * 9) / 4, 0)
    return MacroResult(
        bmr=round(bmr, 1),
        tdee=round(tdee, 1),
        target_calories=round(target, 1),
        protein_g=round(protein_g, 1),
        carbs_g=round(carbs_g, 1),
        fat_g=round(fat_g, 1),
    )


def rolling_target(intake_history: list[float], base_target: float, window: int = 7) -> float:
    """Dynamically allocate today's calorie budget.

    Uses the mean of the last `window` days of actual intake, clamped to
    [0.8, 1.2] * base_target, so a very low day and a very high day average out
    instead of each day being judged against the static target alone.
    Falls back to base_target when there is no history.
    """
    if not intake_history or base_target <= 0:
        return float(base_target)
    recent = intake_history[-window:]
    avg = sum(recent) / len(recent)
    low, high = 0.8 * base_target, 1.2 * base_target
    return float(min(max(avg, low), high))
