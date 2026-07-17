# backend/seed_recipes.py
from app.database import SessionLocal, init_db
from app.crud import create_recipe
from app.schemas import RecipeCreate, IngredientIn

SEED = [
    {"title": "Grilled Chicken & Broccoli", "description": "High-protein, low-cal.",
     "base_portions": 2,
     "ingredients": [{"name": "Chicken breast", "quantity": 300, "unit": "g"},
                    {"name": "Broccoli", "quantity": 200, "unit": "g"}],
     "tags": ["lose_weight", "maintain"], "allergens": []},
    {"title": "Salmon & Quinoa Bowl", "description": "Omega-3 rich pescatarian.",
     "base_portions": 2,
     "ingredients": [{"name": "Salmon", "quantity": 250, "unit": "g"},
                    {"name": "Quinoa", "quantity": 120, "unit": "g"}],
     "tags": ["gain_muscle", "body_recomp", "pescatarian"], "allergens": ["fish"]},
    {"title": "Tofu Veggie Stir-fry", "description": "Vegan, high fiber.",
     "base_portions": 3,
     "ingredients": [{"name": "Tofu", "quantity": 300, "unit": "g"},
                    {"name": "Mixed veg", "quantity": 250, "unit": "g"}],
     "tags": ["lose_weight", "vegan", "body_recomp"], "allergens": ["soy"]},
    {"title": "Beef & Sweet Potato", "description": "Muscle-build surplus.",
     "base_portions": 2,
     "ingredients": [{"name": "Beef", "quantity": 300, "unit": "g"},
                    {"name": "Sweet potato", "quantity": 200, "unit": "g"}],
     "tags": ["gain_muscle"], "allergens": []},
    {"title": "Greek Yogurt Parfait", "description": "High protein snack.",
     "base_portions": 1,
     "ingredients": [{"name": "Greek yogurt", "quantity": 200, "unit": "g"},
                    {"name": "Berries", "quantity": 100, "unit": "g"}],
     "tags": ["maintain", "body_recomp", "sugary"], "allergens": ["dairy"]},
    {"title": "Lentil Dahl", "description": "Vegan, budget-friendly.",
     "base_portions": 4,
     "ingredients": [{"name": "Red lentils", "quantity": 250, "unit": "g"},
                    {"name": "Tomato", "quantity": 200, "unit": "g"}],
     "tags": ["vegan", "lose_weight", "maintain"], "allergens": []},
    {"title": "Tuna Poke Bowl", "description": "Pescatarian lean protein.",
     "base_portions": 2,
     "ingredients": [{"name": "Tuna", "quantity": 250, "unit": "g"},
                    {"name": "Rice", "quantity": 150, "unit": "g"}],
     "tags": ["pescatarian", "body_recomp"], "allergens": ["fish", "soy"]},
    {"title": "Egg & Avocado Toast", "description": "Quick maintain meal.",
     "base_portions": 1,
     "ingredients": [{"name": "Eggs", "quantity": 2, "unit": "pc"},
                    {"name": "Avocado", "quantity": 1, "unit": "pc"}],
     "tags": ["maintain"], "allergens": ["egg"]},
]


def main():
    init_db()
    db = SessionLocal()
    for s in SEED:
        create_recipe(db, RecipeCreate(**s))
    db.close()
    print(f"seeded {len(SEED)} recipes")


if __name__ == "__main__":
    main()
