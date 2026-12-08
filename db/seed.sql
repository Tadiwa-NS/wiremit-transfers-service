-- =============================================================================
-- seed.sql  (Task 1)
-- Sample data: 4 customers, 5 recipients and 12 transfers.
--
-- All names and emails are made up. No real customer data is used.
-- Run this once, on an empty database, after schema.sql.
--
-- Dates are written relative to "now" (for example: now() - 3 hours).
-- That way the queries in queries.sql always return results, whatever day
-- the database is created on.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Customers. Ids are written out so the rows below can refer to them.
-- Customer 4 (Rudo) has no transfers on purpose: she is the answer to
-- query (c), "customers who have never sent a transfer".
-- -----------------------------------------------------------------------------
INSERT INTO customers (id, full_name, email) VALUES
    (1, 'Tariro Moyo',    'tariro.moyo@example.com'),
    (2, 'Farai Ndlovu',   'farai.ndlovu@example.com'),
    (3, 'Chipo Dube',     'chipo.dube@example.com'),
    (4, 'Rudo Chikwanha', 'rudo.chikwanha@example.com');


-- -----------------------------------------------------------------------------
-- Recipients. Each one belongs to the customer in the customer_id column.
-- -----------------------------------------------------------------------------
INSERT INTO recipients (id, customer_id, full_name, country) VALUES
    (1, 1, 'Nyasha Moyo',    'Zimbabwe'),
    (2, 1, 'Tendai Sibanda', 'South Africa'),
    (3, 2, 'Kudzai Ndlovu',  'Zimbabwe'),
    (4, 3, 'Blessing Dube',  'Zambia'),
    (5, 4, 'Simba Chikwanha','Zimbabwe');


-- -----------------------------------------------------------------------------
-- Transfers. Fee = 3% of the amount, with a minimum of USD 2.00.
-- Total = amount + fee. A mix of all four statuses and of dates.
-- -----------------------------------------------------------------------------
INSERT INTO transfers
    (customer_id, recipient_id, amount,  fee,   total,   status,      created_at)
VALUES
    -- PENDING and older than 1 hour: these show up in query (a).
    (1, 1,  100.00,  3.00,  103.00, 'PENDING',   now() - INTERVAL '3 hours'),
    (2, 3,   50.00,  2.00,   52.00, 'PENDING',   now() - INTERVAL '90 minutes'),
    (3, 4,  250.00,  7.50,  257.50, 'PENDING',   now() - INTERVAL '2 days'),

    -- PENDING but only a few minutes old: must NOT show up in query (a).
    (1, 2,   66.67,  2.00,   68.67, 'PENDING',   now() - INTERVAL '10 minutes'),
    (2, 3,  300.00,  9.00,  309.00, 'PENDING',   now() - INTERVAL '25 minutes'),

    -- PAID, recent.
    (1, 1, 1000.00, 30.00, 1030.00, 'PAID',      now() - INTERVAL '5 hours'),
    (2, 3,  120.00,  3.60,  123.60, 'PAID',      now() - INTERVAL '4 hours'),
    (3, 4,   10.00,  2.00,   12.00, 'PAID',      now() - INTERVAL '30 minutes'),

    -- FAILED and CANCELLED, recent.
    (1, 2,   80.00,  2.40,   82.40, 'FAILED',    now() - INTERVAL '6 hours'),
    (3, 4,  500.00, 15.00,  515.00, 'CANCELLED', now() - INTERVAL '2 hours'),

    -- Old transfers from earlier months: must NOT count in query (b).
    (1, 1,  150.00,  4.50,  154.50, 'PAID',      now() - INTERVAL '40 days'),
    (2, 3,   45.00,  2.00,   47.00, 'PAID',      now() - INTERVAL '70 days');


-- -----------------------------------------------------------------------------
-- We typed the customer and recipient ids ourselves above, so the automatic
-- id counters still think the next id is 1. Move each counter past the
-- highest id in use, so the next row the API inserts gets a fresh id.
-- -----------------------------------------------------------------------------
SELECT setval(pg_get_serial_sequence('customers',  'id'), (SELECT max(id) FROM customers));
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT max(id) FROM recipients));
