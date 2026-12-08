# Wiremit Transfers Service

A small service for sending money in USD to saved recipients. It is my submission for the Wiremit Graduate Trainee (Engineering) take-home practical.

- **Fee:** 3% of the amount, with a minimum of USD 2.00. The customer pays the amount plus the fee.
- **Limits:** amounts must be between USD 10 and USD 1,000.
- **Built with:** Python (FastAPI), PostgreSQL, pytest, Docker Compose and GitHub Actions.

## Start the service

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.

```bash
cp .env.example .env          # one-time: create your settings file
docker compose up --build     # start the API and the database
```

On Windows PowerShell, use `copy .env.example .env` for the first line.

The first start creates the tables and loads the sample data. When it is ready:

| What | Where |
|---|---|
| Health check | http://localhost:8000/health |
| Interactive API docs, where you can try every endpoint | http://localhost:8000/docs |

To stop, press `Ctrl+C`. To wipe the data and start completely fresh, run `docker compose down -v`.

## Try it

```bash
# Create a transfer: returns 201, with fee 3.00 and total 103.00
curl -X POST http://localhost:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 100}'

# Invalid: amount too small, returns 400 with a clear message
curl -X POST http://localhost:8000/transfers \
  -H "Content-Type: application/json" \
  -d '{"customerId": 1, "recipientId": 1, "amount": 5}'

# View a transfer
curl http://localhost:8000/transfers/1

# Cancel a PENDING transfer (a second attempt returns 409)
curl -X PATCH http://localhost:8000/transfers/1/cancel

# List a customer's transfers, newest first, with an optional status filter
curl "http://localhost:8000/customers/1/transfers?status=PENDING"
```

| Endpoint | Success | Errors |
|---|---|---|
| `GET /health` | 200 `{"status": "ok"}` | 503 if the database cannot be reached |
| `POST /transfers` | 201 with the new transfer | 400 with a clear message |
| `GET /transfers/{id}` | 200 | 404 |
| `PATCH /transfers/{id}/cancel` | 200 with the cancelled transfer | 404, or 409 if it is not PENDING |
| `GET /customers/{id}/transfers` | 200 with a list | 404 for an unknown customer, 400 for an unknown status |

## Run the three SQL queries

With the service running:

```bash
docker compose exec db psql -U wiremit -d wiremit -f /queries.sql
```

This prints, in order: (a) PENDING transfers older than 1 hour, (b) total amount and fees per customer this month, and (c) customers who have never sent a transfer.

## Run the tests

The API tests use a real PostgreSQL database, so start the database first. They work in a separate database called `wiremit_test`, so they never change the data you see in the running service.

```bash
docker compose up -d db                  # start only the database
python3 -m venv .venv                    # one-time: create a Python environment
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -v
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\pytest`.

There are 36 tests: 12 for the fee calculation and 24 for the API endpoints, including 8 for invalid input. The same tests run automatically on every push through GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)), along with a second job that builds the Docker image and checks that the service starts healthy.

## Project layout

```
db/
  schema.sql          Task 1: tables, keys and constraints
  seed.sql            Task 1: sample data
  queries.sql         Task 1: the three queries
app/
  fees.py             Task 2: the fixed fee calculation
  main.py             Task 3: the five endpoints and error handling
  schemas.py          the shape of requests and responses, and input checks
  repository.py       all the SQL the API runs
  db.py               database connections
  config.py           settings read from environment variables
tests/
  test_fees.py        unit tests for the fee calculation
  test_api.py         endpoint tests
  conftest.py         test set-up (separate test database)
Dockerfile            Task 4: builds the API image
docker-compose.yml    Task 4: starts the API and database together
.env.example          Task 4: example settings (no real passwords)
.github/workflows/    Task 4: CI pipeline
```

## Where I focused and why

I focused on the **backend and the data layer**: the database schema, the fee calculation and the API. This is a service that moves money, so I put most of my time into making sure wrong data cannot get in and that every rule is tested.

- **Rules are enforced twice.** The API checks the input and gives a clear message. The database also enforces the same rules with constraints, so bad data is rejected even if the API has a bug.
- **Money is never a float.** Amounts use `Decimal` in Python and `NUMERIC(10, 2)` in PostgreSQL, so cents are always exact.
- **Tests use a real database.** They prove the SQL and the constraints work, not just the Python code.

I kept the Docker and CI setup simple but complete. I did not build a web or mobile front end.

## Assumptions

The brief left a few things open. These are the choices I made:

1. **Unknown customer or recipient on `POST /transfers` returns 400**, not 404, because the brief says invalid input returns 400.
2. **Unknown customer on `GET /customers/{id}/transfers` returns 404.** A customer who exists but has no transfers returns an empty list.
3. **Query (b) counts only PENDING and PAID transfers.** FAILED and CANCELLED are left out because no money moved.
4. **"This month" uses Harare time**, since that is where the business is. The database time zone is set to `Africa/Harare`.
5. **Fees round half up to the nearest cent.** For example, 3% of 75.50 is 2.265, which becomes 2.27.
6. **Amounts can have at most 2 decimal places.** An amount such as 10.123 is rejected.
7. **Money is returned as text in JSON**, for example `"103.00"`, so that clients do not turn it into an inexact float.
8. **Recipients have a name and a country only.** Real payout details were outside the brief.

## The fee bug (Task 2)

The original function had four problems:

| Problem | Fix |
|---|---|
| `amount * 0.3` charges 30%, not 3% | Multiply by 0.03 |
| `fee == 2` compares instead of assigning, so the minimum was never applied | `max(fee, MINIMUM_FEE)` |
| `round(fee)` rounds to whole dollars, so 7.50 became 8 | Round to 2 decimal places |
| Floats cannot store money exactly | Use `Decimal` |

## Not finished, and what I would do next

Everything in Tasks 1 to 4 is done. These are things I left out on purpose to stay within the time limit, in the order I would add them:

1. **Login and permissions.** Right now anyone can create or cancel a transfer for any customer.
2. **Protection against duplicate requests.** If a customer's app sends the same `POST /transfers` twice, two transfers are created. An idempotency key would prevent this.
3. **A way to mark transfers PAID or FAILED.** Today only the sample data has those statuses.
4. **Paging on the list endpoint**, so a customer with thousands of transfers does not get them all at once.
5. **A connection pool.** The API opens a new database connection for each request, which is simple but slow under heavy traffic.
6. **Database migrations** (for example with Alembic), so the schema can change safely after launch.
7. **An audit trail** recording who changed a transfer's status and when.
