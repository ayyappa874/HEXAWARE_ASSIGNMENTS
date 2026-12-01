"""Policy model: status enum, abstract base class and three concrete policies (Day 12, Set 1)."""
import re
from abc import ABC, abstractmethod
from enum import Enum
 
 
# ---------------------------------------------------------------- Task 1: the enum
class PolicyStatus(Enum):
    DRAFT = "Draft"
    ACTIVE = "Active"
    LAPSED = "Lapsed"
    CANCELLED = "Cancelled"
 
 
# which status may follow which: the model enforces the life cycle
ALLOWED_TRANSITIONS: dict[PolicyStatus, set[PolicyStatus]] = {
    PolicyStatus.DRAFT: {PolicyStatus.ACTIVE, PolicyStatus.CANCELLED},
    PolicyStatus.ACTIVE: {PolicyStatus.LAPSED, PolicyStatus.CANCELLED},
    PolicyStatus.LAPSED: {PolicyStatus.ACTIVE, PolicyStatus.CANCELLED},
    PolicyStatus.CANCELLED: set(),                 # final state
}
 
 
# ---------------------------------------------------------------- Task 2: abstract base class
class Policy(ABC):
    PREFIX: str = "POL"            # every subclass has its own prefix, e.g. MOT-100001
    TYPE: str = "Policy"           # name shown in reports
 
    def __init__(self, policy_number: str, holder: str, sum_insured: float,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        if not isinstance(status, PolicyStatus):
            raise TypeError(f"status must be a PolicyStatus, got {type(status).__name__}")
        if not holder.strip():
            raise ValueError("holder name cannot be empty")
        self._status: PolicyStatus = status
        self._policy_number: str | None = None
        self._sum_insured: float = 0.0
        self.policy_number = policy_number         # goes through the validating setter
        self.sum_insured = sum_insured             # goes through the validating setter
        self.holder: str = holder.strip()
 
    # ---- protected policy number: @property with validation
    @property
    def policy_number(self) -> str:
        assert self._policy_number is not None
        return self._policy_number
 
    @policy_number.setter
    def policy_number(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"policy number must be text, got {type(value).__name__}")
        if re.fullmatch(rf"{self.PREFIX}-\d{{6}}", value) is None:
            raise ValueError(
                f"invalid policy number {value!r}: {self.TYPE} policies use {self.PREFIX}-NNNNNN")
        if self._policy_number is not None and self._status is not PolicyStatus.DRAFT:
            raise PermissionError(f"policy {self._policy_number} is {self._status.value}: "
                                  f"number can no longer change")
        self._policy_number = value
 
    @property
    def sum_insured(self) -> float:
        return self._sum_insured
 
    @sum_insured.setter
    def sum_insured(self, value: float) -> None:
        if value <= 0:
            raise ValueError(f"sum insured must be positive, got {value}")
        self._sum_insured = float(value)
 
    # ---- status: read-only property; it can only change through change_status()
    @property
    def status(self) -> PolicyStatus:
        return self._status
 
    def change_status(self, new_status: PolicyStatus) -> None:
        if new_status not in ALLOWED_TRANSITIONS[self._status]:
            raise ValueError(
                f"cannot change {self.policy_number} from {self._status.name} to {new_status.name}")
        self._status = new_status
 
    # ---- the part every policy must supply itself
    @abstractmethod
    def calculate_premium(self) -> float:
        """Annual premium in Rs. Each policy type has its own formula."""
 
    def details(self) -> str:
        """Short text for reports. Subclasses override it; the default is empty."""
        return ""
 
    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.policy_number}, {self.holder}, {self.status.name})"
 
 
# ---------------------------------------------------------------- the three concrete policies
class MotorPolicy(Policy):
    PREFIX = "MOT"
    TYPE = "Motor"
    BASE_RATE: float = 0.03            # 3% of the insured declared value
 
    def __init__(self, policy_number: str, holder: str, sum_insured: float,
                 driver_age: int, claim_free_years: int,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        super().__init__(policy_number, holder, sum_insured, status)
        self.driver_age: int = driver_age
        self.claim_free_years: int = claim_free_years
 
    def calculate_premium(self) -> float:
        age_factor: float
        match self.driver_age:
            case age if age < 25:
                age_factor = 1.25
            case age if age > 60:
                age_factor = 1.10
            case _:
                age_factor = 1.0
        no_claim_discount: int = min(self.claim_free_years * 5, 25)      # percent, capped at 25
        discount_factor: float = 1 - no_claim_discount / 100
        return round(self.sum_insured * self.BASE_RATE * age_factor * discount_factor, 2)
 
    def details(self) -> str:
        return f"driver {self.driver_age}, {self.claim_free_years} claim-free yr"
 
 
class HealthPolicy(Policy):
    PREFIX = "HLT"
    TYPE = "Health"
 
    def __init__(self, policy_number: str, holder: str, sum_insured: float,
                 age: int, members: int, smoker: bool,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        super().__init__(policy_number, holder, sum_insured, status)
        self.age: int = age
        self.members: int = members
        self.smoker: bool = smoker
 
    def calculate_premium(self) -> float:
        rate: float
        if self.age < 30:
            rate = 0.012
        elif self.age <= 45:
            rate = 0.018
        else:
            rate = 0.030
        premium: float = self.sum_insured * rate
        if self.smoker:
            premium *= 1.30                                # smoker loading +30%
        if self.members >= 4:
            premium *= 0.90                                # family discount -10%
        return round(premium, 2)
 
    def details(self) -> str:
        habit: str = "smoker" if self.smoker else "non-smoker"
        return f"age {self.age}, {self.members} member(s), {habit}"
 
 
class TravelPolicy(Policy):
    PREFIX = "TRV"
    TYPE = "Travel"
 
    def __init__(self, policy_number: str, holder: str, sum_insured: float,
                 days: int, region: str, travellers: int,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        super().__init__(policy_number, holder, sum_insured, status)
        self.days: int = days
        self.region: str = region.upper()
        self.travellers: int = travellers
 
    def calculate_premium(self) -> float:
        daily_rate: float
        match self.region:
            case "ASIA":
                daily_rate = 150.0
            case "EUROPE":
                daily_rate = 350.0
            case "USA":
                daily_rate = 500.0
            case _:
                raise ValueError(f"unknown travel region {self.region!r}")
        premium: float = daily_rate * self.days * self.travellers
        if self.days > 30:
            premium *= 0.85                                # long-trip discount -15%
        return round(premium, 2)
 
    def details(self) -> str:
        return f"{self.days} days, {self.region}, {self.travellers} traveller(s)"
