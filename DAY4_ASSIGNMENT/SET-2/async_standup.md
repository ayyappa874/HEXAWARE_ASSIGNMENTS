# Written Asynchronous Daily Stand-up – Distributed Team

**Context:** Team members work across two time zones. Each person posts an update in the shared team channel by an agreed overlap deadline. The Scrum Master summarises blockers and arranges follow-up conversations where needed.

## Team member 1 – Maya (UTC+5:30)
- Yesterday: Completed booking retrieval API integration and added invalid-reference handling.
- Today: Finish integration tests and raise a pull request.
- Impediment: Waiting for refreshed booking test data from the test-data owner.

## Team member 2 – Daniel (UTC)
- Yesterday: Completed passenger-details validation and updated the form error states.
- Today: Review accessibility and responsive behaviour, then request peer review.
- Impediment: Needs confirmation of one optional passenger field from the Product Owner.

## Team member 3 – Leo (UTC-5)
- Yesterday: Implemented standard seat availability display and tested unavailable-seat handling.
- Today: Complete seat-selection tests and document the seat-lock API behaviour.
- Impediment: Seat-map test environment is intermittently slow; platform team has been notified.

## Scrum Master follow-up
- Track the test-data dependency with its owner.
- Ask the Product Owner to resolve the optional-field question.
- Coordinate with the platform team on seat-map environment performance.
- Keep the payment sandbox blocker visible in the impediment log and provide an update when the provider responds.

## Asynchronous versus live stand-up

| Aspect | Written asynchronous | Live stand-up |
|---|---|---|
| Time zones | Flexible; avoids requiring everyone online simultaneously | Requires a shared meeting time |
| Transparency | Written record is searchable and easy to revisit | Discussion is immediate but notes may be missed |
| Blocker resolution | Follow-up conversation may be delayed | Clarification can happen immediately |
| Participation | Gives people time to prepare clear updates | Supports spontaneous collaboration |
| Best use | Distributed teams with limited overlap | Co-located or overlapping teams needing rapid coordination |

**Conclusion:** An asynchronous update can preserve visibility across time zones, but it should not become a status-reporting ritual. The team still needs timely collaboration to inspect progress toward the Sprint Goal, resolve blockers and adapt its plan.
