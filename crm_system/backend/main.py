"""FastAPI application entry point."""
import os
from dotenv import load_dotenv

load_dotenv()  # must run before database is imported, or DATABASE_URL from .env is ignored

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from api import leads, customers, activities, rules, auth, dashboard, email, ai, email_inbound, listings, meta, tenant_requirements

app = FastAPI(title="Customer Lifecycle CRM", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(leads.router, prefix="/api/leads", tags=["Leads"])
app.include_router(customers.router, prefix="/api/customers", tags=["Customers"])
app.include_router(activities.router, prefix="/api/activities", tags=["Activities"])
app.include_router(rules.router, prefix="/api/rules", tags=["Rules"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(email.router, prefix="/api/email", tags=["Email"])
app.include_router(ai.router, prefix="/api/ai", tags=["AI"])
app.include_router(email_inbound.router, prefix="/api/email", tags=["Email"])
app.include_router(listings.router, prefix="/api/listings", tags=["Listings"])
app.include_router(meta.router, prefix="/api/meta", tags=["Meta"])
app.include_router(tenant_requirements.router, prefix="/api/tenant-requirements", tags=["TenantRequirements"])


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    from services import scheduler
    scheduler.start()
    from models import User, UserRole
    from services.auth import hash_password
    from database import SessionLocal
    db = SessionLocal()
    try:
        if not db.query(User).first():
            admin = User(
                username="admin",
                email="admin@crm.local",
                hashed_password=hash_password("admin123"),
                full_name="Admin",
                role=UserRole.admin,
            )
            db.add(admin)
            db.commit()
            print("Default admin user created: admin / admin123")
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/api/ingest/status")
def ingest_status():
    """When the Telegram / Beegru fetch last succeeded."""
    from services import scheduler
    return scheduler.status()
