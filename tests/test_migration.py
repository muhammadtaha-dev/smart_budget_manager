"""Tests the non-destructive migration from the original schema to monthly budgets.

Uses its own throw-away database (budget_db_test_migration); never touches the
production budget_db database.
"""
import os
from datetime import date
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEST_DB = "budget_db_test_migration"
os.environ["PG_DB"] = TEST_DB
sys.path.insert(0, str(ROOT))

import psycopg2  # noqa: E402
from psycopg2.extras import RealDictCursor  # noqa: E402
import app as app_module  # noqa: E402


old_schema_sql = """
CREATE TABLE users (
    user_id       SERIAL        PRIMARY KEY,
    name          VARCHAR(100)  NOT NULL,
    age           INTEGER       NOT NULL CHECK (age BETWEEN 1 AND 120),
    total_budget  NUMERIC(12,2) NOT NULL CHECK (total_budget >= 0),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE TABLE categories (
    category_id   SERIAL       PRIMARY KEY,
    category_name VARCHAR(50)  NOT NULL UNIQUE
);
CREATE TABLE expenses (
    expense_id    SERIAL        PRIMARY KEY,
    user_id       INTEGER       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    category_id   INTEGER       NOT NULL REFERENCES categories(category_id),
    item          VARCHAR(150)  NOT NULL,
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    expense_date  DATE          NOT NULL DEFAULT CURRENT_DATE,
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_expenses_user ON expenses(user_id);
CREATE INDEX idx_expenses_date ON expenses(expense_date);
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
INSERT INTO categories (category_name) VALUES
    ('Food'), ('Transport'), ('Shopping'), ('Bills'), ('Entertainment'), ('Other');
CREATE OR REPLACE VIEW monthly_summary AS
SELECT u.user_id, u.name, u.total_budget,
       EXTRACT(YEAR FROM e.expense_date)::INT AS year,
       TRIM(TO_CHAR(e.expense_date, 'Month')) AS month,
       COUNT(e.expense_id) AS expense_count,
       COALESCE(SUM(e.amount), 0) AS total_spent,
       u.total_budget - COALESCE(SUM(e.amount), 0) AS remaining
FROM users u
JOIN expenses e ON e.user_id = u.user_id
GROUP BY u.user_id, u.name, u.total_budget,
         EXTRACT(YEAR FROM e.expense_date), TRIM(TO_CHAR(e.expense_date, 'Month'));
"""


def month_bounds(year, month):
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


class MigrationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.DB_CONFIG["dbname"] = TEST_DB
        cls.today = date.today()
        if cls.today.month == 1:
            cls.prev_y, cls.prev_m = cls.today.year - 1, 12
        else:
            cls.prev_y, cls.prev_m = cls.today.year, cls.today.month - 1
        prev_start, _ = month_bounds(cls.prev_y, cls.prev_m)
        cls.prev_date = prev_start
        cls.cur_date = cls.today

        admin_cfg = dict(app_module.DB_CONFIG)
        admin_cfg["dbname"] = "postgres"
        conn = psycopg2.connect(**admin_cfg)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid()",
                    (TEST_DB,),
                )
                cur.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}"')
                cur.execute(f'CREATE DATABASE "{TEST_DB}"')
        finally:
            conn.close()

        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute(old_schema_sql)
                cur.execute(
                    "INSERT INTO users (name, age, total_budget) VALUES ('Legacy User', 30, 5000)"
                )
                cur.execute(
                    "INSERT INTO expenses (user_id, category_id, item, amount, expense_date) "
                    "VALUES (1, 1, 'Old expense', 1200, %s)",
                    (cls.prev_date,),
                )
                cur.execute(
                    "INSERT INTO expenses (user_id, category_id, item, amount, expense_date) "
                    "VALUES (1, 2, 'Current expense', 300, %s)",
                    (cls.cur_date,),
                )
            conn.commit()
        finally:
            conn.close()

    @classmethod
    def tearDownClass(cls):
        admin_cfg = dict(app_module.DB_CONFIG)
        admin_cfg["dbname"] = "postgres"
        conn = psycopg2.connect(**admin_cfg)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid()",
                    (TEST_DB,),
                )
                cur.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}"')
        finally:
            conn.close()

    def run_migration_sql(self):
        sql = (ROOT / "migrations" / "001_monthly_budgets.sql").read_text(encoding="utf-8")
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute(sql)
        finally:
            conn.close()

    def test_migration_preserves_data_and_builds_monthly_schema(self):
        self.run_migration_sql()

        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT user_id, name, age, created_at, updated_at FROM users")
                users = cur.fetchall()
                self.assertEqual(len(users), 1)
                self.assertEqual(users[0]["user_id"], 1)
                self.assertEqual(users[0]["name"], "Legacy User")
                self.assertEqual(users[0]["age"], 30)

                cur.execute("SELECT expense_id, user_id, category_id, item, amount, expense_date FROM expenses ORDER BY expense_id")
                expenses = cur.fetchall()
                self.assertEqual(len(expenses), 2)
                self.assertEqual(expenses[0]["item"], "Old expense")
                self.assertEqual(float(expenses[0]["amount"]), 1200.0)
                self.assertEqual(expenses[0]["expense_date"], self.prev_date)
                self.assertEqual(expenses[1]["item"], "Current expense")
                self.assertEqual(float(expenses[1]["amount"]), 300.0)
                self.assertEqual(expenses[1]["expense_date"], self.cur_date)

                cur.execute("SELECT budget_year, budget_month, amount FROM budgets ORDER BY budget_year, budget_month")
                budgets = {(r["budget_year"], r["budget_month"]): float(r["amount"]) for r in cur.fetchall()}
                self.assertEqual(budgets[(self.prev_y, self.prev_m)], 5000.0)
                self.assertEqual(budgets[(self.today.year, self.today.month)], 5000.0)

                cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'users' ORDER BY ordinal_position")
                columns = [r["column_name"] for r in cur.fetchall()]
                self.assertNotIn("total_budget", columns)
                self.assertEqual(columns, ["user_id", "name", "age", "created_at", "updated_at"])

                cur.execute(
                    "SELECT year, month, budget_amount, expense_count, total_spent, remaining, used_percent "
                    "FROM monthly_summary ORDER BY year, month"
                )
                summary = {(r["year"], r["month"]): r for r in cur.fetchall()}
                prev_summary = summary[(self.prev_y, self.prev_m)]
                self.assertEqual(float(prev_summary["budget_amount"]), 5000.0)
                self.assertEqual(prev_summary["expense_count"], 1)
                self.assertEqual(float(prev_summary["total_spent"]), 1200.0)
                self.assertEqual(float(prev_summary["remaining"]), 3800.0)
                self.assertEqual(float(prev_summary["used_percent"]), 24.0)

                cur_summary = summary[(self.today.year, self.today.month)]
                self.assertEqual(cur_summary["expense_count"], 1)
                self.assertEqual(float(cur_summary["total_spent"]), 300.0)
                self.assertEqual(float(cur_summary["remaining"]), 4700.0)

                cur.execute("SELECT category_name FROM categories ORDER BY category_id")
                self.assertEqual(
                    [r["category_name"] for r in cur.fetchall()],
                    ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"],
                )
        finally:
            conn.close()

    def test_migration_is_rerunnable_and_enforces_single_user(self):
        self.run_migration_sql()
        self.run_migration_sql()  # second run must be safe

        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM users")
                self.assertEqual(cur.fetchone()[0], 1)
                cur.execute("SELECT COUNT(*) FROM expenses")
                self.assertEqual(cur.fetchone()[0], 2)
                cur.execute("SELECT COUNT(*) FROM budgets")
                self.assertEqual(cur.fetchone()[0], 2)
                with self.assertRaises(psycopg2.IntegrityError):
                    cur.execute("INSERT INTO users (name, age) VALUES ('Second', 20)")
                conn.rollback()
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
