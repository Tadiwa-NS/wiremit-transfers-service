"""
schemas.py

Describes the shape of the data going in and out of the API.

These classes use Pydantic. When a request arrives, FastAPI uses them to
check the JSON body automatically: wrong types, missing fields and amounts
outside the allowed range are rejected before any of our own code runs.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

# Business rule from the brief: amounts must be between USD 10 and USD 1,000.
MINIMUM_AMOUNT = Decimal("10.00")
MAXIMUM_AMOUNT = Decimal("1000.00")

# The largest id a PostgreSQL BIGINT column can hold. Ids above this are
# rejected as invalid input instead of causing a database error.
MAXIMUM_ID = 9_223_372_036_854_775_807


class TransferStatus(str, Enum):
    """The only four values a transfer's status can have."""

    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ApiModel(BaseModel):
    """
    Shared settings for the models below.

    Python code normally uses snake_case names (customer_id), but the brief
    asks for camelCase in JSON (customerId). The alias generator does that
    conversion for us in both directions.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class TransferCreate(ApiModel):
    """The JSON body for POST /transfers."""

    customer_id: int = Field(ge=1, le=MAXIMUM_ID)
    recipient_id: int = Field(ge=1, le=MAXIMUM_ID)

    # Decimal, not float, so the amount stays exact (see fees.py).
    # decimal_places=2 rejects amounts such as 10.123: there is no such
    # thing as a tenth of a cent.
    amount: Decimal = Field(decimal_places=2)

    @field_validator("amount")
    @classmethod
    def amount_must_be_in_range(cls, amount: Decimal) -> Decimal:
        # Raising ValueError here makes FastAPI reject the request, and the
        # text below is sent back to the caller as the error message.
        if not (MINIMUM_AMOUNT <= amount <= MAXIMUM_AMOUNT):
            raise ValueError("must be between 10 and 1000 (USD)")
        return amount


class Transfer(ApiModel):
    """
    A transfer as returned by the API.

    Money values are sent as strings in the JSON (for example "103.00").
    Many programs read JSON numbers as floats, which would bring back the
    rounding problems we avoided by using Decimal. A string stays exact.
    """

    id: int
    customer_id: int
    recipient_id: int
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: TransferStatus
    created_at: datetime
