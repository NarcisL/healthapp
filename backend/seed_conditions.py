# backend/seed_conditions.py
from app.database import SessionLocal, init_db
from app.crud import create_condition

def main():
    init_db()
    db = SessionLocal()
    create_condition(db, "diabetes", excluded_tags=["sugary"])
    db.close()
    print("seeded conditions")

if __name__ == "__main__":
    main()
