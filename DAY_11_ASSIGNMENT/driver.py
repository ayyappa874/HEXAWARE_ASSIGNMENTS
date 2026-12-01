"""Driver script - decision table for normal and edge-case applicants (Day 11, Set 1).
 
Run:  python driver.py
"""
from main import Applicant, Decision, evaluate
 
 
def make(name: str, age: int = 30, income: float = 60000, score: int = 720,
         employment: str = "SALARIED", loans: int = 0, emi: float = 0,
         amount: float = 300000, months: int = 36) -> Applicant:
    """Applicant with sensible defaults, so each test only changes what it tests."""
    return Applicant(name, age, income, score, employment, loans, emi, amount, months)
 
 
# (test description, applicant, expected decision)
CASES: list[tuple[str, Applicant, str]] = [
    ("Typical salaried, GOOD score", make("T01"), "APPROVED"),
    ("Age on lower boundary (21)", make("T02", age=21), "APPROVED"),
    ("Age on upper boundary (60)", make("T03", age=60), "APPROVED"),
    ("Age below band (20)", make("T04", age=20), "REJECTED"),
    ("Age above band (61)", make("T05", age=61), "REJECTED"),
    ("Score 750 (EXCELLENT edge)", make("T06", score=750), "APPROVED"),
    ("Score 650 (FAIR edge)", make("T07", score=650), "APPROVED"),
    ("Score 649 (POOR)", make("T08", score=649), "REJECTED"),
    ("Self-employed, score 700", make("T09", score=700, employment="SELF_EMPLOYED"), "APPROVED"),
    ("Self-employed, score 699", make("T10", score=699, employment="SELF_EMPLOYED"), "REFERRED"),
    ("Contract employee", make("T11", employment="CONTRACT"), "REFERRED"),
    ("Unemployed", make("T12", employment="UNEMPLOYED"), "REJECTED"),
    ("EMI burden about 45%", make("T13", income=40000, loans=1, emi=8000), "REFERRED"),
    ("EMI burden about 55%", make("T14", income=40000, loans=1, emi=12000), "REJECTED"),
    ("3 loans, EXCELLENT score", make("T15", score=780, loans=3, emi=6000), "APPROVED"),
    ("3 loans, FAIR score", make("T16", score=680, loans=3, emi=6000), "REFERRED"),
    ("4 existing loans", make("T17", loans=4, emi=6000), "REJECTED"),
    ("EDGE: zero income", make("T18", income=0), "INVALID"),
    ("EDGE: negative age", make("T19", age=-5), "INVALID"),
    ("EDGE: score above range (950)", make("T20", score=950), "INVALID"),
    ("EDGE: score below range (250)", make("T21", score=250), "INVALID"),
    ("EDGE: zero tenure", make("T22", months=0), "INVALID"),
]
 
 
def main() -> None:
    passed: int = 0
    print(f"=== Driver: decision table for {len(CASES)} test applicants ===")
    print(f"{'ID':<4} {'Test case':<31} {'Age':>4} {'Income':>7} {'Score':>5} "
          f"{'Employment':<13} {'Decision':<9} {'Expected':<9} OK")
    print(f"{'-' * 4} {'-' * 31} {'-' * 4} {'-' * 7} {'-' * 5} {'-' * 13} "
          f"{'-' * 9} {'-' * 9} --")
 
    edge_notes: list[str] = []
    for label, applicant, expected in CASES:
        result: Decision = evaluate(applicant)
        matches: bool = result.decision == expected
        passed += 1 if matches else 0
        flag: str = "OK" if matches else "NO"
        print(f"{applicant.name:<4} {label:<31} {applicant.age:>4} "
              f"{applicant.monthly_income:>7,.0f} {applicant.credit_score:>5} "
              f"{applicant.employment:<13} {result.decision:<9} {expected:<9} {flag}")
        if result.decision == "INVALID":
            edge_notes.append(f"  {applicant.name}: {result.reasons[0]}")
 
    print(f"")
    print(f"Edge cases rejected before any rule ran (no crash, no division by zero):")
    for note in edge_notes:
        print(f"{note}")
    print(f"")
    print(f"Result: {passed} of {len(CASES)} test cases matched the expected decision.")
 
 
if __name__ == "__main__":
    main()
