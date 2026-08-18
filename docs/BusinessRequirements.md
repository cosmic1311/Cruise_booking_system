# Business Requirements — Cruise Booking System

## 1. Overview

This document captures the business requirements, assumptions, and identified gaps for the Cruise Booking System. The system enables customers to search for cruises, book passages with multiple passengers, apply promotional discounts, and receive immutable financial records of their bookings.

---

## 2. Core Business Rules

### 2.1 Capacity Management
- Each cruise has a finite passenger capacity that must be **strictly enforced**.
- Capacity is decremented **atomically** at booking time to prevent overbooking.
- A cruise with **zero capacity** must reject all booking attempts.
- Capacity represents individual passenger spots (not cabin-based).

### 2.2 Passenger Rules
| Rule | Constraint |
|------|-----------|
| Minimum adults | At least **1 adult (age ≥ 18)** per booking |
| Maximum passengers | **6 total** passengers per booking |
| Minimum passengers | **1** passenger per booking |
| Age validation | Age must be **≥ 0** |

### 2.3 Passenger Fare Tiers
| Category | Age Range | Fare Rate |
|----------|-----------|-----------|
| Adult | 18+ | 100% of base fare |
| Child (Infant/Toddler) | 0–4 | Free ($0) |
| Child (Young) | 5–11 | 50% of adult fare |
| Child (Teen) | 12–17 | 75% of adult fare |

### 2.4 Pricing Calculation Order
The pricing engine follows a **strict execution sequence**:
1. **Base Fares** → Sum of individual passenger fares
2. **Group Discount** → Applied to raw cruise fare only
3. **Optional Services** → Added pre-tax
4. **Promo Discount** → Applied to subtotal (capped at subtotal)
5. **Tax** → 12% on net amount
6. **Final Total** → Net + Tax

### 2.5 Promotion Rules
- Maximum **1 promo code per booking**.
- Promos are validated for: existence, date range, global usage cap, per-customer cap, and minimum spend.
- Promo discount **cannot exceed the subtotal** (no negative amounts).
- Promo codes are **case-insensitive**.

### 2.6 Financial Immutability
- All pricing components at booking time are stored in an **immutable snapshot**.
- Changes to cruise fares, tax rates, or promo definitions after booking **must not affect** historical records.
- The snapshot stores every intermediate value to enable full audit reconstruction.

---

## 3. Assumptions

### 3.1 Confirmed Assumptions
1. **Capacity = passenger headcount**, not cabin or room count.
2. **Currency is USD** — single currency system, no FX conversion.
3. **Tax rate is flat 12%** across all destinations/jurisdictions.
4. **Group discount is by total passenger count**, not by number of adults.
5. **Optional services are per-passenger** — every passenger gets the same services.
6. **Wi-Fi pricing scales with cruise nights** in addition to passenger count.
7. **Promo min_spend check uses the subtotal** (after group discount + services, before promo).
8. **Booking is immediate confirmation** — no pending/approval workflow.
9. **Ages are provided as integers** (whole years at time of sailing).

### 3.2 Design Decisions
1. **No cancellation/refund flow** — out of scope for initial build. Would need to handle capacity restoration and promo un-redemption.
2. **No cabin/room assignment** — capacity is a simple counter.
3. **No payment integration** — pricing is calculated and recorded but no payment gateway.
4. **No user authentication** — customer ID is provided directly. A real system would use JWT/OAuth.
5. **No date-based sailing schedules** — cruises are treated as static catalog entries.

---

## 4. Identified Gaps

### 4.1 Business Gaps
| # | Gap | Impact | Recommendation |
|---|-----|--------|---------------|
| 1 | No cancellation policy | Cannot handle refunds or capacity restoration | Add cancellation endpoint with refund rules |
| 2 | No sailing dates | Cannot enforce booking windows or seasonal pricing | Add departure date model |
| 3 | No cabin types | All passengers pay same base fare regardless of accommodation | Add cabin tier pricing |
| 4 | No waitlist for full cruises | Customers cannot express interest when capacity is 0 | Add waitlist queue |
| 5 | Single currency only | Cannot serve international customers natively | Add multi-currency support |

### 4.2 Technical Gaps
| # | Gap | Impact | Recommendation |
|---|-----|--------|---------------|
| 1 | SQLite in production | Limited concurrent write throughput | Migrate to PostgreSQL for production |
| 2 | No rate limiting | API vulnerable to abuse | Add rate limiting middleware |
| 3 | No idempotency keys | Duplicate bookings possible on network retries | Add idempotency key header |
| 4 | No audit trail | Cannot track who changed what when | Add event sourcing or audit log table |
| 5 | No email notifications | Customers don't receive booking confirmations | Integrate email/SMS service |

---

## 5. Edge Cases Addressed

1. **Zero-capacity cruise** (MSC Seascape) → Booking immediately rejected
2. **Expired promo** (WINTER5, expired Mar 2025) → Rejected with clear message
3. **Promo exceeds subtotal** → Discount capped at subtotal (no negative charges)
4. **All-children booking** → Rejected (requires at least 1 adult)
5. **7+ passengers** → Rejected at schema validation level
6. **Concurrent capacity race** → Handled by `BEGIN IMMEDIATE` + re-check under lock
7. **Duplicate customer email** → Returns 409 Conflict
8. **Promo global cap exhausted** → Rejected even if per-customer limit allows
