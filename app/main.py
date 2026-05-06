import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import routes, auth_routes, workspace_routes
from app.models.database import engine, Base, SessionLocal
import app.models.db_models  # Ensures models are registered
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize the database
Base.metadata.create_all(bind=engine)


def seed_demo_users():
    """Optional bootstrap accounts when DB is empty (dev/demo only)."""
    db = SessionLocal()
    try:
        from app.models.db_models import User
        from app.auth.security import get_password_hash

        if db.query(User).count() > 0:
            return
        pw = os.getenv("TENDERSHIELD_BOOTSTRAP_PASSWORD", "ChangeMe!123")
        for username, role in (
            ("admin", "admin"),
            ("officer", "officer"),
            ("public", "public"),
        ):
            db.add(
                User(
                    username=username,
                    email=f"{username}@local",
                    hashed_password=get_password_hash(pw),
                    role=role,
                )
            )
        db.commit()
    finally:
        db.close()


seed_demo_users()

app = FastAPI(
    title="TenderShield AI API",
    description="Explainable Eligibility Analysis for Government Procurement",
    version="1.0.0"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router, prefix="/api/v1")
app.include_router(auth_routes.router, prefix="/api/v1")
app.include_router(workspace_routes.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"message": "Welcome to TenderShield AI API"}
