# backend/tests/test_calculator.py
import math
from app.calculator import calc_bmr, calculate, rolling_target

# Known reference: male, 30y, 180cm, 80kg
# BMR = 10*80 + 6.25*180 - 5*30 + 5 = 800 + 1125 - 150 + 5 = 1780
def test_calc_bmr_male():
    assert math.isclose(calc_bmr(80, 180, 30, "male"), 1780.0, rel_tol=1e-6)

# Female: 800 + 1125 - 150 - 161 = 1614
def test_calc_bmr_female():
    assert math.isclose(calc_bmr(80, 180, 30, "female"), 1614.0, rel_tol=1e-6)

def test_calculate_lose_weight():
    r = calculate(80, 180, 30, "male", "lose_weight")
    assert math.isclose(r.bmr, 1780.0, rel_tol=1e-6)
    assert math.isclose(r.tdee, 1780 * 1.2, rel_tol=1e-6)
    # 20% deficit
    assert math.isclose(r.target_calories, 1780 * 1.2 * 0.80, rel_tol=1e-6)
    # protein 2.0 g/kg
    assert math.isclose(r.protein_g, 160.0, rel_tol=1e-6)
    # fat 25% of target /9
    assert math.isclose(r.fat_g, (r.target_calories * 0.25) / 9, rel_tol=1e-3)
    assert r.carbs_g >= 0

def test_calculate_gain_muscle_surplus():
    r = calculate(80, 180, 30, "male", "gain_muscle")
    assert math.isclose(r.target_calories, 1780 * 1.2 * 1.15, rel_tol=1e-6)
    assert math.isclose(r.protein_g, 80 * 1.8, rel_tol=1e-6)

def test_calculate_body_recomp_is_maintenance():
    r = calculate(80, 180, 30, "male", "body_recomp")
    assert math.isclose(r.target_calories, 1780 * 1.2, rel_tol=1e-6)

def test_rolling_target_averages_out():
    base = 2000.0
    # yesterday 600, day before 3000 -> avg 1800, within clamp -> ~1800
    assert math.isclose(rolling_target([3000.0, 600.0], base), 1800.0, rel_tol=1e-6)

def test_rolling_target_clamps_high():
    base = 2000.0
    # all 5000 -> avg 5000, clamp to 1.2*base=2400
    assert math.isclose(rolling_target([5000.0] * 7, base), 2400.0, rel_tol=1e-6)

def test_rolling_target_empty_uses_base():
    assert math.isclose(rolling_target([], 2000.0), 2000.0, rel_tol=1e-6)
