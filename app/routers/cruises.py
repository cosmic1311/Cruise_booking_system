"""
Cruise API endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Cruise
from app.schemas import CruiseResponse

router = APIRouter(prefix="/cruises", tags=["Cruises"])


@router.get("/", response_model=list[CruiseResponse])
def list_cruises(db: Session = Depends(get_db)):
    """List all available cruises with current capacity."""
    cruises = db.query(Cruise).order_by(Cruise.id).all()
    return cruises


@router.get("/{cruise_id}", response_model=CruiseResponse)
def get_cruise(cruise_id: int, db: Session = Depends(get_db)):
    """Get a single cruise by ID."""
    cruise = db.query(Cruise).filter(Cruise.id == cruise_id).first()
    if not cruise:
        raise HTTPException(status_code=404, detail=f"Cruise with ID {cruise_id} not found.")
    return cruise
