import importlib
from decimal import Decimal

import pytest

from app.finance import loan_math
from app.finance.loan_math import monthly_emi


def test_standard_home_loan():
    assert monthly_emi(Decimal("1000000.0"), Decimal("8.5"), 240) == Decimal("8678.23")


def test_personal_loan_matches_excel_pmt():
    # Excel: =PMT(12%/12, 36, -100000) -> 3321.43
    assert monthly_emi(Decimal(100000), Decimal(12), 36) == Decimal("3321.43")


def test_zero_interest_is_principal_split_evenly():
    # No-cost EMI on a phone: 0% is valid, not an error
    assert monthly_emi(Decimal(120000), Decimal(0), 12) == Decimal("10000.00")


def test_rounds_half_up_not_bankers():
    # 1.00 / 8 = 0.125 exactly. Banks round to 0.13; Python's round() gives 0.12
    assert monthly_emi(Decimal("1.00"), Decimal(0), 8) == Decimal("0.13")


def test_result_is_decimal_with_two_places():
    result = monthly_emi(Decimal(1000000), Decimal("8.5"), 240)
    assert isinstance(result, Decimal)
    assert result.as_tuple().exponent == -2


@pytest.mark.parametrize(
    ("principal", "apr_pct", "months"),
    [
        (Decimal(0), Decimal(12), 12),  # zero principal
        (Decimal(-5000), Decimal(12), 12),  # negative principal
        (Decimal(100000), Decimal(-1), 12),  # negative rate
        (Decimal(100000), Decimal(12), 0),  # zero months
        (Decimal(100000), Decimal(12), -3),  # negative months
    ],
)
def test_invalid_inputs_raise_value_error(principal, apr_pct, months):
    with pytest.raises(ValueError):
        monthly_emi(principal, apr_pct, months)


def test_importing_module_prints_nothing(capsys):
    # Library code must not run anything at import time
    importlib.reload(loan_math)
    assert capsys.readouterr().out == ""
