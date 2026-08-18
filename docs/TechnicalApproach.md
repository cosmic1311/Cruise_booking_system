# Technical Approach — Cruise Booking System

## 1. Architecture Overview

```
┌──────────────────────────────────────────────────────┐
│                   FastAPI Application                 │
├───────────┬──────────────┬───────────────────────────┤
│  Routers  │   Services   │     Pricing Engine        │
│ (cruises) │  (booking)   │   (pure functions)        │
│ (bookings)│  (promo)     │   (Decimal arithmetic)    │
│ (customer)│              │   (zero DB deps)           │
├───────────┴──────────────┴───────────────────────────┤
│              Pydantic Schemas (validation)            │
├──────────────────────────────────────────────────────┤
│            SQLAlchemy ORM (models + sessions)         │
├──────────────────────────────────────────────────────┤
│             SQLite (WAL mode, BEGIN IMMEDIATE)        │
└──────────────────────────────────────────────────────┘
```

### Layer Responsibilities
| Layer | Responsibility |
|-------|---------------|
| **Routers** | HTTP concerns: request parsing, response serialization, status codes |
| **Services** | Business logic orchestration, transaction management, validation |
| **Pricing Engine** | Pure calculation — no I/O, no DB, fully testable in isolation |
| **Schemas** | Input validation (Pydantic) and response formatting |
| **Models** | ORM mapping, relationships, DB-level constraints |
| **Database** | Persistence, connection pooling, pragma configuration |

---

## 2. Data Model

```
┌─────────────┐     ┌──────────────┐     ┌──────────────────┐
│  customers   │     │   cruises     │     │   promotions      │
├─────────────┤     ├──────────────┤     ├──────────────────┤
│ id (PK)     │     │ id (PK)      │     │ id (PK)          │
│ name        │     │ cruise_line  │     │ code (UNIQUE)    │
│ email (UQ)  │     │ ship_name    │     │ discount_type    │
│ created_at  │     │ destination  │     │ discount_value   │
└──────┬──────┘     │ nights       │     │ valid_from/to    │
       │            │ adult_fare   │     │ max_uses         │
       │            │ capacity     │     │ max_per_customer │
       │            └──────┬───────┘     │ min_spend        │
       │                   │             └────────┬─────────┘
       │                   │                      │
       ▼                   ▼                      │
┌──────────────────────────────────┐              │
│           bookings               │              │
├──────────────────────────────────┤              │
│ id (PK)                         │              │
│ customer_id (FK → customers)    │              │
│ cruise_id (FK → cruises)        │              │
│ promo_id (FK → promotions, NULL)│              │
│ passenger_count                 │              │
│ status                          │              │
│ booking_date                    │              │
└──┬─────────────┬────────────────┘              │
   │             │                                │
   ▼             ▼                                ▼
┌────────────┐ ┌───────────────────┐ ┌─────────────────────┐
│ booking_   │ │ booking_          │ │ promo_              │
│ passengers │ │ snapshots         │ │ redemptions         │
├────────────┤ ├───────────────────┤ ├─────────────────────┤
│ id (PK)    │ │ id (PK)           │ │ id (PK)             │
│ booking_id │ │ booking_id (UQ)   │ │ promo_id (FK)       │
│ name       │ │ adult_fare_at_bkg │ │ customer_id (FK)    │
│ age        │ │ nights_at_booking │ │ booking_id (FK, UQ) │
│ pax_type   │ │ raw_cruise_fare   │ │ redeemed_at         │
│ fare_pct   │ │ group_disc_pct    │ └─────────────────────┘
│ fare_amt   │ │ group_disc_amt    │
└────────────┘ │ disc_cruise_fare  │
               │ insurance_total   │
               │ wifi_total        │
               │ excursion_total   │
               │ services_total    │
               │ subtotal          │
               │ promo_code        │
               │ promo_disc_amt    │
               │ net_amount        │
               │ tax_rate          │
               │ tax_amount        │
               │ final_total       │
               └───────────────────┘
```

### Key Design Decisions

#### Immutable Financial Snapshot
The `booking_snapshots` table stores **every intermediate value** from the pricing calculation, not just the final total. This means:
- Changing `cruises.adult_fare` has **zero effect** on past bookings
- Every snapshot is **self-contained** and reconstructible
- Audit/compliance can verify: `final_total = net_amount + tax_amount`

#### Per-Passenger Fare Records
The `booking_passengers` table stores each passenger's:
- Age classification (adult, child_0_4, child_5_11, child_12_17)
- Fare percentage applied
- Actual dollar amount charged

This enables per-passenger auditing and future refund calculations.

---

## 3. Atomic Capacity Management

### The Problem
Two users booking the last 2 spots simultaneously could both succeed if reads and writes aren't serialized.

### The Solution (SQLite)
```python
# 1. BEGIN IMMEDIATE acquires a reserved lock immediately
db.execute(text("BEGIN IMMEDIATE"))

# 2. Re-read capacity under lock
cruise = db.query(Cruise).filter(Cruise.id == cruise_id).first()
db.refresh(cruise)

# 3. Check + decrement atomically
if cruise.capacity < total_pax:
    db.rollback()
    raise BookingError("Insufficient capacity")

cruise.capacity -= total_pax

# 4. All inserts happen in the same transaction
db.add(booking)
db.add(snapshot)
db.commit()
```

### PostgreSQL Migration Path
Replace `BEGIN IMMEDIATE` with `SELECT ... FOR UPDATE`:
```python
cruise = db.query(Cruise).filter(Cruise.id == cruise_id).with_for_update().first()
```
No other changes needed — the service layer is database-agnostic above the lock acquisition.

---

## 4. Pricing Engine Design

The pricing module (`pricing.py`) is a **pure function** with:
- **Zero database dependencies** — takes primitives, returns a dict
- **Decimal arithmetic** throughout — no floating-point errors
- **Deterministic output** — same inputs always produce same outputs
- **Independently testable** — no mocking needed

This separation means:
1. Pricing logic can be unit tested without a database
2. The engine can be reused in batch pricing, quote previews, etc.
3. Future pricing changes are isolated to one module

---

## 5. Future Scaling Considerations

### Short-term (Production-Ready)
| Improvement | Effort | Impact |
|-------------|--------|--------|
| PostgreSQL migration | Low | Row-level locking, concurrent writes |
| Redis caching for cruise listings | Low | Reduce DB reads for catalog |
| Idempotency keys | Medium | Prevent duplicate bookings on retries |
| Rate limiting | Low | Protect against API abuse |

### Medium-term (Growth)
| Improvement | Effort | Impact |
|-------------|--------|--------|
| Event sourcing | High | Full audit trail, temporal queries |
| CQRS (Command/Query separation) | Medium | Separate read/write scaling |
| Microservice extraction | High | Independent scaling of booking vs. pricing |
| Message queue for booking confirmations | Medium | Async email/SMS notifications |

### Long-term (Enterprise)
| Improvement | Effort | Impact |
|-------------|--------|--------|
| Multi-region deployment | High | Geographic redundancy |
| Dynamic pricing engine | High | Demand-based fare adjustment |
| Cabin/room inventory management | High | Realistic cruise operations |
| Multi-currency + tax jurisdiction engine | High | International operations |

---

## 6. Technology Justification

| Choice | Rationale |
|--------|-----------|
| **FastAPI** | Async-ready, automatic OpenAPI docs, Pydantic integration, high performance |
| **SQLAlchemy 2.0** | Mature ORM, type-safe queries, excellent migration support (Alembic) |
| **SQLite** | Zero-config for assessment, WAL mode for concurrent reads, easily swappable |
| **Pydantic** | Runtime type validation, automatic serialization, excellent error messages |
| **Decimal** | Financial-grade precision, avoids floating-point rounding issues |
| **Pure pricing engine** | Testability, reusability, single responsibility principle |
