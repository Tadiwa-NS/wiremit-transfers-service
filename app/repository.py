"""
repository.py

All the SQL the API runs lives in this one file.

Keeping the SQL here, away from the endpoint code in main.py, means each
file has one job: main.py decides WHAT should happen for a request, and
this file knows HOW to read and write the database.

Security note: every query passes its values separately, using %s
placeholders. The values are never glued into the SQL text. This is what
prevents SQL injection attacks.
"""

from decimal import Decimal

from psycopg import Connection

# The columns we return for a transfer, written once and reused below.
TRANSFER_COLUMNS = (
    "id, customer_id, recipient_id, amount, fee, total, status, created_at"
)


def customer_exists(db: Connection, customer_id: int) -> bool:
    row = db.execute(
        "SELECT 1 FROM customers WHERE id = %s", (customer_id,)
    ).fetchone()
    return row is not None


def get_recipient(db: Connection, recipient_id: int) -> dict | None:
    """Return the recipient, or None if there is no recipient with that id."""
    return db.execute(
        "SELECT id, customer_id FROM recipients WHERE id = %s", (recipient_id,)
    ).fetchone()


def create_transfer(
    db: Connection,
    customer_id: int,
    recipient_id: int,
    amount: Decimal,
    fee: Decimal,
    total: Decimal,
) -> dict:
    """
    Save a new transfer as PENDING and return the saved row.

    RETURNING gives us back the row exactly as the database stored it,
    including the id and created_at values that the database filled in.
    """
    return db.execute(
        f"""
        INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
        VALUES (%s, %s, %s, %s, %s, 'PENDING')
        RETURNING {TRANSFER_COLUMNS}
        """,
        (customer_id, recipient_id, amount, fee, total),
    ).fetchone()


def get_transfer(db: Connection, transfer_id: int) -> dict | None:
    """Return one transfer, or None if it does not exist."""
    return db.execute(
        f"SELECT {TRANSFER_COLUMNS} FROM transfers WHERE id = %s", (transfer_id,)
    ).fetchone()


def cancel_pending_transfer(db: Connection, transfer_id: int) -> dict | None:
    """
    Cancel a transfer, but only if it is still PENDING.

    Returns the updated transfer, or None if nothing was changed (the
    transfer does not exist, or it is not PENDING).

    The check ("is it PENDING?") and the change ("make it CANCELLED") happen
    in ONE statement. If we did them as two steps, another request could pay
    the transfer in between, and we would cancel a transfer that had already
    been paid. One statement leaves no gap for that to happen.
    """
    return db.execute(
        f"""
        UPDATE transfers
        SET status = 'CANCELLED'
        WHERE id = %s AND status = 'PENDING'
        RETURNING {TRANSFER_COLUMNS}
        """,
        (transfer_id,),
    ).fetchone()


def list_customer_transfers(
    db: Connection, customer_id: int, status: str | None = None
) -> list[dict]:
    """
    Return a customer's transfers, newest first.

    If `status` is given, only transfers with that status are returned.
    The id is a tie-breaker, so two transfers created at the same instant
    always come back in the same order.
    """
    return db.execute(
        f"""
        SELECT {TRANSFER_COLUMNS}
        FROM transfers
        WHERE customer_id = %(customer_id)s
          -- When no status filter is given, the first half is true and
          -- every status is included.
          AND (%(status)s::text IS NULL OR status = %(status)s)
        ORDER BY created_at DESC, id DESC
        """,
        {"customer_id": customer_id, "status": status},
    ).fetchall()
