# backend/seed_admin.py
import os
from app.database import SessionLocal, init_db
from app.crud import create_admin

def main():
    init_db()
    db = SessionLocal()
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "admin123")
    user = create_admin(db, username, password)
    db.close()
    if user:
        print(f"admin '{username}' created")
    else:
        print(f"admin '{username}' already exists")

if __name__ == "__main__":
    main()
