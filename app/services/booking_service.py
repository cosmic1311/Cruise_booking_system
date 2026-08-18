"""
Booking Service — orchestrates the complete booking flow.

Responsibilities:
    1. Validate passenger rules (min 1 adult, max 6 total)
    2. Validate cruise exists and has capacity
    3. Calculate pricing (pure function call)
    4. Validate promo if provided (after subtotal is known)
    5. Atomically: decrement capacity, persist booking + snapshot + redemption
"""

from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models import (
    Cruise,
    Customer,
    Booking,
    BookingPassenger,
    BookingSnapshot,
    PromoRedemption,
)
from app.pricing import calculate_price
from app.services.promo_service import validate_promo, PromoValidationError


class BookingError(Exception):
    """Raised when a booking cannot be completed."""
    pass


def create_booking(
    db: Session,
    customer_id: int,
    cruise_id: int,
    passengers: list[dict],
    services: dict,
    promo_code: str | None = None,
) -> Booking:
    """
    Create a booking with atomic capacity decrement and immutable snapshot.

    This function uses SQLite's BEGIN IMMEDIATE to acquire a reserved lock
    at transaction start, preventing concurrent capacity race conditions.

    Args:
        db: SQLAlchemy session (transaction managed here)
        customer_id: ID of the booking customer
        cruise_id: ID of the cruise to book
        passengers: List of {"name": str, "age": int}
        services: {"insurance": bool, "wifi": bool, "shore_excursion": bool}
        promo_code: Optional promo code string

    Returns:
        The created Booking ORM object with all relationships loaded

    Raises:
        BookingError: If any validation or capacity check fails
    """
    total_pax = len(passengers)

    # -----------------------------------------------------------------------
    # Pre-validation (before touching DB heavily)
    # -----------------------------------------------------------------------

    # 1. Passenger count limits
    if total_pax < 1:
        raise BookingError("At least 1 passenger is required.")
    if total_pax > 6:
        raise BookingError("Maximum 6 passengers per booking.")

    # 2. At least 1 adult (age >= 18)
    adult_count = sum(1 for p in passengers if p["age"] >= 18)
    if adult_count < 1:
        raise BookingError("At least 1 adult (age >= 18) is required per booking.")

    # 3. Age validation
    for p in passengers:
        if p["age"] < 0:
            raise BookingError(f"Invalid age {p['age']} for passenger '{p['name']}'.")

    # 4. Customer exists
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise BookingError(f"Customer with ID {customer_id} not found.")

    # 5. Cruise exists and initial capacity check
    cruise = db.query(Cruise).filter(Cruise.id == cruise_id).first()
    if not cruise:
        raise BookingError(f"Cruise with ID {cruise_id} not found.")

    if cruise.capacity < total_pax:
        if cruise.capacity == 0:
            raise BookingError(
                f"Cruise '{cruise.ship_name}' has no available capacity."
            )
        raise BookingError(
            f"Cruise '{cruise.ship_name}' has only {cruise.capacity} spots "
            f"available, but {total_pax} were requested."
        )

    # -----------------------------------------------------------------------
    # Calculate pricing (pure function — no DB needed)
    # -----------------------------------------------------------------------
    price_result = calculate_price(
        adult_fare=Decimal(str(cruise.adult_fare)),
        nights=cruise.nights,
        passengers=passengers,
        services=services,
        promo=None,  # promo applied after subtotal is known
    )

    # -----------------------------------------------------------------------
    # Validate promo code (needs subtotal from price calculation)
    # -----------------------------------------------------------------------
    validated_promo = None
    if promo_code:
        try:
            validated_promo = validate_promo(
                db=db,
                promo_code=promo_code,
                customer_id=customer_id,
                subtotal=price_result["subtotal"],
            )
        except PromoValidationError as e:
            raise BookingError(str(e))

        # Recalculate with promo applied
        price_result = calculate_price(
            adult_fare=Decimal(str(cruise.adult_fare)),
            nights=cruise.nights,
            passengers=passengers,
            services=services,
            promo={
                "code": validated_promo.code,
                "discount_type": validated_promo.discount_type,
                "discount_value": Decimal(str(validated_promo.discount_value)),
            },
        )

    # -----------------------------------------------------------------------
    # ATOMIC TRANSACTION: capacity decrement + persist all records
    # -----------------------------------------------------------------------
    try:
        # Use BEGIN IMMEDIATE for SQLite write-level locking
        db.execute(text("BEGIN IMMEDIATE"))
    except Exception:
        # If we're already in a transaction, just proceed
        pass

    try:
        # Re-read capacity inside the lock to prevent race conditions
        cruise_locked = db.query(Cruise).filter(Cruise.id == cruise_id).with_for_update().first()

        # For SQLite fallback: re-query fresh
        if cruise_locked is None:
            db.rollback()
            raise BookingError(f"Cruise with ID {cruise_id} not found.")

        # Double-check capacity under lock
        db.refresh(cruise_locked)
        if cruise_locked.capacity < total_pax:
            db.rollback()
            if cruise_locked.capacity == 0:
                raise BookingError(
                    f"Cruise '{cruise_locked.ship_name}' has no available capacity."
                )
            raise BookingError(
                f"Cruise '{cruise_locked.ship_name}' has only "
                f"{cruise_locked.capacity} spots available, but "
                f"{total_pax} were requested."
            )

        # Atomically decrement capacity
        cruise_locked.capacity = cruise_locked.capacity - total_pax

        # Create the booking record
        booking = Booking(
            customer_id=customer_id,
            cruise_id=cruise_id,
            promo_id=validated_promo.id if validated_promo else None,
            passenger_count=total_pax,
            status="confirmed",
        )
        db.add(booking)
        db.flush()  # Get the booking ID

        # Persist per-passenger fare snapshots
        for pf in price_result["passenger_fares"]:
            bp = BookingPassenger(
                booking_id=booking.id,
                name=pf.name,
                age=pf.age,
                passenger_type=pf.passenger_type,
                fare_percentage=pf.fare_percentage,
                fare_amount=pf.fare_amount,
            )
            db.add(bp)

        # Persist immutable financial snapshot
        snapshot = BookingSnapshot(
            booking_id=booking.id,
            cruise_adult_fare_at_booking=price_result["cruise_adult_fare_at_booking"],
            cruise_nights_at_booking=price_result["cruise_nights_at_booking"],
            raw_cruise_fare=price_result["raw_cruise_fare"],
            group_discount_pct=price_result["group_discount_pct"],
            group_discount_amt=price_result["group_discount_amt"],
            discounted_cruise_fare=price_result["discounted_cruise_fare"],
            insurance_total=price_result["insurance_total"],
            wifi_total=price_result["wifi_total"],
            excursion_total=price_result["excursion_total"],
            services_total=price_result["services_total"],
            subtotal=price_result["subtotal"],
            promo_code=price_result["promo_code"],
            promo_discount_amt=price_result["promo_discount_amt"],
            net_amount=price_result["net_amount"],
            tax_rate=price_result["tax_rate"],
            tax_amount=price_result["tax_amount"],
            final_total=price_result["final_total"],
        )
        db.add(snapshot)

        # Persist promo redemption if used
        if validated_promo:
            redemption = PromoRedemption(
                promo_id=validated_promo.id,
                customer_id=customer_id,
                booking_id=booking.id,
            )
            db.add(redemption)

        db.commit()
        db.refresh(booking)
        return booking

    except BookingError:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise BookingError(f"Unexpected error during booking: {str(e)}")
