"""
test_api.py  (Task 3)

Automated tests for the API endpoints. Run them with:  pytest

Every test receives `client` (see conftest.py), which starts the test from
the sample data in db/seed.sql. Facts from that data used below:

    Customer 1 owns recipients 1 and 2.   Customer 2 owns recipient 3.
    Customer 4 exists but has no transfers.
    Transfer 1 is PENDING.                Transfer 6 is PAID.
"""


# -----------------------------------------------------------------------------
# GET /health
# -----------------------------------------------------------------------------

def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_error_when_database_is_unreachable(client, monkeypatch):
    # Point the service at a port where no database is listening.
    # monkeypatch undoes this change automatically when the test ends.
    monkeypatch.setenv("DB_PORT", "1")

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "error"


# -----------------------------------------------------------------------------
# POST /transfers: valid input
# -----------------------------------------------------------------------------

def test_create_transfer_saves_it_as_pending_with_fee_and_total(client):
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 1, "amount": 100}
    )

    assert response.status_code == 201
    transfer = response.json()
    assert transfer["customerId"] == 1
    assert transfer["recipientId"] == 1
    assert transfer["amount"] == "100.00"
    assert transfer["fee"] == "3.00"        # 3% of 100
    assert transfer["total"] == "103.00"    # amount + fee
    assert transfer["status"] == "PENDING"

    # Prove it was really saved: fetch it back by its id.
    saved = client.get(f"/transfers/{transfer['id']}")
    assert saved.status_code == 200
    assert saved.json() == transfer


def test_create_transfer_applies_the_minimum_fee(client):
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 2, "amount": "50.00"}
    )

    assert response.status_code == 201
    assert response.json()["fee"] == "2.00"     # 3% would be 1.50
    assert response.json()["total"] == "52.00"


def test_create_transfer_accepts_the_smallest_and_largest_amounts(client):
    # The limits themselves (10 and 1,000) are allowed.
    for amount in (10, 1000):
        response = client.post(
            "/transfers", json={"customerId": 1, "recipientId": 1, "amount": amount}
        )
        assert response.status_code == 201


# -----------------------------------------------------------------------------
# POST /transfers: invalid input. Every case must give 400 and a clear message.
# -----------------------------------------------------------------------------

def test_create_transfer_rejects_amount_below_minimum(client):
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 1, "amount": 9.99}
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "amount: must be between 10 and 1000 (USD)"}


def test_create_transfer_rejects_amount_above_maximum(client):
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 1, "amount": 1000.01}
    )

    assert response.status_code == 400
    assert "must be between 10 and 1000" in response.json()["detail"]


def test_create_transfer_rejects_amount_that_is_not_a_number(client):
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 1, "amount": "lots"}
    )

    assert response.status_code == 400
    assert "amount" in response.json()["detail"]


def test_create_transfer_rejects_missing_fields(client):
    response = client.post("/transfers", json={"customerId": 1})

    assert response.status_code == 400
    # The message names each missing field.
    assert "recipientId" in response.json()["detail"]
    assert "amount" in response.json()["detail"]


def test_create_transfer_rejects_unknown_customer(client):
    response = client.post(
        "/transfers", json={"customerId": 999, "recipientId": 1, "amount": 100}
    )

    assert response.status_code == 400
    assert "customer 999 does not exist" in response.json()["detail"]


def test_create_transfer_rejects_recipient_of_another_customer(client):
    # Recipient 3 belongs to customer 2, so customer 1 may not send to them.
    response = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 3, "amount": 100}
    )

    assert response.status_code == 400
    assert "does not belong to customer 1" in response.json()["detail"]


def test_rejected_transfer_is_not_saved(client):
    before = client.get("/customers/1/transfers").json()

    client.post("/transfers", json={"customerId": 1, "recipientId": 3, "amount": 100})

    after = client.get("/customers/1/transfers").json()
    assert after == before


# -----------------------------------------------------------------------------
# GET /transfers/{id}
# -----------------------------------------------------------------------------

def test_get_transfer_returns_the_transfer(client):
    response = client.get("/transfers/1")

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["status"] == "PENDING"


def test_get_transfer_returns_404_when_it_does_not_exist(client):
    response = client.get("/transfers/999")

    assert response.status_code == 404


# -----------------------------------------------------------------------------
# PATCH /transfers/{id}/cancel
# -----------------------------------------------------------------------------

def test_cancel_pending_transfer(client):
    response = client.patch("/transfers/1/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    # And the change was saved.
    assert client.get("/transfers/1").json()["status"] == "CANCELLED"


def test_cancel_returns_409_when_transfer_is_already_paid(client):
    response = client.patch("/transfers/6/cancel")

    assert response.status_code == 409
    # The PAID transfer must be left untouched.
    assert client.get("/transfers/6").json()["status"] == "PAID"


def test_cancel_returns_409_when_transfer_was_already_cancelled(client):
    client.patch("/transfers/1/cancel")             # first cancel works

    response = client.patch("/transfers/1/cancel")  # second one must not

    assert response.status_code == 409


def test_cancel_returns_404_when_transfer_does_not_exist(client):
    response = client.patch("/transfers/999/cancel")

    assert response.status_code == 404


# -----------------------------------------------------------------------------
# GET /customers/{id}/transfers
# -----------------------------------------------------------------------------

def test_list_customer_transfers_newest_first(client):
    response = client.get("/customers/1/transfers")

    assert response.status_code == 200
    transfers = response.json()
    assert len(transfers) == 5
    assert all(transfer["customerId"] == 1 for transfer in transfers)

    # Newest first: the dates must already be in descending order.
    dates = [transfer["createdAt"] for transfer in transfers]
    assert dates == sorted(dates, reverse=True)


def test_new_transfer_appears_first_in_the_list(client):
    created = client.post(
        "/transfers", json={"customerId": 1, "recipientId": 1, "amount": 25}
    ).json()

    transfers = client.get("/customers/1/transfers").json()

    assert transfers[0]["id"] == created["id"]


def test_list_customer_transfers_filtered_by_status(client):
    response = client.get("/customers/1/transfers?status=PENDING")

    assert response.status_code == 200
    transfers = response.json()
    assert len(transfers) == 2
    assert all(transfer["status"] == "PENDING" for transfer in transfers)


def test_list_rejects_an_unknown_status(client):
    response = client.get("/customers/1/transfers?status=DONE")

    assert response.status_code == 400


def test_list_returns_empty_list_for_customer_with_no_transfers(client):
    response = client.get("/customers/4/transfers")

    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_404_for_unknown_customer(client):
    response = client.get("/customers/999/transfers")

    assert response.status_code == 404
