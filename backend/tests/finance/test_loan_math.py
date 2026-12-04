from decimal import Decimal

from app.finance.loan_math import monthly_emi


def test_standard_home_loan():
    assert monthly_emi(Decimal("1000000.0"), Decimal("8.5"), 240) == Decimal("8678.23")