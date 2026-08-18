"""
Seed data loader.

Idempotently seeds the database with the 5 cruises and 4 promotions
specified in the requirements. Also creates 2 sample customers for testing.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Cruise, Promotion, Customer


def seed_database(db: Session) -> None:
    """Insert seed data if tables are empty."""

    # -----------------------------------------------------------------------
    # Cruises
    # -----------------------------------------------------------------------
    if db.query(Cruise).count() == 0:
        cruises = [
            Cruise(
                cruise_line="Royal Caribbean",
                ship_name="Wonder of the Seas",
                destination="Caribbean",
                nights=7,
                adult_fare=Decimal("1200.00"),
                capacity=12,
            ),
            Cruise(
                cruise_line="Celebrity Cruises",
                ship_name="Celebrity Beyond",
                destination="Mediterranean",
                nights=10,
                adult_fare=Decimal("1850.00"),
                capacity=4,
            ),
            Cruise(
                cruise_line="Norwegian Cruise Line",
                ship_name="Norwegian Prima",
                destination="Alaska",
                nights=5,
                adult_fare=Decimal("950.00"),
                capacity=20,
            ),
            Cruise(
                cruise_line="Princess Cruises",
                ship_name="Sky Princess",
                destination="Northern Europe",
                nights=12,
                adult_fare=Decimal("2100.00"),
                capacity=2,
            ),
            Cruise(
                cruise_line="MSC Cruises",
                ship_name="MSC Seascape",
                destination="Bahamas",
                nights=4,
                adult_fare=Decimal("700.00"),
                capacity=0,   # Zero capacity — bookings should fail
            ),
        ]
        db.add_all(cruises)
        print("[OK] Seeded 5 cruises")

    # -----------------------------------------------------------------------
    # Promotions
    # -----------------------------------------------------------------------
    if db.query(Promotion).count() == 0:
        promotions = [
            Promotion(
                code="SUMMER10",
                discount_type="percent",
                discount_value=Decimal("10.00"),
                valid_from=date(2026, 6, 1),
                valid_to=date(2026, 8, 31),
                max_uses=100,
                max_per_customer=1,
                min_spend=Decimal("1000.00"),
            ),
            Promotion(
                code="FIRST150",
                discount_type="fixed",
                discount_value=Decimal("150.00"),
                valid_from=date(2026, 1, 1),
                valid_to=date(2026, 12, 31),
                max_uses=500,
                max_per_customer=1,
                min_spend=Decimal("2000.00"),
            ),
            Promotion(
                code="CREW25",
                discount_type="percent",
                discount_value=Decimal("25.00"),
                valid_from=date(2026, 1, 1),
                valid_to=date(2026, 12, 31),
                max_uses=3,
                max_per_customer=3,
                min_spend=None,
            ),
            Promotion(
                code="WINTER5",
                discount_type="percent",
                discount_value=Decimal("5.00"),
                valid_from=date(2025, 1, 1),
                valid_to=date(2025, 3, 31),
                max_uses=1000,
                max_per_customer=5,
                min_spend=None,
            ),
        ]
        db.add_all(promotions)
        print("[OK] Seeded 4 promotions")

    # -----------------------------------------------------------------------
    # Sample Customers (for testing convenience)
    # -----------------------------------------------------------------------
    if db.query(Customer).count() == 0:
        customers = [
            Customer(name="Alice Johnson", email="alice@example.com"),
            Customer(name="Bob Smith", email="bob@example.com"),
        ]
        db.add_all(customers)
        print("[OK] Seeded 2 sample customers")

    db.commit()
