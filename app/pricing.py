"""
Pure Pricing Calculation Engine.

Zero database dependencies — takes structured inputs and returns a complete
price breakdown dict. All arithmetic uses Decimal for financial precision.

Execution Order (per spec):
    A. Base Fares        → classify passengers, sum individual fares
    B. Group Discount    → 0%/5%/10% applied to Raw Cruise Fare only
    C. Optional Services → insurance, wi-fi, excursion (per-pax, wi-fi also per-night)
    D. Promo & Tax       → promo on subtotal (capped), 12% tax on net
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

# Constants
TAX_RATE = Decimal("0.12")

INSURANCE_PER_PAX = Decimal("80.00")
WIFI_PER_PAX_PER_NIGHT = Decimal("15.00")
EXCURSION_PER_PAX = Decimal("120.00")

# Group discount thresholds
GROUP_DISCOUNT_TIERS = [
    (5, 6, Decimal("0.10")),   # 5-6 passengers → 10%
    (3, 4, Decimal("0.05")),   # 3-4 passengers → 5%
    (1, 2, Decimal("0.00")),   # 1-2 passengers → 0%
]


def _round2(value: Decimal) -> Decimal:
    """Round to 2 decimal places using banker's rounding."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# Passenger Classification
# ---------------------------------------------------------------------------

@dataclass
class PassengerFare:
    name: str
    age: int
    passenger_type: str
    fare_percentage: Decimal
    fare_amount: Decimal


def classify_passenger(name: str, age: int, adult_fare: Decimal) -> PassengerFare:
    """Classify a passenger and compute their individual fare."""
    if age >= 18:
        return PassengerFare(
            name=name, age=age, passenger_type="adult",
            fare_percentage=Decimal("100.00"),
            fare_amount=_round2(adult_fare),
        )
    elif 12 <= age <= 17:
        return PassengerFare(
            name=name, age=age, passenger_type="child_12_17",
            fare_percentage=Decimal("75.00"),
            fare_amount=_round2(adult_fare * Decimal("0.75")),
        )
    elif 5 <= age <= 11:
        return PassengerFare(
            name=name, age=age, passenger_type="child_5_11",
            fare_percentage=Decimal("50.00"),
            fare_amount=_round2(adult_fare * Decimal("0.50")),
        )
    else:  # 0-4
        return PassengerFare(
            name=name, age=age, passenger_type="child_0_4",
            fare_percentage=Decimal("0.00"),
            fare_amount=Decimal("0.00"),
        )


# ---------------------------------------------------------------------------
# Group Discount
# ---------------------------------------------------------------------------

def get_group_discount_pct(total_pax: int) -> Decimal:
    """Return the group discount percentage for the given passenger count."""
    for low, high, pct in GROUP_DISCOUNT_TIERS:
        if low <= total_pax <= high:
            return pct
    return Decimal("0.00")


# ---------------------------------------------------------------------------
# Main Pricing Function
# ---------------------------------------------------------------------------

def calculate_price(
    adult_fare: Decimal,
    nights: int,
    passengers: list[dict],          # [{"name": str, "age": int}, ...]
    services: dict,                   # {"insurance": bool, "wifi": bool, "shore_excursion": bool}
    promo: Optional[dict] = None,     # {"discount_type": "percent"|"fixed", "discount_value": Decimal, "code": str}
) -> dict:
    """
    Calculate the complete price breakdown for a booking.

    Returns a dict with every intermediate value for snapshotting.
    """
    adult_fare = Decimal(str(adult_fare))
    total_pax = len(passengers)

    # -----------------------------------------------------------------------
    # Step A: Base Fares
    # -----------------------------------------------------------------------
    passenger_fares = [
        classify_passenger(p["name"], p["age"], adult_fare)
        for p in passengers
    ]

    raw_cruise_fare = _round2(sum(pf.fare_amount for pf in passenger_fares))

    # -----------------------------------------------------------------------
    # Step B: Group Discount (applies to Raw Cruise Fare ONLY)
    # -----------------------------------------------------------------------
    group_discount_pct = get_group_discount_pct(total_pax)
    group_discount_amt = _round2(raw_cruise_fare * group_discount_pct)
    discounted_cruise_fare = _round2(raw_cruise_fare - group_discount_amt)

    # -----------------------------------------------------------------------
    # Step C: Optional Services (pre-tax)
    # -----------------------------------------------------------------------
    insurance_total = Decimal("0.00")
    wifi_total = Decimal("0.00")
    excursion_total = Decimal("0.00")

    if services.get("insurance"):
        insurance_total = _round2(INSURANCE_PER_PAX * total_pax)
    if services.get("wifi"):
        wifi_total = _round2(WIFI_PER_PAX_PER_NIGHT * total_pax * nights)
    if services.get("shore_excursion"):
        excursion_total = _round2(EXCURSION_PER_PAX * total_pax)

    services_total = _round2(insurance_total + wifi_total + excursion_total)
    subtotal = _round2(discounted_cruise_fare + services_total)

    # -----------------------------------------------------------------------
    # Step D: Promo & Tax
    # -----------------------------------------------------------------------
    promo_code = None
    promo_discount_amt = Decimal("0.00")

    if promo:
        promo_code = promo["code"]
        discount_type = promo["discount_type"]
        discount_value = Decimal(str(promo["discount_value"]))

        if discount_type == "percent":
            promo_discount_amt = _round2(subtotal * discount_value / Decimal("100"))
        else:  # fixed
            promo_discount_amt = _round2(discount_value)

        # Discount cannot exceed subtotal
        if promo_discount_amt > subtotal:
            promo_discount_amt = subtotal

    net_amount = _round2(subtotal - promo_discount_amt)
    tax_amount = _round2(net_amount * TAX_RATE)
    final_total = _round2(net_amount + tax_amount)

    return {
        "passenger_fares": passenger_fares,
        "cruise_adult_fare_at_booking": adult_fare,
        "cruise_nights_at_booking": nights,
        "raw_cruise_fare": raw_cruise_fare,
        "group_discount_pct": group_discount_pct * Decimal("100"),  # store as percentage value
        "group_discount_amt": group_discount_amt,
        "discounted_cruise_fare": discounted_cruise_fare,
        "insurance_total": insurance_total,
        "wifi_total": wifi_total,
        "excursion_total": excursion_total,
        "services_total": services_total,
        "subtotal": subtotal,
        "promo_code": promo_code,
        "promo_discount_amt": promo_discount_amt,
        "net_amount": net_amount,
        "tax_rate": TAX_RATE,
        "tax_amount": tax_amount,
        "final_total": final_total,
    }
