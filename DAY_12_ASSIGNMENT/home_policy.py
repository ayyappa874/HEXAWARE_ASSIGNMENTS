"""Task 5: a NEW policy type, added in its own file.
 
policy.py, reporting.py and the other policy classes are not touched.
"""
from policy import Policy, PolicyStatus
 
 
class HomePolicy(Policy):
    PREFIX = "HOM"
    TYPE = "Home"
    BASE_RATE: float = 0.0015                              # 0.15% of the property value
    RISK_FACTORS: dict[str, float] = {"LOW": 1.0, "MEDIUM": 1.3, "HIGH": 1.6}
 
    def __init__(self, policy_number: str, holder: str, sum_insured: float,
                 city_risk: str, has_alarm: bool,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        super().__init__(policy_number, holder, sum_insured, status)
        risk: str = city_risk.upper()
        if risk not in self.RISK_FACTORS:
            raise ValueError(
                f"city risk must be one of {sorted(self.RISK_FACTORS)}, got {city_risk!r}")
        self.city_risk: str = risk
        self.has_alarm: bool = has_alarm
 
    def calculate_premium(self) -> float:
        premium: float = self.sum_insured * self.BASE_RATE * self.RISK_FACTORS[self.city_risk]
        if self.has_alarm:
            premium *= 0.90                                # burglar-alarm discount -10%
        return round(premium, 2)
 
    def details(self) -> str:
        return f"{self.city_risk.title()} risk area, alarm {'yes' if self.has_alarm else 'no'}"
