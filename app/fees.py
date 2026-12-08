"""
fees.py  (Task 2)

Works out the fee Wiremit charges on a transfer.

Rule from the brief: the fee is 3% of the amount, with a minimum of USD 2.00.

The original function had four problems. Each one is fixed below:

    def calculate_fee(amount):
        fee = amount * 0.3      # 1. 0.3 is 30%, not 3%. It should be 0.03.
        if fee < 2:
            fee == 2            # 2. "==" only COMPARES. It never sets the fee
                                #    to 2, so the minimum fee was never applied.
        return round(fee)       # 3. round(fee) rounds to a whole dollar, so
                                #    7.50 became 8. Money needs 2 decimal places.
                                # 4. It used floats for money (see below).
"""

from decimal import ROUND_HALF_UP, Decimal

# Why Decimal and not float?
# A float cannot store most decimal fractions exactly. For example, in Python
# 0.1 + 0.2 gives 0.30000000000000004. Those tiny errors are not acceptable
# for money. Decimal stores the exact digits we give it, like a calculator.
#
# The numbers are written as strings ("0.03") on purpose. Decimal(0.03) would
# first build an inexact float and then copy its error into the Decimal.

# The business rules live here as named values, so they are easy to find and
# change, and the code below reads like the rule in the brief.
FEE_RATE = Decimal("0.03")      # 3%
MINIMUM_FEE = Decimal("2.00")   # USD 2.00
ONE_CENT = Decimal("0.01")      # we round to this: 2 decimal places


def calculate_fee(amount) -> Decimal:
    """
    Return the fee for a transfer amount, in USD, as a Decimal with 2 places.

    `amount` can be a Decimal, an int or a string such as "66.67".
    A float also works, but Decimal or string is preferred.

    Examples:
        calculate_fee("100.00")  -> Decimal("3.00")   (3% of 100)
        calculate_fee("50.00")   -> Decimal("2.00")   (3% is 1.50, so the minimum applies)

    This function only does the fee maths. Checking that the amount is
    between USD 10 and USD 1,000 is the API's job (Task 3).
    """
    # Convert to Decimal. Going through str() means a float like 66.67 becomes
    # exactly Decimal("66.67") and not 66.6700000000000017...
    amount = Decimal(str(amount))

    # Fix 1: multiply by 3%, not 30%.
    fee = amount * FEE_RATE

    # Fix 3: round to cents, not whole dollars.
    # ROUND_HALF_UP is the rounding people expect: 2.265 becomes 2.27.
    # (Python's built-in round() uses "banker's rounding", where 2.265 could
    # become 2.26. That is surprising on a receipt, so we choose explicitly.)
    fee = fee.quantize(ONE_CENT, rounding=ROUND_HALF_UP)

    # Fix 2: actually apply the minimum fee.
    # max() returns the larger of the two, so the fee can never be below 2.00.
    return max(fee, MINIMUM_FEE)
