# Sprint Retrospective – Digital Wallet

## What went well
- The team maintained a shared understanding of the wallet balance, top-up and transfer stories.
- Early API contract discussions reduced integration uncertainty.
- Unit and integration tests identified validation issues before the review.
- The team made the Day 4 scope change visible and discussed trade-offs rather than silently adding work.

## What could improve
- External sandbox stability should be confirmed before sprint commitment.
- Acceptance criteria for transfer limits should be clarified during refinement.
- The team should reserve time for integration testing and avoid treating external dependencies as guaranteed.
- Mid-sprint requests should be assessed against the Sprint Goal and remaining capacity.

## Two measurable action items

| Action | Owner | Due | Success measure |
|---|---|---|---|
| Create a documented payment sandbox readiness checklist and verify credentials before sprint planning. | Kiran – Integration Owner | Before next Sprint Planning | Sandbox availability and credentials confirmed before 100% of payment stories start |
| Add a rule-clarification checklist to refinement for limits, failures and edge cases. | Product Owner with Harish | Before next refinement | All selected wallet stories have testable acceptance criteria before commitment |

## Definition of Done mapped to a build pipeline

A story is Done only when it satisfies the team's agreed quality standard:

1. **Build:** Code compiles; dependency and static checks pass.
2. **Test:** Unit and integration tests pass; critical scenarios and failure paths are covered.
3. **Review:** At least one peer reviews the change; security and coding standards are checked.
4. **Merge:** Approved code is merged to the shared branch; CI is green; required documentation is updated.

The pipeline supports the Definition of Done; a successful build alone does not mean a story is Done.
