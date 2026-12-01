"""Insurance Policy Hierarchy - Day 12, Set 1 (Python 3.10+).
 
Run:  python main.py
"""
import textwrap
 
import collection
from home_policy import HomePolicy
from policy import HealthPolicy, MotorPolicy, Policy, PolicyStatus, TravelPolicy
from reporting import print_report
 
ACTIVE = PolicyStatus.ACTIVE
 
 
def attempt(label: str, action) -> None:
    """Run an action that is expected to fail and print the error the program raises."""
    try:
        action()
        print(f"{label}: allowed")
    except Exception as exc:                       # noqa: BLE001 - demo prints any error
        message: str = textwrap.fill(f"{type(exc).__name__}: {exc}", width=86,
                                     initial_indent="    -> ", subsequent_indent="       ")
        print(f"{label}\n{message}")
 
 
def enum_demo() -> None:
    print("--- Task 1: PolicyStatus enum ---")
    for status in PolicyStatus:
        print(f"  {status.name:<10} value={status.value!r}")
    policy: MotorPolicy = MotorPolicy("MOT-900001", "Demo", 500000, 30, 2)
    print(f"  new policy starts as {policy.status.name}")
    policy.change_status(PolicyStatus.ACTIVE)
    print(f"  after activation   : {policy.status.name}")
    policy.change_status(PolicyStatus.LAPSED)
    print(f"  after missed payment: {policy.status.name}")
    attempt("  CANCELLED -> ACTIVE is not allowed", lambda: (
        policy.change_status(PolicyStatus.CANCELLED), policy.change_status(PolicyStatus.ACTIVE)))
    attempt("  policy.status = ACTIVE (direct assignment)",
            lambda: setattr(policy, "status", PolicyStatus.ACTIVE))
 
 
def encapsulation_demo() -> None:
    print("--- Task 2: abstract class and protected policy number ---")
    attempt("  Policy(...)  instantiate the abstract class",
            lambda: Policy("POL-000001", "X", 1000))              # type: ignore[abstract]
    attempt("  MotorPolicy with number 'MOT-12'",
            lambda: MotorPolicy("MOT-12", "X", 500000, 30, 0))
    attempt("  MotorPolicy with number 'HLT-123456' (wrong prefix)",
            lambda: MotorPolicy("HLT-123456", "X", 500000, 30, 0))
    attempt("  MotorPolicy with sum insured -5",
            lambda: MotorPolicy("MOT-100999", "X", -5, 30, 0))
    draft: MotorPolicy = MotorPolicy("MOT-100500", "X", 500000, 30, 0)
    draft.policy_number = "MOT-100501"
    print(f"  number of a DRAFT policy corrected to {draft.policy_number}")
    draft.change_status(PolicyStatus.ACTIVE)
    attempt("  change the number after activation",
            lambda: setattr(draft, "policy_number", "MOT-100502"))
 
 
def build_policies() -> list[Policy]:
    return [
        MotorPolicy("MOT-100001", "Anand", 800000, 24, 0, ACTIVE),
        MotorPolicy("MOT-100002", "Bhuvana", 1200000, 45, 3, ACTIVE),
        HealthPolicy("HLT-200001", "Chitra", 500000, 29, 1, False, ACTIVE),
        HealthPolicy("HLT-200002", "Deepak", 1000000, 52, 4, True, ACTIVE),
        HealthPolicy("HLT-200003", "Elan", 700000, 38, 2, False, PolicyStatus.LAPSED),
        TravelPolicy("TRV-300001", "Farah", 5000000, 10, "Europe", 2, ACTIVE),
        TravelPolicy("TRV-300002", "Gokul", 5000000, 45, "USA", 1, PolicyStatus.DRAFT),
        MotorPolicy("MOT-100003", "Hema", 650000, 67, 6, PolicyStatus.CANCELLED),
    ]
 
 
def alias_demo() -> None:
    print("--- Nested lists: the shared-row trap ---")
    wrong: list[list[int]] = [[0] * 3] * 2                  # two names for the SAME inner list
    wrong[0][0] = 5
    right: list[list[int]] = [[0] * 3 for _ in range(2)]    # a new inner list for every row
    right[0][0] = 5
    print(f"  [[0]*3]*2 after row0[0]=5            : {wrong}   same object? {wrong[0] is wrong[1]}")
    print(f"  [[0]*3 for _ in range(2)] after same : {right}   same object? {right[0] is right[1]}")
 
 
def main() -> None:
    print("=== Insurance Policy Hierarchy ===\n")
    enum_demo()
    print()
    encapsulation_demo()
 
    print("\n--- Task 3: one report loop for 8 policies (runtime polymorphism) ---")
    policies: list[Policy] = build_policies()
    print_report(policies)
 
    print("\n--- Task 4: 2D list of monthly premium collection by region ---")
    collection.print_table(collection.COLLECTION)
    collection.COLLECTION[1][3] += 12                       # a late payment arrives: South, Apr
    print("After adding a late payment of 12 to South/Apr (row 1, column 3):")
    rows: list[int] = collection.row_totals(collection.COLLECTION)
    columns: list[int] = collection.column_totals(collection.COLLECTION)
    print(f"  row totals   : {dict(zip(collection.REGIONS, rows))}")
    print(f"  column totals: {dict(zip(collection.MONTHS, columns))}")
    collection.COLLECTION[1][3] -= 12                       # undo, keep the table as it was
    print()
    alias_demo()
 
    print("\n--- Task 5: add 'Home' policies, no existing class or function modified ---")
    policies.append(HomePolicy("HOM-400001", "Imran", 3500000, "low", False, ACTIVE))
    policies.append(HomePolicy("HOM-400002", "Jaya", 6000000, "high", True, ACTIVE))
    print_report(policies)                                  # the very same function as before
 
 
if __name__ == "__main__":
    main()
