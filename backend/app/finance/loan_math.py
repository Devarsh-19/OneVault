from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def monthly_emi(principal: Decimal, apr_pct: Decimal, months: int) -> Decimal:
    """Monthly instalment for a reducing-balance loan, rounded to the paisa."""
    if principal <= 0:
        raise ValueError("principal must be positive")
    if apr_pct < 0:
        raise ValueError("apr_pct cannot be negative")
    if months <= 0:
        raise ValueError("months must be positive")

    if apr_pct == 0:
        emi = principal / months
    else:
        r = apr_pct / 12 / 100  # APR % -> monthly rate as a fraction
        growth = (1 + r) ** months
        emi = principal * r * growth / (growth - 1)

    return emi.quantize(CENT, rounding=ROUND_HALF_UP)
