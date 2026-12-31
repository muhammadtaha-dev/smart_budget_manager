-- ============================================================
-- MIGRATION 001: old single total_budget -> monthly budgets
-- ============================================================
-- For databases created from the ORIGINAL database.sql
-- (users.user_id SERIAL + users.total_budget, 3 tables).
--
-- Safety:
--   * No user, expense or category row is deleted.
--   * No table is dropped or truncated.
--   * Existing users.total_budget is copied into budgets for:
--       (a) every month that already has an expense for that user, and
--       (b) the current month.
--   * Only after the copy is verified, the old duplicated
--     users.total_budget column is removed (its values now live in
--     budgets). A pg_dump backup must exist before running this file.
--   * Single-user rule: exactly one users row (user_id = 1) is allowed.
--   * Run inside one transaction; any error rolls the whole migration back.
-- ============================================================

BEGIN;

-- Fail early if the single-user rule cannot be satisfied safely.
DO $$
BEGIN
    IF (SELECT COUNT(*) FROM users) > 1 THEN
        RAISE EXCEPTION 'Migration stopped: more than one users row exists. This app is single-user; resolve the extra profiles before migrating.';
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE user_id <> 1) THEN
        RAISE EXCEPTION 'Migration stopped: an existing users row has user_id <> 1. Back up and inspect the data before migrating.';
    END IF;
END $$;

-- 1) Monthly budgets table -------------------------------------------------
CREATE TABLE IF NOT EXISTS budgets (
    budget_id     SERIAL        PRIMARY KEY,
    user_id       INTEGER       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    budget_year   SMALLINT      NOT NULL CHECK (budget_year BETWEEN 2000 AND 2100),
    budget_month  SMALLINT      NOT NULL CHECK (budget_month BETWEEN 1 AND 12),
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_budgets_user_period UNIQUE (user_id, budget_year, budget_month)
);

-- 2) Backfill old total_budget into monthly budgets (only once) ------------
DO $$
DECLARE
    zero_budget_users INTEGER;
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'users'
          AND column_name = 'total_budget'
    ) THEN
        SELECT COUNT(*) INTO zero_budget_users
        FROM users
        WHERE total_budget <= 0;

        IF zero_budget_users > 0 THEN
            RAISE EXCEPTION 'Migration stopped: % user(s) have total_budget <= 0. Set a positive monthly budget for them or adjust the migration before continuing.', zero_budget_users;
        END IF;

        INSERT INTO budgets (user_id, budget_year, budget_month, amount)
        SELECT u.user_id, m.budget_year, m.budget_month, u.total_budget
        FROM users u
        JOIN (
            -- months that already contain expenses
            SELECT DISTINCT
                   user_id,
                   EXTRACT(YEAR  FROM expense_date)::SMALLINT AS budget_year,
                   EXTRACT(MONTH FROM expense_date)::SMALLINT AS budget_month
            FROM expenses
            UNION
            -- the current month
            SELECT user_id,
                   EXTRACT(YEAR  FROM CURRENT_DATE)::SMALLINT AS budget_year,
                   EXTRACT(MONTH FROM CURRENT_DATE)::SMALLINT AS budget_month
            FROM users
        ) m ON m.user_id = u.user_id
        ON CONFLICT (user_id, budget_year, budget_month) DO NOTHING;

        -- Verify every user got at least one monthly budget before we
        -- remove the old column that contained the only copy.
        IF EXISTS (
            SELECT 1 FROM users u
            WHERE NOT EXISTS (SELECT 1 FROM budgets b WHERE b.user_id = u.user_id)
        ) THEN
            RAISE EXCEPTION 'Migration stopped: not every user has a budgets row after backfill; old column was not removed.';
        END IF;
    END IF;
END $$;

-- 3) Strengthen constraints and single-user enforcement --------------------
ALTER TABLE users ALTER COLUMN user_id SET DEFAULT 1;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'users_single_profile' AND conrelid = 'users'::regclass) THEN
        ALTER TABLE users ADD CONSTRAINT users_single_profile CHECK (user_id = 1);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'users_name_not_blank' AND conrelid = 'users'::regclass) THEN
        ALTER TABLE users ADD CONSTRAINT users_name_not_blank
            CHECK (char_length(btrim(name)) BETWEEN 1 AND 100);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'categories_name_not_blank' AND conrelid = 'categories'::regclass) THEN
        ALTER TABLE categories ADD CONSTRAINT categories_name_not_blank
            CHECK (char_length(btrim(category_name)) BETWEEN 1 AND 50);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'expenses_item_not_blank' AND conrelid = 'expenses'::regclass) THEN
        ALTER TABLE expenses ADD CONSTRAINT expenses_item_not_blank
            CHECK (char_length(btrim(item)) BETWEEN 1 AND 150);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'expenses_date_range' AND conrelid = 'expenses'::regclass) THEN
        ALTER TABLE expenses ADD CONSTRAINT expenses_date_range
            CHECK (expense_date BETWEEN DATE '2000-01-01' AND DATE '2100-12-31');
    END IF;
END $$;

-- 4) Drop the old view (depends on total_budget), then the old column -------
-- The view is recreated below using the new budgets table.
DROP VIEW IF EXISTS monthly_summary;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'users'
          AND column_name = 'total_budget'
    ) THEN
        ALTER TABLE users DROP COLUMN total_budget;
    END IF;
END $$;

-- 5) Indexes ----------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_expenses_user      ON expenses(user_id);
CREATE INDEX IF NOT EXISTS idx_expenses_date      ON expenses(expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_category  ON expenses(category_id);

-- 6) updated_at trigger for budgets ----------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_budgets_updated_at ON budgets;
CREATE TRIGGER trg_budgets_updated_at
    BEFORE UPDATE ON budgets
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 7) Correct monthly reporting view ----------------------------------------
DROP VIEW IF EXISTS monthly_summary;
CREATE VIEW monthly_summary AS
SELECT
    b.user_id,
    u.name,
    b.budget_year                                   AS year,
    b.budget_month                                  AS month,
    b.amount                                        AS budget_amount,
    COUNT(e.expense_id)                             AS expense_count,
    COALESCE(SUM(e.amount), 0)::NUMERIC(12,2)       AS total_spent,
    (b.amount - COALESCE(SUM(e.amount), 0))::NUMERIC(12,2) AS remaining,
    ROUND(COALESCE(SUM(e.amount), 0) / b.amount * 100, 2) AS used_percent
FROM budgets b
JOIN users u ON u.user_id = b.user_id
LEFT JOIN expenses e
    ON e.user_id = b.user_id
   AND e.expense_date >= make_date(b.budget_year, b.budget_month, 1)
   AND e.expense_date <  (make_date(b.budget_year, b.budget_month, 1) + INTERVAL '1 month')::DATE
GROUP BY
    b.budget_id,
    b.user_id,
    u.name,
    b.budget_year,
    b.budget_month,
    b.amount;

COMMIT;
