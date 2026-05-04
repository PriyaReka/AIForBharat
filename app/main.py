from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import routes
from app.models.database import engine, Base
import app.models.db_models # Ensures models are registered
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize the database
Base.metadata.create_all(bind=engine)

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

@app.get("/")
def read_root():
    return {"message": "Welcome to TenderShield AI API"}
