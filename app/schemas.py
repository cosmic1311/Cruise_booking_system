"""
Pydantic schemas for request validation and response serialization.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Passenger
# ---------------------------------------------------------------------------
class PassengerInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    age: int = Field(..., ge=0, le=150)


class PassengerResponse(BaseModel):
    name: str
    age: int
    passenger_type: str
    fare_percentage: Decimal
    fare_amount: Decimal

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Optional Services
# ---------------------------------------------------------------------------
class OptionalServices(BaseModel):
    insurance: bool = False
    wifi: bool = False
    shore_excursion: bool = False


# ---------------------------------------------------------------------------
# Booking Request / Response
# ---------------------------------------------------------------------------
class BookingRequest(BaseModel):
    customer_id: int
    cruise_id: int
    passengers: list[PassengerInput] = Field(..., min_length=1, max_length=6)
    promo_code: Optional[str] = None
    services: OptionalServices = OptionalServices()

    @field_validator("passengers")
    @classmethod
    def validate_passenger_count(cls, v):
        if len(v) > 6:
            raise ValueError("Maximum 6 passengers per booking")
        if len(v) < 1:
            raise ValueError("At least 1 passenger required")
        return v


class PriceBreakdownResponse(BaseModel):
    cruise_adult_fare_at_booking: Decimal
    cruise_nights_at_booking: int
    raw_cruise_fare: Decimal
    group_discount_pct: Decimal
    group_discount_amt: Decimal
    discounted_cruise_fare: Decimal
    insurance_total: Decimal
    wifi_total: Decimal
    excursion_total: Decimal
    services_total: Decimal
    subtotal: Decimal
    promo_code: Optional[str]
    promo_discount_amt: Decimal
    net_amount: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    final_total: Decimal

    model_config = {"from_attributes": True}


class BookingResponse(BaseModel):
    id: int
    customer_id: int
    cruise_id: int
    passenger_count: int
    status: str
    booking_date: datetime
    passengers: list[PassengerResponse]
    price_breakdown: PriceBreakdownResponse

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Cruise
# ---------------------------------------------------------------------------
class CruiseResponse(BaseModel):
    id: int
    cruise_line: str
    ship_name: str
    destination: str
    nights: int
    adult_fare: Decimal
    capacity: int

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Customer
# ---------------------------------------------------------------------------
class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)


class CustomerResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Promotion
# ---------------------------------------------------------------------------
class PromotionResponse(BaseModel):
    id: int
    code: str
    discount_type: str
    discount_value: Decimal
    valid_from: str
    valid_to: str
    max_uses: int
    max_per_customer: int
    min_spend: Optional[Decimal]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Generic Error
# ---------------------------------------------------------------------------
class ErrorResponse(BaseModel):
    detail: str
