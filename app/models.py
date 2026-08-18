"""
SQLAlchemy ORM models for the Cruise Booking System.

Tables:
    - cruises:            Ship catalog with live capacity counter
    - customers:          Customer records
    - promotions:         Promotion/coupon definitions
    - bookings:           Parent booking record
    - booking_passengers: Per-passenger fare snapshot
    - booking_snapshots:  Immutable financial snapshot of entire calculation
    - promo_redemptions:  Tracks promo usage per customer and globally
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    Enum as SAEnum,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------------------------------------------------------------------------
# Cruises
# ---------------------------------------------------------------------------
class Cruise(Base):
    __tablename__ = "cruises"

    id = Column(Integer, primary_key=True, index=True)
    cruise_line = Column(String(100), nullable=False)
    ship_name = Column(String(100), nullable=False)
    destination = Column(String(100), nullable=False)
    nights = Column(Integer, nullable=False)
    adult_fare = Column(Numeric(10, 2), nullable=False)
    capacity = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint("nights > 0", name="ck_cruise_nights_positive"),
        CheckConstraint("adult_fare >= 0", name="ck_cruise_fare_non_negative"),
        CheckConstraint("capacity >= 0", name="ck_cruise_capacity_non_negative"),
    )

    bookings = relationship("Booking", back_populates="cruise")


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------
class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    bookings = relationship("Booking", back_populates="customer")
    promo_redemptions = relationship("PromoRedemption", back_populates="customer")


# ---------------------------------------------------------------------------
# Promotions
# ---------------------------------------------------------------------------
class Promotion(Base):
    __tablename__ = "promotions"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), nullable=False, unique=True, index=True)
    discount_type = Column(String(10), nullable=False)          # "percent" or "fixed"
    discount_value = Column(Numeric(10, 2), nullable=False)     # e.g. 10.00 for 10%, or 150.00 for $150
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=False)
    max_uses = Column(Integer, nullable=False)                  # global cap
    max_per_customer = Column(Integer, nullable=False)          # per-customer cap
    min_spend = Column(Numeric(10, 2), nullable=True)           # NULL = no minimum

    __table_args__ = (
        CheckConstraint("discount_type IN ('percent', 'fixed')", name="ck_promo_type"),
        CheckConstraint("discount_value > 0", name="ck_promo_value_positive"),
        CheckConstraint("max_uses > 0", name="ck_promo_max_uses_positive"),
        CheckConstraint("max_per_customer > 0", name="ck_promo_max_per_cust_positive"),
    )

    redemptions = relationship("PromoRedemption", back_populates="promotion")


# ---------------------------------------------------------------------------
# Bookings
# ---------------------------------------------------------------------------
class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    cruise_id = Column(Integer, ForeignKey("cruises.id"), nullable=False)
    promo_id = Column(Integer, ForeignKey("promotions.id"), nullable=True)
    passenger_count = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="confirmed")
    booking_date = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        CheckConstraint("passenger_count >= 1", name="ck_booking_min_pax"),
        CheckConstraint("passenger_count <= 6", name="ck_booking_max_pax"),
    )

    customer = relationship("Customer", back_populates="bookings")
    cruise = relationship("Cruise", back_populates="bookings")
    passengers = relationship("BookingPassenger", back_populates="booking", cascade="all, delete-orphan")
    snapshot = relationship("BookingSnapshot", back_populates="booking", uselist=False, cascade="all, delete-orphan")
    promo_redemption = relationship("PromoRedemption", back_populates="booking", uselist=False, cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Booking Passengers (per-passenger fare snapshot)
# ---------------------------------------------------------------------------
class BookingPassenger(Base):
    __tablename__ = "booking_passengers"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False)
    name = Column(String(150), nullable=False)
    age = Column(Integer, nullable=False)
    passenger_type = Column(String(10), nullable=False)   # "adult", "child_0_4", "child_5_11", "child_12_17"
    fare_percentage = Column(Numeric(5, 2), nullable=False)  # 100, 0, 50, 75
    fare_amount = Column(Numeric(10, 2), nullable=False)     # actual fare for this passenger

    __table_args__ = (
        CheckConstraint("age >= 0", name="ck_passenger_age_non_negative"),
    )

    booking = relationship("Booking", back_populates="passengers")


# ---------------------------------------------------------------------------
# Booking Snapshot (immutable financial record)
# ---------------------------------------------------------------------------
class BookingSnapshot(Base):
    """
    Immutable financial snapshot. Every value that contributed to the final
    price is frozen at booking time so that price changes never affect
    historical orders.
    """
    __tablename__ = "booking_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, unique=True)

    # Cruise fare details at time of booking
    cruise_adult_fare_at_booking = Column(Numeric(10, 2), nullable=False)
    cruise_nights_at_booking = Column(Integer, nullable=False)

    # Step A: Base fares
    raw_cruise_fare = Column(Numeric(10, 2), nullable=False)

    # Step B: Group discount
    group_discount_pct = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    group_discount_amt = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    discounted_cruise_fare = Column(Numeric(10, 2), nullable=False)

    # Step C: Optional services
    insurance_total = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    wifi_total = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    excursion_total = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    services_total = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))

    # Subtotal = discounted cruise fare + services
    subtotal = Column(Numeric(10, 2), nullable=False)

    # Step D: Promo & tax
    promo_code = Column(String(30), nullable=True)
    promo_discount_amt = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    net_amount = Column(Numeric(10, 2), nullable=False)
    tax_rate = Column(Numeric(5, 4), nullable=False, default=Decimal("0.12"))
    tax_amount = Column(Numeric(10, 2), nullable=False)
    final_total = Column(Numeric(10, 2), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    booking = relationship("Booking", back_populates="snapshot")


# ---------------------------------------------------------------------------
# Promo Redemptions (usage tracking)
# ---------------------------------------------------------------------------
class PromoRedemption(Base):
    __tablename__ = "promo_redemptions"

    id = Column(Integer, primary_key=True, index=True)
    promo_id = Column(Integer, ForeignKey("promotions.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, unique=True)
    redeemed_at = Column(DateTime, default=datetime.utcnow)

    promotion = relationship("Promotion", back_populates="redemptions")
    customer = relationship("Customer", back_populates="promo_redemptions")
    booking = relationship("Booking", back_populates="promo_redemption")
