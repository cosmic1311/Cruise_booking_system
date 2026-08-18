# Unit Test Cases — Cruise Booking System

## Overview
This document defines the comprehensive test matrix covering positive paths, negative paths, boundary conditions, and failure scenarios. Tests are organized by component.

---

## 1. Pricing Engine Tests (`test_pricing.py`)

### 1.1 Passenger Classification

| # | Test Case | Input | Expected Output |
|---|-----------|-------|-----------------|
| P1 | Adult classification | age=18 | type="adult", fare=100% |
| P2 | Adult classification (senior) | age=65 | type="adult", fare=100% |
| P3 | Child 12-17 classification | age=15 | type="child_12_17", fare=75% |
| P4 | Child 12-17 boundary (low) | age=12 | type="child_12_17", fare=75% |
| P5 | Child 12-17 boundary (high) | age=17 | type="child_12_17", fare=75% |
| P6 | Child 5-11 classification | age=8 | type="child_5_11", fare=50% |
| P7 | Child 5-11 boundary (low) | age=5 | type="child_5_11", fare=50% |
| P8 | Child 5-11 boundary (high) | age=11 | type="child_5_11", fare=50% |
| P9 | Infant/toddler classification | age=2 | type="child_0_4", fare=$0 |
| P10 | Infant boundary (low) | age=0 | type="child_0_4", fare=$0 |
| P11 | Infant boundary (high) | age=4 | type="child_0_4", fare=$0 |

### 1.2 Raw Cruise Fare Calculation

| # | Test Case | Passengers | Base Fare | Expected Raw Fare |
|---|-----------|------------|-----------|-------------------|
| F1 | Single adult | 1 adult (30) | $1200 | $1200.00 |
| F2 | Two adults | 2 adults (30, 35) | $1200 | $2400.00 |
| F3 | Adult + infant | adult(30) + child(2) | $1200 | $1200.00 |
| F4 | Adult + child 5-11 | adult(30) + child(8) | $1200 | $1800.00 |
| F5 | Adult + teen | adult(30) + teen(15) | $1200 | $2100.00 |
| F6 | Mixed family of 6 | 2 adults + infant + child(7) + child(10) + teen(15) | $1200 | $4500.00 |

### 1.3 Group Discount

| # | Test Case | Total Pax | Expected Discount % |
|---|-----------|-----------|-------------------|
| G1 | 1 passenger | 1 | 0% |
| G2 | 2 passengers | 2 | 0% |
| G3 | 3 passengers (boundary) | 3 | 5% |
| G4 | 4 passengers | 4 | 5% |
| G5 | 5 passengers (boundary) | 5 | 10% |
| G6 | 6 passengers (max) | 6 | 10% |

### 1.4 Optional Services

| # | Test Case | Services | Pax | Nights | Expected |
|---|-----------|----------|-----|--------|----------|
| S1 | Insurance only | insurance=True | 2 | 7 | $160.00 |
| S2 | Wi-Fi only | wifi=True | 2 | 7 | $210.00 |
| S3 | Excursion only | excursion=True | 2 | 7 | $240.00 |
| S4 | All services | all=True | 2 | 7 | $610.00 |
| S5 | No services | all=False | 2 | 7 | $0.00 |
| S6 | Wi-Fi scaling (10 nights) | wifi=True | 1 | 10 | $150.00 |

### 1.5 Promo Application

| # | Test Case | Promo | Subtotal | Expected Discount |
|---|-----------|-------|----------|-------------------|
| PR1 | 10% percentage promo | SUMMER10 | $2000 | $200.00 |
| PR2 | $150 fixed promo | FIRST150 | $3000 | $150.00 |
| PR3 | 25% percentage promo | CREW25 | $1000 | $250.00 |
| PR4 | Discount exceeds subtotal | fixed=$5000 | $100 | $100.00 (capped) |
| PR5 | Zero subtotal with promo | percent=10% | $0 | $0.00 |

### 1.6 Tax Calculation

| # | Test Case | Net Amount | Expected Tax | Expected Total |
|---|-----------|------------|-------------|----------------|
| T1 | Standard tax | $1000.00 | $120.00 | $1120.00 |
| T2 | Zero net (free cruise) | $0.00 | $0.00 | $0.00 |
| T3 | Rounding precision | $999.99 | $120.00 | $1119.99 |

### 1.7 End-to-End Pricing

| # | Test Case | Description | Expected Final Total |
|---|-----------|-------------|---------------------|
| E1 | Simple adult booking | 1 adult, Royal Caribbean, no services, no promo | $1344.00 |
| E2 | Family with services | 2 adults + child(8), Celebrity Beyond, all services, no promo | $5960.16 |
| E3 | Max group with promo | 6 adults, Norwegian Prima, CREW25 | $5727.12 (after 10% group + 25% promo) |

---

## 2. Booking Service Tests (`test_booking.py`)

### 2.1 Happy Path

| # | Test Case | Expected Result |
|---|-----------|----------------|
| B1 | Single adult, valid cruise | Booking confirmed, capacity decremented by 1 |
| B2 | Family of 4, with services | Booking confirmed, snapshot contains all services |
| B3 | Booking with valid promo | Promo applied, redemption recorded |
| B4 | Multiple bookings same cruise | Each booking decrements capacity correctly |

### 2.2 Passenger Validation Failures

| # | Test Case | Expected Error |
|---|-----------|---------------|
| B5 | Zero passengers | "At least 1 passenger required" |
| B6 | 7 passengers | "Maximum 6 passengers per booking" |
| B7 | All children, no adult | "At least 1 adult (age >= 18) required" |
| B8 | Negative age | "Invalid age" |
| B9 | Single infant (age 0) | "At least 1 adult required" |

### 2.3 Capacity Failures

| # | Test Case | Expected Error |
|---|-----------|---------------|
| B10 | Book zero-capacity cruise (MSC Seascape) | "no available capacity" |
| B11 | Book 3 pax when only 2 remain (Sky Princess) | "only 2 spots available" |
| B12 | Exhaust capacity then book again | "no available capacity" |

### 2.4 Entity Validation

| # | Test Case | Expected Error |
|---|-----------|---------------|
| B13 | Non-existent customer ID | "Customer not found" |
| B14 | Non-existent cruise ID | "Cruise not found" |

### 2.5 Snapshot Immutability

| # | Test Case | Expected Result |
|---|-----------|----------------|
| B15 | Book, then change cruise fare, then GET booking | Snapshot shows original fare |
| B16 | Verify all snapshot fields match pricing engine output | Field-by-field comparison |

---

## 3. Promotion Tests (`test_promos.py`)

### 3.1 Valid Promo Usage

| # | Test Case | Expected Result |
|---|-----------|----------------|
| PM1 | SUMMER10 with $1500 subtotal | 10% discount = $150.00 |
| PM2 | FIRST150 with $2500 subtotal | $150.00 fixed discount |
| PM3 | CREW25 with $500 subtotal | 25% discount = $125.00 |

### 3.2 Promo Rejection Scenarios

| # | Test Case | Promo | Expected Error |
|---|-----------|-------|---------------|
| PM4 | Non-existent code | "FAKE123" | "does not exist" |
| PM5 | Expired promo | WINTER5 (expired Mar 2025) | "has expired" |
| PM6 | Below minimum spend | SUMMER10 with $500 subtotal | "requires minimum spend of $1000" |
| PM7 | Below minimum spend | FIRST150 with $1500 subtotal | "requires minimum spend of $2000" |
| PM8 | Global cap exhausted | CREW25 after 3 uses | "reached maximum number of uses" |
| PM9 | Per-customer cap exhausted | SUMMER10 used twice by same customer | "already used...maximum number of times" |

### 3.3 Promo Edge Cases

| # | Test Case | Expected Result |
|---|-----------|----------------|
| PM10 | Case insensitive code | "summer10" works same as "SUMMER10" |
| PM11 | Promo on exact valid_from date | Accepted |
| PM12 | Promo on exact valid_to date | Accepted |
| PM13 | Promo one day after valid_to | Rejected |
| PM14 | Promo one day before valid_from | Rejected |

---

## 4. API Endpoint Tests

### 4.1 Cruise Endpoints

| # | Test Case | Method | Path | Expected |
|---|-----------|--------|------|----------|
| A1 | List all cruises | GET | /cruises | 200, 5 cruises |
| A2 | Get specific cruise | GET | /cruises/1 | 200, Royal Caribbean |
| A3 | Get non-existent cruise | GET | /cruises/999 | 404 |

### 4.2 Customer Endpoints

| # | Test Case | Method | Path | Expected |
|---|-----------|--------|------|----------|
| A4 | Create customer | POST | /customers | 201, returns ID |
| A5 | Duplicate email | POST | /customers | 409 Conflict |
| A6 | Get customer | GET | /customers/1 | 200 |
| A7 | Get non-existent customer | GET | /customers/999 | 404 |

### 4.3 Booking Endpoints

| # | Test Case | Method | Path | Expected |
|---|-----------|--------|------|----------|
| A8 | Create valid booking | POST | /bookings | 201, full snapshot |
| A9 | Invalid booking (no adults) | POST | /bookings | 400, error message |
| A10 | Get booking with snapshot | GET | /bookings/1 | 200, full breakdown |
| A11 | Get non-existent booking | GET | /bookings/999 | 404 |

---

## 5. Concurrency & Race Condition Tests

| # | Test Case | Expected Result |
|---|-----------|----------------|
| C1 | Two simultaneous bookings, 1 spot left | Exactly one succeeds, one fails |
| C2 | 10 concurrent bookings, 5 spots left | Exactly 5 succeed, 5 fail |
| C3 | Capacity never goes negative | Post-condition: capacity >= 0 always |

---

## 6. Test Execution

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_pricing.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=term-missing
```
