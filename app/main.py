"""
Cruise Booking System — FastAPI Application Entry Point.

Startup:
    1. Creates all database tables
    2. Seeds initial data (cruises, promotions, sample customers)
    3. Registers API routers
    4. Serves frontend static files
"""

import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import engine, SessionLocal, Base
from app.seed import seed_database

# Import all models so Base.metadata knows about them
from app.models import (  # noqa: F401
    Cruise,
    Customer,
    Promotion,
    Booking,
    BookingPassenger,
    BookingSnapshot,
    PromoRedemption,
)

from app.routers import cruises, bookings, customers

# Resolve path to the frontend directory (sibling of the app/ package)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: create tables and seed data on startup."""
    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("[OK] Database tables created")

    # Seed initial data
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    yield  # App runs here

    # Shutdown (nothing to clean up for SQLite)
    print("[STOP] Application shutdown")


app = FastAPI(
    title="Cruise Booking System",
    description=(
        "API for booking cruise vacations with atomic capacity management, "
        "immutable financial snapshots, and promotion validation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Allow browser frontends on any origin (dev mode)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers (these take priority over the static mount)
app.include_router(cruises.router)
app.include_router(bookings.router)
app.include_router(customers.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Cruise Booking System",
        "version": "1.0.0",
    }


@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the frontend index.html at the root URL."""
    return FileResponse(FRONTEND_DIR / "index.html")


# Mount any other static assets (CSS, JS, images) from the frontend folder
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
