# Sprint Review – Agenda and Demonstration Script

## Agenda (60 minutes)

| Time | Activity |
|---|---|
| 0–5 min | Welcome, Sprint Goal and participants |
| 5–10 min | Review completed Increment and changes in business context |
| 10–35 min | Demonstrate completed check-in stories against acceptance criteria |
| 35–45 min | Discuss incomplete/blocked seat-upgrade story and sandbox dependency transparently |
| 45–55 min | Gather stakeholder feedback and discuss upcoming Product Backlog changes |
| 55–60 min | Confirm decisions, owners and next steps |

## Demonstration script

### Story A-01 – Retrieve booking
1. Open the check-in page.
2. Enter a valid booking reference and surname.
3. Demonstrate that the correct booking and passenger details appear.
4. Enter an invalid reference and demonstrate a clear, non-sensitive error.
5. Confirm acceptance criteria: valid lookup succeeds; invalid lookup is handled safely; no unrelated booking data is exposed.

### Story A-02 – Confirm passenger details
1. Display the retrieved passenger details.
2. Confirm required details and proceed.
3. Leave a required field blank and demonstrate validation.
4. Confirm acceptance criteria: required fields are validated and the passenger can correct errors before proceeding.

### Story A-03 – Select standard seat
1. Display the seat map.
2. Select an available standard seat.
3. Attempt to select an unavailable seat.
4. Confirm acceptance criteria: only available seats can be selected and the UI communicates unavailable choices.

### Story A-04 – Check-in confirmation and boarding pass
1. Complete the check-in flow for a test booking.
2. Display confirmation and boarding pass.
3. Demonstrate retry/duplicate handling where supported.
4. Confirm acceptance criteria: successful check-in produces the expected confirmation and boarding-pass details.

### A-05 – Paid seat upgrade (blocked)
Do not demonstrate a simulated payment as a completed production capability. Explain that the payment sandbox is unavailable, show the dependency and the work completed safely (e.g., reviewed interface contract or isolated mock tests), and state what evidence is still required before acceptance.

## Review outcome
Capture stakeholder feedback, new requirements, changed priorities and any acceptance decisions. The Sprint Review is a collaborative inspection and adaptation event, not merely a slide presentation or a sign-off meeting.
