-- =============================================================================
-- queries.sql  (Task 1)
-- The three reporting queries asked for in the brief.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- (a) PENDING transfers older than 1 hour, with customer and recipient names.
--
-- Why it matters: a transfer stuck in PENDING for a long time probably needs
-- somebody to look at it. Oldest first, so the most urgent is at the top.
-- -----------------------------------------------------------------------------
SELECT
    t.id            AS transfer_id,
    c.full_name     AS customer_name,
    r.full_name     AS recipient_name,
    t.amount,
    t.created_at
FROM transfers  AS t
JOIN customers  AS c ON c.id = t.customer_id     -- look up the customer's name
JOIN recipients AS r ON r.id = t.recipient_id    -- look up the recipient's name
WHERE t.status = 'PENDING'
  AND t.created_at < now() - INTERVAL '1 hour'   -- created more than 1 hour ago
ORDER BY t.created_at ASC;


-- -----------------------------------------------------------------------------
-- (b) Total amount and total fees per customer for this month, highest first.
--
-- "This month" = from the 1st of the current month up to (not including)
-- the 1st of next month. date_trunc('month', now()) gives the 1st at 00:00.
--
-- Assumption: FAILED and CANCELLED transfers are left out, because no money
-- actually moved for them. PENDING and PAID are counted.
-- -----------------------------------------------------------------------------
SELECT
    c.id            AS customer_id,
    c.full_name     AS customer_name,
    SUM(t.amount)   AS total_amount,
    SUM(t.fee)      AS total_fees
FROM customers AS c
JOIN transfers AS t ON t.customer_id = c.id
WHERE t.created_at >= date_trunc('month', now())
  AND t.created_at <  date_trunc('month', now()) + INTERVAL '1 month'
  AND t.status IN ('PENDING', 'PAID')
GROUP BY c.id, c.full_name                       -- one result row per customer
ORDER BY total_amount DESC;


-- -----------------------------------------------------------------------------
-- (c) Customers who have never sent a transfer.
--
-- NOT EXISTS reads like the question itself: "give me each customer for whom
-- no transfer row exists". Any status counts as having sent a transfer.
-- -----------------------------------------------------------------------------
SELECT
    c.id,
    c.full_name,
    c.email
FROM customers AS c
WHERE NOT EXISTS (
    SELECT 1
    FROM transfers AS t
    WHERE t.customer_id = c.id
)
ORDER BY c.id;
