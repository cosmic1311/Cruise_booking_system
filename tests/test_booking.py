"""
Integration tests for the booking flow and API endpoints.

Uses FastAPI's TestClient for HTTP-level testing with a fresh
in-memory SQLite database for each test session.
"""

import pytest
from decimal import Decimal
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import TestSessionLocal


client = TestClient(app)



# ===========================================================================
# Cruise Endpoints
# ===========================================================================

class TestCruiseEndpoints:

    def test_list_cruises(self):
        """A1: List all 5 seeded cruises."""
        response = client.get("/cruises/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5

    def test_get_cruise_by_id(self):
        """A2: Get Royal Caribbean (ID 1)."""
        response = client.get("/cruises/1")
        assert response.status_code == 200
        data = response.json()
        assert data["cruise_line"] == "Royal Caribbean"
        assert data["ship_name"] == "Wonder of the Seas"
        assert data["capacity"] == 12

    def test_get_nonexistent_cruise(self):
        """A3: 404 for non-existent cruise."""
        response = client.get("/cruises/999")
        assert response.status_code == 404


# ===========================================================================
# Customer Endpoints
# ===========================================================================

class TestCustomerEndpoints:

    def test_create_customer(self):
        """A4: Create a new customer."""
        response = client.post("/customers/", json={
            "name": "Charlie Brown",
            "email": "charlie@example.com",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Charlie Brown"
        assert data["email"] == "charlie@example.com"
        assert "id" in data

    def test_duplicate_email(self):
        """A5: Duplicate email returns 409."""
        response = client.post("/customers/", json={
            "name": "Alice Duplicate",
            "email": "alice@example.com",  # Already seeded
        })
        assert response.status_code == 409

    def test_get_customer(self):
        """A6: Get seeded customer."""
        response = client.get("/customers/1")
        assert response.status_code == 200
        assert response.json()["name"] == "Alice Johnson"

    def test_get_nonexistent_customer(self):
        """A7: 404 for non-existent customer."""
        response = client.get("/customers/999")
        assert response.status_code == 404


# ===========================================================================
# Booking — Happy Paths
# ===========================================================================

class TestBookingHappyPath:

    def test_single_adult_booking(self):
        """B1: Single adult books Royal Caribbean."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "confirmed"
        assert data["passenger_count"] == 1
        assert len(data["passengers"]) == 1
        assert data["passengers"][0]["passenger_type"] == "adult"

        # Verify capacity decreased
        cruise = client.get("/cruises/1").json()
        assert cruise["capacity"] == 11

    def test_family_booking_with_services(self):
        """B2: Family of 4 with all services."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [
                {"name": "Dad", "age": 40},
                {"name": "Mom", "age": 38},
                {"name": "Child", "age": 8},
                {"name": "Teen", "age": 15},
            ],
            "services": {"insurance": True, "wifi": True, "shore_excursion": True},
        })
        assert response.status_code == 201
        data = response.json()
        pb = data["price_breakdown"]
        assert float(pb["insurance_total"]) > 0
        assert float(pb["wifi_total"]) > 0
        assert float(pb["excursion_total"]) > 0

    def test_booking_with_valid_promo(self):
        """B3: Booking with SUMMER10 promo."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [
                {"name": "Alice", "age": 30},
                {"name": "Bob", "age": 35},
            ],
            "promo_code": "SUMMER10",
        })
        assert response.status_code == 201
        data = response.json()
        pb = data["price_breakdown"]
        assert pb["promo_code"] == "SUMMER10"
        assert float(pb["promo_discount_amt"]) > 0

    def test_multiple_bookings_decrement_capacity(self):
        """B4: Multiple bookings correctly decrement capacity."""
        # Book 2 passengers
        client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
            ],
        })
        # Book 3 more
        client.post("/bookings/", json={
            "customer_id": 2,
            "cruise_id": 1,
            "passengers": [
                {"name": "C", "age": 30},
                {"name": "D", "age": 35},
                {"name": "E", "age": 40},
            ],
        })
        # Capacity should be 12 - 2 - 3 = 7
        cruise = client.get("/cruises/1").json()
        assert cruise["capacity"] == 7

    def test_get_booking_with_snapshot(self):
        """A10: Get booking returns full snapshot."""
        # Create booking first
        create_resp = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        booking_id = create_resp.json()["id"]

        response = client.get(f"/bookings/{booking_id}")
        assert response.status_code == 200
        data = response.json()
        assert "price_breakdown" in data
        pb = data["price_breakdown"]
        assert "final_total" in pb
        assert "raw_cruise_fare" in pb
        assert "tax_amount" in pb


# ===========================================================================
# Booking — Validation Failures
# ===========================================================================

class TestBookingValidationFailures:

    def test_no_adults(self):
        """B7: All children, no adult → rejected."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [
                {"name": "Child1", "age": 10},
                {"name": "Child2", "age": 8},
            ],
        })
        assert response.status_code == 400
        assert "adult" in response.json()["detail"].lower()

    def test_single_infant_no_adult(self):
        """B9: Single infant → rejected (no adult)."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Baby", "age": 0}],
        })
        assert response.status_code == 400

    def test_too_many_passengers(self):
        """B6: 7 passengers → rejected at validation."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": f"P{i}", "age": 30} for i in range(7)],
        })
        assert response.status_code == 422  # Pydantic validation

    def test_nonexistent_customer(self):
        """B13: Customer ID doesn't exist."""
        response = client.post("/bookings/", json={
            "customer_id": 999,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        assert response.status_code == 400
        assert "customer" in response.json()["detail"].lower()

    def test_nonexistent_cruise(self):
        """B14: Cruise ID doesn't exist."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 999,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        assert response.status_code == 400
        assert "cruise" in response.json()["detail"].lower()

    def test_nonexistent_booking(self):
        """A11: 404 for non-existent booking."""
        response = client.get("/bookings/999")
        assert response.status_code == 404


# ===========================================================================
# Booking — Capacity Failures
# ===========================================================================

class TestCapacityFailures:

    def test_zero_capacity_cruise(self):
        """B10: MSC Seascape has 0 capacity → instant rejection."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 5,  # MSC Seascape, capacity=0
            "passengers": [{"name": "Alice", "age": 30}],
        })
        assert response.status_code == 400
        assert "capacity" in response.json()["detail"].lower()

    def test_exceed_capacity(self):
        """B11: Sky Princess has 2 capacity, try to book 3."""
        response = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 4,  # Sky Princess, capacity=2
            "passengers": [
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
                {"name": "C", "age": 40},
            ],
        })
        assert response.status_code == 400
        assert "2" in response.json()["detail"]  # mentions available spots

    def test_exhaust_then_book_again(self):
        """B12: Fill capacity then try another booking."""
        # Fill Sky Princess (capacity=2)
        resp1 = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 4,
            "passengers": [
                {"name": "A", "age": 30},
                {"name": "B", "age": 35},
            ],
        })
        assert resp1.status_code == 201

        # Try to book again
        resp2 = client.post("/bookings/", json={
            "customer_id": 2,
            "cruise_id": 4,
            "passengers": [{"name": "C", "age": 30}],
        })
        assert resp2.status_code == 400
        assert "capacity" in resp2.json()["detail"].lower()


# ===========================================================================
# Booking — Snapshot Immutability
# ===========================================================================

class TestSnapshotImmutability:

    def test_snapshot_preserves_original_fare(self):
        """B15: Snapshot stores fare at booking time, unaffected by changes."""
        # Book at current fare
        create_resp = client.post("/bookings/", json={
            "customer_id": 1,
            "cruise_id": 1,
            "passengers": [{"name": "Alice", "age": 30}],
        })
        booking_id = create_resp.json()["id"]
        original_fare = create_resp.json()["price_breakdown"]["cruise_adult_fare_at_booking"]

        # Change cruise fare in DB directly
        db = TestSessionLocal()
        from app.models import Cruise
        cruise = db.query(Cruise).filter(Cruise.id == 1).first()
        cruise.adult_fare = Decimal("9999.00")
        db.commit()
        db.close()

        # Retrieve booking — snapshot should still show original fare
        get_resp = client.get(f"/bookings/{booking_id}")
        snapshot_fare = get_resp.json()["price_breakdown"]["cruise_adult_fare_at_booking"]
        assert snapshot_fare == original_fare
