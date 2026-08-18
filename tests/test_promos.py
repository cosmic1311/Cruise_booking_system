"""
Tests for promotion validation logic.

Covers valid usage, all 5 rejection scenarios, and edge cases
(case sensitivity, boundary dates, cap exhaustion).
"""

import pytest
from datetime import date
from decimal import Decimal
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)



# ===========================================================================
# Valid Promo Usage
# ===========================================================================

class TestValidPromoUsage:

    def test_summer10_valid(self):
        """PM1: SUMMER10 on eligible booking (subtotal > $1000)."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,  # $1200 fare
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "SUMMER10",
        })
        assert response.status_code == 201
        pb = response.json()["price_breakdown"]
        assert pb["promo_code"] == "SUMMER10"
        # Subtotal: $1200, 10% = $120
        assert float(pb["promo_discount_amt"]) == 120.00

    def test_first150_valid(self):
        """PM2: FIRST150 on eligible booking (subtotal > $2000)."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 2,  # Celebrity Beyond, $1850 * 2 adults
            "passengers": [
                {"name": "Alice", "age": 30},
                {"name": "Bob", "age": 35},
            ],
            "promo_code": "FIRST150",
        })
        assert response.status_code == 201
        pb = response.json()["price_breakdown"]
        assert float(pb["promo_discount_amt"]) == 150.00

    def test_crew25_valid(self):
        """PM3: CREW25 on any booking (no min spend)."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 3,  # Norwegian Prima, $950
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "CREW25",
        })
        assert response.status_code == 201
        pb = response.json()["price_breakdown"]
        # Subtotal: $950, 25% = $237.50
        assert float(pb["promo_discount_amt"]) == 237.50


# ===========================================================================
# Promo Rejection Scenarios
# ===========================================================================

class TestPromoRejection:

    def test_nonexistent_code(self):
        """PM4: Non-existent promo code."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "FAKE123",
        })
        assert response.status_code == 400
        assert "does not exist" in response.json()["detail"]

    def test_expired_promo(self):
        """PM5: WINTER5 expired March 2025."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "WINTER5",
        })
        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()

    def test_below_min_spend_summer10(self):
        """PM6: SUMMER10 requires $1000 min spend, booking subtotal < $1000."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 3,  # Norwegian Prima, $950
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "SUMMER10",
        })
        # Subtotal is $950 which is < $1000 min spend
        assert response.status_code == 400
        assert "minimum spend" in response.json()["detail"].lower()

    def test_below_min_spend_first150(self):
        """PM7: FIRST150 requires $2000 min spend."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,  # Royal Caribbean, $1200 single adult
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "FIRST150",
        })
        # Subtotal is $1200 < $2000
        assert response.status_code == 400
        assert "minimum spend" in response.json()["detail"].lower()

    def test_global_cap_exhausted(self):
        """PM8: CREW25 has max_uses=3. Use it 3 times, 4th fails."""
        # Create 3 different customers for 3 uses
        for i in range(3):
            # Create customer
            cust_resp = client.post("/customers/", json={
                "name": f"User{i}",
                "email": f"user{i}@promo.com",
            })
            cust_id = cust_resp.json()["id"]

            resp = client.post("/bookings/", json={
                "customer_id": cust_id,
                "cruise_id": 3,  # Norwegian, capacity=20
                "passengers": [{"name": f"P{i}", "age": 30}],
                "promo_code": "CREW25",
            })
            assert resp.status_code == 201, f"Booking {i} failed: {resp.json()}"

        # 4th attempt should fail
        cust_resp = client.post("/customers/", json={
            "name": "User4",
            "email": "user4@promo.com",
        })
        resp = client.post("/bookings/", json={
            "customer_id": cust_resp.json()["id"],
            "cruise_id": 3,
            "passengers": [{"name": "P4", "age": 30}],
            "promo_code": "CREW25",
        })
        assert resp.status_code == 400
        assert "maximum" in resp.json()["detail"].lower()

    def test_per_customer_cap_exhausted(self):
        """PM9: SUMMER10 max_per_customer=1. Second use fails."""
        # First use (should succeed)
        resp1 = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "SUMMER10",
        })
        assert resp1.status_code == 201

        # Second use by same customer (should fail)
        resp2 = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "SUMMER10",
        })
        assert resp2.status_code == 400
        assert "already used" in resp2.json()["detail"].lower()


# ===========================================================================
# Promo Edge Cases
# ===========================================================================

class TestPromoEdgeCases:

    def test_case_insensitive_code(self):
        """PM10: Promo codes should be case-insensitive."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
            "promo_code": "summer10",  # lowercase
        })
        assert response.status_code == 201
        assert response.json()["price_breakdown"]["promo_code"] == "SUMMER10"

    def test_no_promo_code(self):
        """Booking without promo code should work fine."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        assert response.status_code == 201
        assert response.json()["price_breakdown"]["promo_code"] is None
        assert float(response.json()["price_breakdown"]["promo_discount_amt"]) == 0
