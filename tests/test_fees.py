"""
test_fees.py  (Task 2)

Unit tests for calculate_fee. Run them with:  pytest

A unit test calls one small piece of code with a known input and checks
that the answer is exactly what we expect.
"""

from decimal import Decimal

import pytest

from app.fees import calculate_fee


# -----------------------------------------------------------------------------
# The five cases from the brief. Each row is (amount, expected fee).
# @pytest.mark.parametrize runs the same test once per row, so each case
# passes or fails on its own and shows up separately in the test report.
# -----------------------------------------------------------------------------
@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        ("10.00", "2.00"),      # 3% is 0.30   -> minimum fee applies
        ("50.00", "2.00"),      # 3% is 1.50   -> minimum fee applies
        ("66.67", "2.00"),      # 3% is 2.0001 -> rounds to 2.00
        ("100.00", "3.00"),     # 3% is 3.00
        ("1000.00", "30.00"),   # 3% is 30.00
    ],
)
def test_expected_results_from_the_brief(amount, expected_fee):
    assert calculate_fee(Decimal(amount)) == Decimal(expected_fee)


# -----------------------------------------------------------------------------
# Extra cases. Each one targets a specific bug in the original function.
# -----------------------------------------------------------------------------

def test_fee_is_three_percent_not_thirty():
    # Original bug 1: it multiplied by 0.3 (30%), which gave 60.00 here.
    assert calculate_fee(Decimal("200.00")) == Decimal("6.00")


def test_minimum_fee_is_applied():
    # Original bug 2: "fee == 2" compared instead of assigning, so a small
    # amount was charged less than the USD 2.00 minimum.
    assert calculate_fee(Decimal("20.00")) == Decimal("2.00")


def test_fee_keeps_cents_and_is_not_rounded_to_whole_dollars():
    # Original bug 3: round(fee) turned 7.50 into 8.
    assert calculate_fee(Decimal("250.00")) == Decimal("7.50")


def test_half_a_cent_rounds_up():
    # 3% of 75.50 is 2.265. Half a cent rounds up, so the fee is 2.27.
    assert calculate_fee(Decimal("75.50")) == Decimal("2.27")


def test_first_amount_above_the_minimum_fee():
    # 3% of 67.00 is 2.01: the first "round" amount where 3% beats the minimum.
    assert calculate_fee(Decimal("67.00")) == Decimal("2.01")


def test_result_is_a_decimal_with_two_places():
    # The fee must be exact money (Decimal), never a float, and always show
    # 2 decimal places: "3.00", not "3" or "3.0".
    fee = calculate_fee(Decimal("100"))
    assert isinstance(fee, Decimal)
    assert str(fee) == "3.00"


def test_float_input_is_handled_safely():
    # A float is not the preferred input, but if one arrives it must still
    # give the right answer. 66.67 as a float is really 66.6700000000000017...
    assert calculate_fee(66.67) == Decimal("2.00")
