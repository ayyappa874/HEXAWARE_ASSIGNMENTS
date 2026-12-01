"""Premium checks against hand-calculated values (Day 12, Set 1).
 
Run:  python test_policies.py
"""
from home_policy import HomePolicy
from policy import HealthPolicy, MotorPolicy, Policy, TravelPolicy
 
 
# (description, policy, expected premium worked out by hand)
CASES: list[tuple[str, Policy, float]] = [
    ("Motor, age 24: 800,000 x 3% x 1.25",
     MotorPolicy("MOT-000001", "T", 800000, 24, 0), 30000.00),
    ("Motor, age 25 (no young-driver loading): 800,000 x 3%",
     MotorPolicy("MOT-000002", "T", 800000, 25, 0), 24000.00),
    ("Motor, age 61 (+10%): 800,000 x 3% x 1.10",
     MotorPolicy("MOT-000003", "T", 800000, 61, 0), 26400.00),
    ("Motor, 3 claim-free years (-15%): 1,200,000 x 3% x 0.85",
     MotorPolicy("MOT-000004", "T", 1200000, 45, 3), 30600.00),
    ("Motor, 9 claim-free years (discount capped at 25%)",
     MotorPolicy("MOT-000005", "T", 1000000, 40, 9), 22500.00),
    ("Health, age 29: 500,000 x 1.2%",
     HealthPolicy("HLT-000001", "T", 500000, 29, 1, False), 6000.00),
    ("Health, age 30: 500,000 x 1.8%",
     HealthPolicy("HLT-000002", "T", 500000, 30, 1, False), 9000.00),
    ("Health, age 46: 500,000 x 3.0%",
     HealthPolicy("HLT-000003", "T", 500000, 46, 1, False), 15000.00),
    ("Health, smoker, 4 members: 1,000,000 x 3% x 1.3 x 0.9",
     HealthPolicy("HLT-000004", "T", 1000000, 52, 4, True), 35100.00),
    ("Travel, 10 days Europe, 2 travellers: 10 x 2 x 350",
     TravelPolicy("TRV-000001", "T", 5000000, 10, "Europe", 2), 7000.00),
    ("Travel, 30 days Asia (no long-trip discount): 30 x 150",
     TravelPolicy("TRV-000002", "T", 5000000, 30, "Asia", 1), 4500.00),
    ("Travel, 31 days Asia (-15%): 31 x 150 x 0.85",
     TravelPolicy("TRV-000003", "T", 5000000, 31, "Asia", 1), 3952.50),
    ("Home, low risk, no alarm: 3,500,000 x 0.15%",
     HomePolicy("HOM-000001", "T", 3500000, "low", False), 5250.00),
    ("Home, high risk, alarm: 6,000,000 x 0.15% x 1.6 x 0.9",
     HomePolicy("HOM-000002", "T", 6000000, "high", True), 12960.00),
]
 
 
def main() -> None:
    passed: int = 0
    print(f"{'Case':<58}{'Expected':>11}{'Actual':>11}  OK")
    print(f"{'-' * 84}")
    for description, policy, expected in CASES:
        actual: float = policy.calculate_premium()
        ok: bool = actual == expected
        passed += 1 if ok else 0
        print(f"{description:<58}{expected:>11,.2f}{actual:>11,.2f}  {'OK' if ok else 'NO'}")
    print(f"")
    print(f"Result: {passed} of {len(CASES)} premium checks passed.")
 
 
if __name__ == "__main__":
    main()
