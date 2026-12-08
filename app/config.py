"""
config.py

Reads the database settings from environment variables.

Why environment variables? Settings such as passwords must not be written in
the code, because the code is public. Instead, each place the service runs
(your laptop, Docker, the CI pipeline) supplies its own values from outside.
"""

import os

from dotenv import load_dotenv

# For local development: if a file called .env exists, load its values as
# environment variables. Real environment variables always win over the file,
# so Docker and CI can still supply their own values.
# The .env file is listed in .gitignore, so it is never committed.
load_dotenv()


def database_settings() -> dict:
    """
    Return the settings needed to connect to PostgreSQL.

    The values are read every time this is called (not once at start-up),
    which lets the tests point the service at a separate test database.
    """
    return {
        "host": os.environ.get("DB_HOST", "localhost"),
        "port": os.environ.get("DB_PORT", "5432"),
        "dbname": os.environ.get("DB_NAME", "wiremit"),
        "user": os.environ.get("DB_USER", "wiremit"),
        # No default for the password on purpose: it must come from outside.
        "password": os.environ.get("DB_PASSWORD"),
        # Give up after 3 seconds if the database does not answer, so a
        # request fails quickly instead of hanging.
        "connect_timeout": 3,
    }
