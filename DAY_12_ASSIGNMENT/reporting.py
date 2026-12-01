"""Task 3: one report loop that works for every kind of policy (runtime polymorphism)."""
from collections.abc import Sequence
 
from policy import Policy, PolicyStatus
 
 
def print_report(policies: Sequence[Policy]) -> None:
    """Print one line per policy. The loop only knows the Policy interface:
    it never checks the type, and the right calculate_premium() runs for each object."""
    print(f"{'#':>2}  {'Number':<11} {'Type':<7} {'Holder':<8} {'Status':<9}"
          f"{'Premium (Rs)':>13}  Details")
    print(f"{'-' * 92}")
    active_total: float = 0.0
    grand_total: float = 0.0
    by_type: dict[str, float] = {}
    for position, policy in enumerate(policies, start=1):
        premium: float = policy.calculate_premium()          # polymorphic call
        print(f"{position:>2}  {policy.policy_number:<11} {policy.TYPE:<7} {policy.holder:<8} "
              f"{policy.status.value:<9}{premium:>13,.2f}  {policy.details()}")
        grand_total += premium
        by_type[policy.TYPE] = by_type.get(policy.TYPE, 0.0) + premium
        if policy.status is PolicyStatus.ACTIVE:
            active_total += premium
    print(f"{'-' * 92}")
    print(f"{len(policies)} policies | premium of ACTIVE policies: Rs {active_total:,.2f} | "
          f"all policies: Rs {grand_total:,.2f}")
    print("By type: " + ", ".join(f"{name} {amount:,.2f}" for name, amount in by_type.items()))
