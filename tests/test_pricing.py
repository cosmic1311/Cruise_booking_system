"""
Unit tests for the pricing calculation engine.

Tests cover:
    - Passenger classification (all age tiers and boundaries)
    - Raw cruise fare calculation
    - Group discount tiers
    - Optional services pricing
    - Promo application and capping
    - Tax calculation
    - End-to-end pricing scenarios
"""

from decimal import Decimal

import pytest

from app.pricing import (
    classify_passenger,
    get_group_discount_pct,
    calculate_price,
    PassengerFare,
)


# ===========================================================================
# Passenger Classification
# ===========================================================================

class TestPassengerClassification:
    """Tests for classify_passenger function."""

    def test_adult_age_18(self):
        """P1: Boundary — exactly 18 is an adult."""
        pf = classify_passenger("John", 18, Decimal("1200"))
        assert pf.passenger_type == "adult"
        assert pf.fare_percentage == Decimal("100.00")
        assert pf.fare_amount == Decimal("1200.00")

    def test_adult_senior(self):
        """P2: Senior adult."""
        pf = classify_passenger("Mary", 65, Decimal("1200"))
        assert pf.passenger_type == "adult"
        assert pf.fare_amount == Decimal("1200.00")

    def test_child_12_17_mid(self):
        """P3: Teen mid-range."""
        pf = classify_passenger("Teen", 15, Decimal("1200"))
        assert pf.passenger_type == "child_12_17"
        assert pf.fare_percentage == Decimal("75.00")
        assert pf.fare_amount == Decimal("900.00")

    def test_child_12_17_boundary_low(self):
        """P4: Boundary — exactly 12."""
        pf = classify_passenger("Kid", 12, Decimal("1200"))
        assert pf.passenger_type == "child_12_17"
        assert pf.fare_amount == Decimal("900.00")

    def test_child_12_17_boundary_high(self):
        """P5: Boundary — exactly 17."""
        pf = classify_passenger("Kid", 17, Decimal("1200"))
        assert pf.passenger_type == "child_12_17"
        assert pf.fare_amount == Decimal("900.00")

    def test_child_5_11_mid(self):
        """P6: Young child mid-range."""
        pf = classify_passenger("Kid", 8, Decimal("1200"))
        assert pf.passenger_type == "child_5_11"
        assert pf.fare_percentage == Decimal("50.00")
        assert pf.fare_amount == Decimal("600.00")

    def test_child_5_11_boundary_low(self):
        """P7: Boundary — exactly 5."""
        pf = classify_passenger("Kid", 5, Decimal("1200"))
        assert pf.passenger_type == "child_5_11"
        assert pf.fare_amount == Decimal("600.00")

    def test_child_5_11_boundary_high(self):
        """P8: Boundary — exactly 11."""
        pf = classify_passenger("Kid", 11, Decimal("1200"))
        assert pf.passenger_type == "child_5_11"
        assert pf.fare_amount == Decimal("600.00")

    def test_infant_mid(self):
        """P9: Infant mid-range."""
        pf = classify_passenger("Baby", 2, Decimal("1200"))
        assert pf.passenger_type == "child_0_4"
        assert pf.fare_percentage == Decimal("0.00")
        assert pf.fare_amount == Decimal("0.00")

    def test_infant_boundary_low(self):
        """P10: Boundary — age 0."""
        pf = classify_passenger("Newborn", 0, Decimal("1200"))
        assert pf.passenger_type == "child_0_4"
        assert pf.fare_amount == Decimal("0.00")

    def test_infant_boundary_high(self):
        """P11: Boundary — exactly 4."""
        pf = classify_passenger("Toddler", 4, Decimal("1200"))
        assert pf.passenger_type == "child_0_4"
        assert pf.fare_amount == Decimal("0.00")


# ===========================================================================
# Group Discount
# ===========================================================================

class TestGroupDiscount:
    """Tests for get_group_discount_pct function."""

    def test_1_pax_no_discount(self):
        """G1: 1 passenger → 0%."""
        assert get_group_discount_pct(1) == Decimal("0.00")

    def test_2_pax_no_discount(self):
        """G2: 2 passengers → 0%."""
        assert get_group_discount_pct(2) == Decimal("0.00")

    def test_3_pax_5_percent(self):
        """G3: 3 passengers → 5%."""
        assert get_group_discount_pct(3) == Decimal("0.05")

    def test_4_pax_5_percent(self):
        """G4: 4 passengers → 5%."""
        assert get_group_discount_pct(4) == Decimal("0.05")

    def test_5_pax_10_percent(self):
        """G5: 5 passengers → 10%."""
        assert get_group_discount_pct(5) == Decimal("0.10")

    def test_6_pax_10_percent(self):
        """G6: 6 passengers → 10%."""
        assert get_group_discount_pct(6) == Decimal("0.10")


# ===========================================================================
# Full Price Calculation
# ===========================================================================

class TestCalculatePrice:
    """Tests for calculate_price end-to-end function."""

    def test_single_adult_no_extras(self):
        """E1: 1 adult, $1200 fare, 7 nights, no services, no promo."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[{"name": "Alice", "age": 30}],
            services={},
        )
        # Raw fare: $1200, Group: 0%, Services: $0
        # Subtotal: $1200, Tax: $144, Total: $1344
        assert result["raw_cruise_fare"] == Decimal("1200.00")
        assert result["group_discount_amt"] == Decimal("0.00")
        assert result["subtotal"] == Decimal("1200.00")
        assert result["tax_amount"] == Decimal("144.00")
        assert result["final_total"] == Decimal("1344.00")

    def test_adult_with_infant(self):
        """F3: Adult + infant, infant is free."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "Alice", "age": 30},
                {"name": "Baby", "age": 2},
            ],
            services={},
        )
        # Raw: $1200 + $0 = $1200, Group: 0% (2 pax), Total: $1344
        assert result["raw_cruise_fare"] == Decimal("1200.00")
        assert result["group_discount_pct"] == Decimal("0.00")
        assert result["final_total"] == Decimal("1344.00")

    def test_adult_with_child_5_11(self):
        """F4: Adult + child(8), child pays 50%."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "Alice", "age": 30},
                {"name": "Kid", "age": 8},
            ],
            services={},
        )
        # Raw: $1200 + $600 = $1800, Group: 0%, Tax: $216, Total: $2016
        assert result["raw_cruise_fare"] == Decimal("1800.00")
        assert result["final_total"] == Decimal("2016.00")

    def test_adult_with_teen(self):
        """F5: Adult + teen(15), teen pays 75%."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "Alice", "age": 30},
                {"name": "Teen", "age": 15},
            ],
            services={},
        )
        # Raw: $1200 + $900 = $2100, Group: 0%, Tax: $252, Total: $2352
        assert result["raw_cruise_fare"] == Decimal("2100.00")
        assert result["final_total"] == Decimal("2352.00")

    def test_group_discount_3_pax(self):
        """3 adults → 5% group discount on raw fare."""
        result = calculate_price(
            adult_fare=Decimal("1000"),
            nights=5,
            passengers=[
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
                {"name": "C", "age": 40},
            ],
            services={},
        )
        # Raw: $3000, Group: 5% = $150, Discounted: $2850
        # Tax: $342, Total: $3192
        assert result["raw_cruise_fare"] == Decimal("3000.00")
        assert result["group_discount_pct"] == Decimal("5.00")
        assert result["group_discount_amt"] == Decimal("150.00")
        assert result["discounted_cruise_fare"] == Decimal("2850.00")
        assert result["final_total"] == Decimal("3192.00")

    def test_group_discount_6_pax(self):
        """6 adults → 10% group discount."""
        result = calculate_price(
            adult_fare=Decimal("1000"),
            nights=5,
            passengers=[{"name": f"P{i}", "age": 30} for i in range(6)],
            services={},
        )
        # Raw: $6000, Group: 10% = $600, Discounted: $5400
        # Tax: $648, Total: $6048
        assert result["raw_cruise_fare"] == Decimal("6000.00")
        assert result["group_discount_pct"] == Decimal("10.00")
        assert result["group_discount_amt"] == Decimal("600.00")
        assert result["discounted_cruise_fare"] == Decimal("5400.00")
        assert result["final_total"] == Decimal("6048.00")

    def test_all_services(self):
        """S4: All services for 2 pax, 7 nights."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
            ],
            services={"insurance": True, "wifi": True, "shore_excursion": True},
        )
        # Insurance: $80 * 2 = $160
        # Wi-Fi: $15 * 2 * 7 = $210
        # Excursion: $120 * 2 = $240
        # Services: $610
        assert result["insurance_total"] == Decimal("160.00")
        assert result["wifi_total"] == Decimal("210.00")
        assert result["excursion_total"] == Decimal("240.00")
        assert result["services_total"] == Decimal("610.00")

    def test_no_services(self):
        """S5: No services selected."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[{"name": "A", "age": 30}],
            services={},
        )
        assert result["services_total"] == Decimal("0.00")

    def test_promo_percentage(self):
        """PR1: 10% promo on subtotal."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
            ],
            services={},
            promo={"code": "SUMMER10", "discount_type": "percent", "discount_value": Decimal("10")},
        )
        # Subtotal: $2400, Promo: 10% = $240
        # Net: $2160, Tax: $259.20, Total: $2419.20
        assert result["promo_discount_amt"] == Decimal("240.00")
        assert result["net_amount"] == Decimal("2160.00")
        assert result["final_total"] == Decimal("2419.20")

    def test_promo_fixed(self):
        """PR2: $150 fixed promo."""
        result = calculate_price(
            adult_fare=Decimal("1500"),
            nights=7,
            passengers=[
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
            ],
            services={},
            promo={"code": "FIRST150", "discount_type": "fixed", "discount_value": Decimal("150")},
        )
        # Subtotal: $3000, Promo: $150
        # Net: $2850, Tax: $342, Total: $3192
        assert result["promo_discount_amt"] == Decimal("150.00")
        assert result["net_amount"] == Decimal("2850.00")
        assert result["final_total"] == Decimal("3192.00")

    def test_promo_capped_at_subtotal(self):
        """PR4: Fixed discount exceeding subtotal is capped."""
        result = calculate_price(
            adult_fare=Decimal("50"),
            nights=3,
            passengers=[{"name": "A", "age": 30}],
            services={},
            promo={"code": "BIG", "discount_type": "fixed", "discount_value": Decimal("5000")},
        )
        # Subtotal: $50, Promo capped at $50
        # Net: $0, Tax: $0, Total: $0
        assert result["promo_discount_amt"] == Decimal("50.00")
        assert result["net_amount"] == Decimal("0.00")
        assert result["final_total"] == Decimal("0.00")

    def test_tax_calculation(self):
        """T1: Verify 12% tax on net amount."""
        result = calculate_price(
            adult_fare=Decimal("1000"),
            nights=5,
            passengers=[{"name": "A", "age": 30}],
            services={},
        )
        assert result["tax_rate"] == Decimal("0.12")
        assert result["tax_amount"] == Decimal("120.00")
        assert result["final_total"] == Decimal("1120.00")

    def test_mixed_family_of_6(self):
        """F6: 2 adults + infant + child(7) + child(10) + teen(15)."""
        result = calculate_price(
            adult_fare=Decimal("1200"),
            nights=7,
            passengers=[
                {"name": "Dad", "age": 40},
                {"name": "Mom", "age": 38},
                {"name": "Baby", "age": 1},
                {"name": "Child1", "age": 7},
                {"name": "Child2", "age": 10},
                {"name": "Teen", "age": 15},
            ],
            services={},
        )
        # Fares: 1200 + 1200 + 0 + 600 + 600 + 900 = $4500
        # Group (6 pax): 10% = $450
        # Discounted: $4050
        # Tax: $486, Total: $4536
        assert result["raw_cruise_fare"] == Decimal("4500.00")
        assert result["group_discount_pct"] == Decimal("10.00")
        assert result["group_discount_amt"] == Decimal("450.00")
        assert result["discounted_cruise_fare"] == Decimal("4050.00")
        assert result["tax_amount"] == Decimal("486.00")
        assert result["final_total"] == Decimal("4536.00")
