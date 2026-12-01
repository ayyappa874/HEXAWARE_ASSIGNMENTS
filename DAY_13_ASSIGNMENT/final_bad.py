TAX_RATE: Final = 0.18 tells type checkers that the name must never be rebound. File checked with mypy:
from typing import Final
 
TAX_RATE: Final = 0.18
 
def apply_tax(amount: float) -> float:
    return amount * (1 + TAX_RATE)
