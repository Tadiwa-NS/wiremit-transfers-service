"""
main.py  (Task 3)

The API: five endpoints on top of the database.

    GET   /health                      is the service (and its database) up?
    POST  /transfers                   create a transfer
    GET   /transfers/{id}              view one transfer
    PATCH /transfers/{id}/cancel       cancel a PENDING transfer
    GET   /customers/{id}/transfers    list a customer's transfers

Status codes used:
    200 OK            the request worked
    201 Created       a new transfer was saved
    400 Bad Request   the input was invalid (the message says what was wrong)
    404 Not Found     the transfer or customer does not exist
    409 Conflict      the transfer exists but is not PENDING, so cannot be cancelled
    503 Unavailable   the database cannot be reached

Start it locally with:  uvicorn app.main:app --reload
Interactive docs are then at http://localhost:8000/docs
"""

from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import repository
from app.db import connect, get_db
from app.fees import calculate_fee
from app.schemas import MAXIMUM_ID, Transfer, TransferCreate, TransferStatus

app = FastAPI(title="Wiremit Transfers Service", version="1.0.0")

# Short names for two things most endpoints need.
#
# Database: "give this request a database connection" (see get_db in db.py).
# IdInPath: an id taken from the URL. It must be a whole number from 1 up to
#           the largest id the database can store.
Database = Annotated[psycopg.Connection, Depends(get_db)]
IdInPath = Annotated[int, Path(ge=1, le=MAXIMUM_ID)]


# -----------------------------------------------------------------------------
# Error handling
# -----------------------------------------------------------------------------

@app.exception_handler(RequestValidationError)
def invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
    """
    Turn FastAPI's automatic input checks into a 400 with a clear message.

    By default FastAPI answers invalid input with status 422 and a long
    technical list. The brief asks for 400 and a clear message, so we build
    one short sentence per problem, for example:

        {"detail": "amount: must be between 10 and 1000 (USD)"}
    """
    messages = []
    for problem in error.errors():
        # "loc" says where the problem is, e.g. ("body", "amount").
        # We keep the field name and drop the "body" / "query" / "path" part.
        field = ".".join(
            part for part in problem["loc"]
            if isinstance(part, str) and part not in ("body", "query", "path")
        )
        message = problem["msg"].removeprefix("Value error, ")
        messages.append(f"{field}: {message}" if field else message)

    return JSONResponse(status_code=400, content={"detail": "; ".join(messages)})


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request: Request, error: psycopg.OperationalError) -> JSONResponse:
    """
    If the database cannot be reached during any request, answer 503
    ("try again later") instead of a confusing 500 server error.
    The real error is not shown to the caller, as it may contain details
    about our setup.
    """
    return JSONResponse(
        status_code=503, content={"detail": "The database is not available."}
    )


# -----------------------------------------------------------------------------
# GET /health
# -----------------------------------------------------------------------------

@app.get("/health")
def health() -> JSONResponse:
    """
    Report whether the service is healthy.

    A service that is running but cannot reach its database is not healthy,
    so we run the smallest possible query (SELECT 1) to prove the database
    answers.
    """
    try:
        with connect() as db:
            db.execute("SELECT 1")
    except psycopg.Error:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": "The database cannot be reached."},
        )
    return JSONResponse(content={"status": "ok"})


# -----------------------------------------------------------------------------
# POST /transfers
# -----------------------------------------------------------------------------

@app.post("/transfers", status_code=201, response_model=Transfer)
def create_transfer(body: TransferCreate, db: Database):
    """
    Create a new transfer.

    By the time this function runs, FastAPI has already checked the body
    against TransferCreate (schemas.py): all three fields are present, the
    ids are whole numbers, and the amount is between 10 and 1,000.
    What is left are the checks that need the database.
    """
    # Check 1: the customer must exist.
    if not repository.customer_exists(db, body.customer_id):
        raise HTTPException(
            status_code=400,
            detail=f"customerId: customer {body.customer_id} does not exist",
        )

    # Check 2: the recipient must exist AND belong to this customer.
    recipient = repository.get_recipient(db, body.recipient_id)
    if recipient is None:
        raise HTTPException(
            status_code=400,
            detail=f"recipientId: recipient {body.recipient_id} does not exist",
        )
    if recipient["customer_id"] != body.customer_id:
        raise HTTPException(
            status_code=400,
            detail=(
                f"recipientId: recipient {body.recipient_id} does not belong "
                f"to customer {body.customer_id}"
            ),
        )

    # Work out the money using the fixed function from Task 2.
    # The customer pays the amount plus the fee.
    fee = calculate_fee(body.amount)
    total = body.amount + fee

    # Save it as PENDING and return the saved row. FastAPI converts the row
    # into the Transfer shape (response_model above) and sends status 201.
    return repository.create_transfer(
        db, body.customer_id, body.recipient_id, body.amount, fee, total
    )


# -----------------------------------------------------------------------------
# GET /transfers/{id}
# -----------------------------------------------------------------------------

@app.get("/transfers/{transfer_id}", response_model=Transfer)
def get_transfer(transfer_id: IdInPath, db: Database):
    """Return one transfer, or 404 if it does not exist."""
    transfer = repository.get_transfer(db, transfer_id)
    if transfer is None:
        raise HTTPException(
            status_code=404, detail=f"Transfer {transfer_id} was not found."
        )
    return transfer


# -----------------------------------------------------------------------------
# PATCH /transfers/{id}/cancel
# -----------------------------------------------------------------------------

@app.patch("/transfers/{transfer_id}/cancel", response_model=Transfer)
def cancel_transfer(transfer_id: IdInPath, db: Database):
    """
    Cancel a PENDING transfer and return it.

    The cancel itself is one safe database statement (see repository.py).
    If it changed nothing, we look the transfer up to give the right reason:
    404 if it does not exist, 409 if it exists but is not PENDING.
    """
    cancelled = repository.cancel_pending_transfer(db, transfer_id)
    if cancelled is not None:
        return cancelled

    transfer = repository.get_transfer(db, transfer_id)
    if transfer is None:
        raise HTTPException(
            status_code=404, detail=f"Transfer {transfer_id} was not found."
        )
    raise HTTPException(
        status_code=409,
        detail=(
            f"Transfer {transfer_id} is {transfer['status']}. "
            "Only PENDING transfers can be cancelled."
        ),
    )


# -----------------------------------------------------------------------------
# GET /customers/{id}/transfers
# -----------------------------------------------------------------------------

@app.get("/customers/{customer_id}/transfers", response_model=list[Transfer])
def list_customer_transfers(
    customer_id: IdInPath,
    db: Database,
    # Optional filter, e.g. ?status=PENDING. Because the type is
    # TransferStatus, any other value (e.g. ?status=DONE) is rejected with a
    # 400 that lists the allowed values.
    status: Annotated[TransferStatus | None, Query()] = None,
):
    """
    List a customer's transfers, newest first.

    An unknown customer gives 404. A customer who exists but has no
    transfers gives an empty list, which is a different situation.
    """
    if not repository.customer_exists(db, customer_id):
        raise HTTPException(
            status_code=404, detail=f"Customer {customer_id} was not found."
        )

    return repository.list_customer_transfers(
        db, customer_id, status.value if status else None
    )
