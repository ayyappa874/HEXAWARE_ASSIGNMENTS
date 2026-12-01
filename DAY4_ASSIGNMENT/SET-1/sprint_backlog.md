# Sprint Backlog – Digital Wallet Application

## 1. Velocity and Sprint Goal

Previous sprint velocities:

| Sprint | Velocity |
|---|---:|
| Sprint A | 21 |
| Sprint B | 24 |
| Sprint C | 23 |
| **Average** | **22.67** |

Calculation: (21 + 24 + 23) ÷ 3 = **22.67 story points**.

**Planned commitment:** 22 story points, using a conservative rounded-down target.

**Sprint Goal:** Deliver a reliable digital-wallet experience that lets a customer view their wallet balance, add funds and transfer funds securely, with automated validation and transaction feedback.

## 2. Illustrative Product Backlog and Selected Sprint Stories

The source screenshot mentions a supplied backlog but no backlog table was visible. The following is a sample backlog designed to demonstrate selection against the 22-point velocity.

| ID | User story | Priority | Estimate | Sprint decision |
|---|---|---|---:|---|
| W-01 | As a customer, I want to view my wallet balance so I know my available funds. | Must | 3 | Selected |
| W-02 | As a customer, I want to add money using a saved payment method. | Must | 5 | Selected |
| W-03 | As a customer, I want to transfer money to a registered beneficiary. | Must | 8 | Selected |
| W-04 | As a customer, I want a transaction history. | Should | 3 | Selected |
| W-05 | As a customer, I want to download a monthly statement. | Could | 5 | Not selected |
| W-06 | As a customer, I want to set a wallet spending limit. | Could | 3 | Not selected |
| W-07 | As a customer, I want a refund credited back to my wallet. | New Day 4 request | 5 | Added after reprioritisation |

Initial selected scope: W-01 + W-02 + W-03 + W-04 = **19 points**. The remaining 3 points are reserved as a small planning buffer; the initial sprint commitment remains within the 22-point planning target.

## 3. Task Breakdown for Three Selected Stories

### W-01 – View wallet balance (3 points)

| Task | Estimate |
|---|---:|
| Confirm balance API contract and acceptance criteria | 1 hour |
| Implement balance retrieval service | 3 hours |
| Build balance summary UI | 3 hours |
| Add unit and API tests | 2 hours |
| Peer review and fix defects | 1 hour |
| **Total** | **10 hours** |

### W-02 – Add money to wallet (5 points)

| Task | Estimate |
|---|---:|
| Confirm payment-provider integration contract | 2 hours |
| Implement top-up request and validation | 4 hours |
| Handle success, failure and timeout responses | 4 hours |
| Add UI states and user messages | 3 hours |
| Add unit/integration tests | 3 hours |
| Review and merge | 2 hours |
| **Total** | **18 hours** |

### W-03 – Transfer money to beneficiary (8 points)

| Task | Estimate |
|---|---:|
| Finalise transfer flow and acceptance criteria | 2 hours |
| Implement beneficiary and balance validation | 4 hours |
| Implement transfer transaction service | 6 hours |
| Add idempotency and duplicate-request protection | 4 hours |
| Build confirmation and error UI | 3 hours |
| Add unit/integration tests | 5 hours |
| Security review, peer review and merge | 2 hours |
| **Total** | **26 hours** |

## 4. Day 3 Daily Stand-up – Three Team Members

**Developer 1 – vijay**
- Yesterday: Completed the wallet balance API and added validation for inactive accounts.
- Today: Connect the API to the balance screen and add unit tests.
- Impediment: Waiting for the latest UI response format from the frontend team.

**Developer 2 – Kiran**
- Yesterday: Completed the payment-provider sandbox integration and tested successful top-ups.
- Today: Handle declined and timed-out payment responses.
- Impediment: Sandbox credentials intermittently expire; needs support from the payment integration owner.

**Developer 3 – Ayyappa**
- Yesterday: Completed beneficiary validation and drafted transfer-service tests.
- Today: Implement transfer transaction handling and duplicate-request protection.
- Impediment: Requires clarification on the maximum permitted transfer amount.

## 5. Day 4 Mid-Sprint Change – Refund to Wallet

A business stakeholder requests a refund-to-wallet feature on Day 4.

**Added:** W-07 – Refund eligible transactions to the customer's wallet (5 points).

**Removed/deferred:** W-04 – Transaction history (3 points) is deferred to the next sprint. The Product Owner and Developers review the impact and agree the scope change; the Sprint Goal remains unchanged because the refund supports the wallet's core value. If the team determines the Sprint Goal is endangered, the Product Owner may negotiate scope or cancel the Sprint only when the Goal becomes obsolete.

**Decision ownership:** The Product Owner orders the Product Backlog. Developers decide how much work they can complete and how to implement it. The Scrum Master facilitates transparency and removes process impediments; the Scrum Master does not unilaterally add or remove work.

**Updated scope illustration:** W-01 (3) + W-02 (5) + W-03 (8) + W-07 (5) = **21 points**. The deferred W-04 is removed from the current Sprint Backlog by agreement. The team rechecks remaining capacity and dependencies before accepting the change.

## 6. Impediment Log

See `impediment_log.csv`. The log records the issue, impact, owner and next action. Impediments are made visible at the Daily Scrum and escalated to the appropriate dependency owner.
