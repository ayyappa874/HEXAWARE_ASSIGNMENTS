# Backlog Refinement – Next Sprint's Top Five Stories

The following five items are illustrative because the source image does not include the airline team's actual backlog.

| Rank | Story | Initial estimate | Refinement outcome |
|---|---|---:|---|
| 1 | Retrieve booking details | 5 | Keep; API contract and error cases clarified |
| 2 | Confirm passenger details | 3 | Keep; validation rules clarified |
| 3 | Select standard seat | 5 | Keep; seat-lock behaviour clarified |
| 4 | Generate boarding pass | 5 | Keep; format and retry criteria clarified |
| 5 | Purchase paid seat upgrade | 13 | Split into smaller stories; payment sandbox dependency explicitly recorded |

## Oversized story split and re-estimation

Original story: “As a passenger, I want to purchase a seat upgrade so that I can travel in a preferred seat.” Initial estimate: **13 points**.

Split:

| New ID | Smaller story | Estimate |
|---|---|---:|
| U-01 | Display eligible upgrade options and prices for a booking. | 3 |
| U-02 | Create a payment authorisation request for the selected upgrade. | 5 |
| U-03 | Confirm the upgrade only after verified payment success and update the booking. | 5 |
| **Total** |  | **13** |

The split improves workflow visibility but does not automatically reduce total effort. U-02 and U-03 remain dependent on the payment sandbox for end-to-end verification.

## Refinement checklist
- Confirm user value and priority with the Product Owner.
- Ensure each story has testable acceptance criteria.
- Identify API, security, privacy and external-provider dependencies.
- Add examples for success, failure and edge cases.
- Confirm that the story can be completed within a Sprint.
- Re-estimate collaboratively; do not treat estimates as guarantees.
