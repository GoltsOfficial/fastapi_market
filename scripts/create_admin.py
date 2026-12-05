# scripts/create_admin.py
from app.database import SessionLocal
from app.models import User
from app.security import hash_password

db = SessionLocal()
admin = User(
    email="admin@shop.local",
    username="admin",
    hashed_password=hash_password("admin123"),
    role="admin",
)
db.add(admin);
db.commit();
db.close()
print("Admin created: admin / admin123")
