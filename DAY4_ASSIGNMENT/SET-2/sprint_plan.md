# Sprint Plan – Airline Web Check-in

## 1. Capacity

| Input | Value |
|---|---:|
| Team members | 6 |
| Working days | 8 |
| Gross capacity | 6 × 8 = 48 person-days |
| Focus factor | 70% |
| **Effective capacity** | **48 × 0.70 = 33.6 person-days** |

Capacity is not the same unit as story points. Without historical velocity or a calibrated team estimate, the exact story-point capacity cannot be derived. For this example, the team selects a **provisional 20 story points**, then validates it against recent velocity, leave, skill mix and dependency risk before final commitment.

## 2. Sprint Goal

Enable customers to complete the core web check-in journey and receive a confirmed boarding pass, while keeping the payment-dependent seat-upgrade story safely isolated until its sandbox dependency is restored.

## 3. Illustrative selected stories

| ID | Story | Points | Sprint decision |
|---|---|---:|---|
| A-01 | As a passenger, I can retrieve my booking using booking reference and surname. | 5 | Selected |
| A-02 | As a passenger, I can confirm passenger details before check-in. | 3 | Selected |
| A-03 | As a passenger, I can select an available standard seat. | 5 | Selected |
| A-04 | As a passenger, I can receive a check-in confirmation and boarding pass. | 5 | Selected |
| A-05 | As a passenger, I can purchase a paid seat upgrade. | 5 | Blocked / not committed until dependency is resolved |
| **Committed sample total** | A-01 to A-04 | **18** | Within provisional 20-point cap |

The team keeps a small buffer rather than filling the entire provisional cap. A-05 remains visible in the Product Backlog and is not treated as committed work while the required payment sandbox is unavailable.

## 4. Definition of Ready checks

| Story | Ready checks |
|---|---|
| A-01 Booking retrieval | Booking reference and surname rules documented; API contract available; invalid booking and no-match cases defined; test data available. |
| A-02 Passenger details | Required fields and validation rules agreed; privacy requirements identified; acceptance criteria include invalid and missing data. |
| A-03 Standard seat selection | Seat map API and availability rules documented; seat-lock/expiry behaviour agreed; unavailable-seat scenario defined. |
| A-04 Confirmation and boarding pass | Trigger conditions agreed; boarding-pass format and required fields approved; retry and duplicate-generation behaviour defined. |

A story is Ready when it is sufficiently understood, small enough to complete in a Sprint, testable, has clear acceptance criteria and has no unresolved dependency that prevents meaningful progress.

## 5. Dependency response

The paid seat-upgrade story depends on the payment-gateway sandbox. The team does not build an unverified payment flow against assumptions. The Scrum Master coordinates the escalation, makes the blocker transparent and helps the team identify work that can proceed without the sandbox. The Product Owner reorders the Product Backlog if the dependency remains unresolved.
