"""
db.py

Opens connections to the PostgreSQL database.
"""

import psycopg
from psycopg.rows import dict_row

from app.config import database_settings


def connect() -> psycopg.Connection:
    """
    Open a new database connection.

    row_factory=dict_row makes every row come back as a dictionary, for
    example {"id": 1, "status": "PENDING"}, instead of a plain tuple. That
    lets the rest of the code use column names rather than positions.
    """
    return psycopg.connect(**database_settings(), row_factory=dict_row)


def get_db():
    """
    Give one request its own database connection, then clean up afterwards.

    FastAPI calls this for every request that asks for a connection
    (see `Depends(get_db)` in main.py).

    The `with` block does three things for us automatically:
      - if the request finishes normally, it COMMITS (saves) the changes;
      - if the request raises an error, it ROLLS BACK (undoes) the changes,
        so a half-finished transfer is never left in the database;
      - either way, it closes the connection.

    A new connection per request is the simplest correct approach. For heavy
    traffic, the next step would be a connection pool that reuses connections.
    """
    with connect() as connection:
        yield connection
