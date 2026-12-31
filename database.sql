-- ============================================================
-- SMART BUDGET MANAGER - PostgreSQL schema (fresh install)
-- ============================================================
-- Use this file for a NEW empty database:
--   1) CREATE DATABASE budget_db;
--   2) psql -U postgres -d budget_db -f database.sql
--
-- Existing databases created with the old schema (users.total_budget)
-- must use migrations/001_monthly_budgets.sql instead. That migration
-- copies the old budget into the new monthly budgets table without
-- deleting any user or expense rows.
-- ============================================================

-- ------------------------------------------------------------
-- TABLE 1: users (single profile, enforced by PRIMARY KEY + CHECK)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER       PRIMARY KEY DEFAULT 1 CHECK (user_id = 1),
    name          VARCHAR(100)  NOT NULL
                  CHECK (char_length(btrim(name)) BETWEEN 1 AND 100),
    age           SMALLINT      NOT NULL CHECK (age BETWEEN 1 AND 120),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------
-- TABLE 2: categories (six fixed categories)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    category_id   SERIAL        PRIMARY KEY,
    category_name VARCHAR(50)   NOT NULL UNIQUE
                  CHECK (char_length(btrim(category_name)) BETWEEN 1 AND 50)
);

-- ------------------------------------------------------------
-- TABLE 3: budgets (one monthly budget per user/year/month)
-- ------------------------------------------------------------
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

-- ------------------------------------------------------------
-- TABLE 4: expenses
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS expenses (
    expense_id    SERIAL        PRIMARY KEY,
    user_id       INTEGER       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    category_id   INTEGER       NOT NULL REFERENCES categories(category_id),
    item          VARCHAR(150)  NOT NULL
                  CHECK (char_length(btrim(item)) BETWEEN 1 AND 150),
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    expense_date  DATE          NOT NULL DEFAULT CURRENT_DATE
                  CHECK (expense_date BETWEEN DATE '2000-01-01' AND DATE '2100-12-31'),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- Indexes for monthly filtering and category lookups
CREATE INDEX IF NOT EXISTS idx_expenses_user      ON expenses(user_id);
CREATE INDEX IF NOT EXISTS idx_expenses_date      ON expenses(expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_category  ON expenses(category_id);

-- ------------------------------------------------------------
-- TRIGGER: keep users.updated_at and budgets.updated_at fresh
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_users_updated_at ON users;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_budgets_updated_at ON budgets;
CREATE TRIGGER trg_budgets_updated_at
    BEFORE UPDATE ON budgets
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ------------------------------------------------------------
-- SEED DATA: fixed categories (safe to run again)
-- ------------------------------------------------------------
INSERT INTO categories (category_name) VALUES
    ('Food'),
    ('Transport'),
    ('Shopping'),
    ('Bills'),
    ('Entertainment'),
    ('Other')
ON CONFLICT (category_name) DO NOTHING;

-- ------------------------------------------------------------
-- VIEW: monthly_summary
-- Correct per-month view: a budget row is compared only with
-- expenses that fall inside that same budget month.
-- ------------------------------------------------------------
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
