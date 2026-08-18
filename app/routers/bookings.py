"""
Booking API endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Booking
from app.schemas import BookingRequest, BookingResponse, PriceBreakdownResponse, PassengerResponse
from app.services.booking_service import create_booking, BookingError

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("/", response_model=BookingResponse, status_code=201)
def make_booking(request: BookingRequest, db: Session = Depends(get_db)):
    """
    Create a new cruise booking.

    Validates passengers, checks capacity, calculates pricing, optionally
    applies a promo code, and atomically reserves the spots.
    """
    passengers = [{"name": p.name, "age": p.age} for p in request.passengers]
    services = {
        "insurance": request.services.insurance,
        "wifi": request.services.wifi,
        "shore_excursion": request.services.shore_excursion,
    }

    try:
        booking = create_booking(
            db=db,
            customer_id=request.customer_id,
            cruise_id=request.cruise_id,
            passengers=passengers,
            services=services,
            promo_code=request.promo_code,
        )
    except BookingError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _build_booking_response(booking)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    """Retrieve a booking with full financial snapshot."""
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.passengers),
            joinedload(Booking.snapshot),
        )
        .filter(Booking.id == booking_id)
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail=f"Booking with ID {booking_id} not found.")

    return _build_booking_response(booking)


def _build_booking_response(booking: Booking) -> BookingResponse:
    """Convert a Booking ORM object to a BookingResponse schema."""
    passengers_resp = [
        PassengerResponse(
            name=p.name,
            age=p.age,
            passenger_type=p.passenger_type,
            fare_percentage=p.fare_percentage,
            fare_amount=p.fare_amount,
        )
        for p in booking.passengers
    ]

    snapshot = booking.snapshot
    price_breakdown = PriceBreakdownResponse(
        cruise_adult_fare_at_booking=snapshot.cruise_adult_fare_at_booking,
        cruise_nights_at_booking=snapshot.cruise_nights_at_booking,
        raw_cruise_fare=snapshot.raw_cruise_fare,
        group_discount_pct=snapshot.group_discount_pct,
        group_discount_amt=snapshot.group_discount_amt,
        discounted_cruise_fare=snapshot.discounted_cruise_fare,
        insurance_total=snapshot.insurance_total,
        wifi_total=snapshot.wifi_total,
        excursion_total=snapshot.excursion_total,
        services_total=snapshot.services_total,
        subtotal=snapshot.subtotal,
        promo_code=snapshot.promo_code,
        promo_discount_amt=snapshot.promo_discount_amt,
        net_amount=snapshot.net_amount,
        tax_rate=snapshot.tax_rate,
        tax_amount=snapshot.tax_amount,
        final_total=snapshot.final_total,
    )

    return BookingResponse(
        id=booking.id,
        customer_id=booking.customer_id,
        cruise_id=booking.cruise_id,
        passenger_count=booking.passenger_count,
        status=booking.status,
        booking_date=booking.booking_date,
        passengers=passengers_resp,
        price_breakdown=price_breakdown,
    )
