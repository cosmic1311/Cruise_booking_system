"""
Promotion validation service.

Performs 5 sequential checks:
    1. Code exists
    2. Date validity (current date within valid_from — valid_to)
    3. Global usage cap (total redemptions < max_uses)
    4. Per-customer usage cap (customer redemptions < max_per_customer)
    5. Minimum spend requirement (subtotal >= min_spend)
"""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Promotion, PromoRedemption


class PromoValidationError(Exception):
    """Raised when a promo code fails validation."""
    pass


def validate_promo(
    db: Session,
    promo_code: str,
    customer_id: int,
    subtotal: Decimal,
) -> Promotion:
    """
    Validate a promo code against all business rules.

    Args:
        db: Active database session
        promo_code: The promo code string to validate
        customer_id: The customer attempting to use the promo
        subtotal: The subtotal BEFORE promo is applied (for min_spend check)

    Returns:
        The validated Promotion ORM object

    Raises:
        PromoValidationError: If any validation check fails
    """
    # 1. Code exists
    promo = db.query(Promotion).filter(
        func.upper(Promotion.code) == promo_code.upper()
    ).first()

    if not promo:
        raise PromoValidationError(f"Promo code '{promo_code}' does not exist.")

    # 2. Date validity
    today = date.today()
    if today < promo.valid_from:
        raise PromoValidationError(
            f"Promo code '{promo_code}' is not yet active. "
            f"Valid from {promo.valid_from}."
        )
    if today > promo.valid_to:
        raise PromoValidationError(
            f"Promo code '{promo_code}' has expired. "
            f"Was valid until {promo.valid_to}."
        )

    # 3. Global usage cap
    total_uses = db.query(func.count(PromoRedemption.id)).filter(
        PromoRedemption.promo_id == promo.id
    ).scalar()

    if total_uses >= promo.max_uses:
        raise PromoValidationError(
            f"Promo code '{promo_code}' has reached its maximum number of uses "
            f"({promo.max_uses})."
        )

    # 4. Per-customer usage cap
    customer_uses = db.query(func.count(PromoRedemption.id)).filter(
        PromoRedemption.promo_id == promo.id,
        PromoRedemption.customer_id == customer_id,
    ).scalar()

    if customer_uses >= promo.max_per_customer:
        raise PromoValidationError(
            f"Customer has already used promo code '{promo_code}' the maximum "
            f"number of times ({promo.max_per_customer})."
        )

    # 5. Minimum spend requirement
    if promo.min_spend is not None:
        min_spend = Decimal(str(promo.min_spend))
        if subtotal < min_spend:
            raise PromoValidationError(
                f"Promo code '{promo_code}' requires a minimum spend of "
                f"${min_spend:.2f}. Current subtotal is ${subtotal:.2f}."
            )

    return promo
