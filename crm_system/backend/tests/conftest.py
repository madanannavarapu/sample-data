"""Test fixtures: in-memory SQLite, seeded admin, auth headers."""
import os
import pytest
from fastapi.testclient import TestClient

# Override DB to in-memory SQLite BEFORE any app imports
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from database import engine, Base, SessionLocal, get_db
from models import User, UserRole
from services.auth import hash_password, create_access_token
from main import app

Base.metadata.create_all(bind=engine)

# Seed admin user once at module load
_db = SessionLocal()
if not _db.query(User).filter(User.username == "admin").first():
    _db.add(User(
        username="admin", email="admin@crm.local",
        hashed_password=hash_password("admin123"),
        full_name="Admin", role=UserRole.admin,
    ))
    _db.commit()
_db.close()


@pytest.fixture(autouse=True)
def db_session():
    """Each test gets a clean transaction rolled back after."""
    conn = engine.connect()
    trans = conn.begin()
    session = SessionLocal(bind=conn)
    # Override the dependency
    def override_get_db():
        try:
            yield session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    yield session
    trans.rollback()
    conn.close()
    app.dependency_overrides.clear()


@pytest.fixture
def client(db_session):
    """Test client with clean DB for each test."""
    return TestClient(app)


@pytest.fixture
def admin_token():
    """JWT for the seeded admin user."""
    return create_access_token({"sub": "1", "role": "admin"})


@pytest.fixture
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def staff_token():
    """JWT for a staff user (sales role)."""
    db = SessionLocal()
    user = db.query(User).filter(User.username == "sales_user").first()
    if not user:
        user = User(
            username="sales_user", email="sales@crm.local",
            hashed_password=hash_password("sales123"),
            full_name="Sales Rep", role=UserRole.sales,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    db.close()
    return create_access_token({"sub": str(user.id), "role": "sales"})


@pytest.fixture
def staff_headers(staff_token):
    return {"Authorization": f"Bearer {staff_token}"}
