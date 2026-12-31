"""API, validation, schema and frontend smoke tests.

Runs only against a dedicated test database (budget_db_test). Never touches
the production budget_db database.
"""
import importlib.util
import io
import json
import os
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEST_DB = "budget_db_test"
os.environ["PG_DB"] = TEST_DB
sys.path.insert(0, str(ROOT))

import psycopg2  # noqa: E402
import app as app_module  # noqa: E402


def create_test_database():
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

    test_conn = psycopg2.connect(**app_module.DB_CONFIG)
    try:
        sql = (ROOT / "database.sql").read_text(encoding="utf-8")
        with test_conn.cursor() as cur:
            cur.execute(sql)
        test_conn.commit()
    finally:
        test_conn.close()


def previous_month(today=None):
    today = today or date.today()
    if today.month == 1:
        return today.year - 1, 12
    return today.year, today.month - 1


def month_bounds(year, month):
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return start, end


class AppTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.DB_CONFIG["dbname"] = TEST_DB
        create_test_database()
        cls.app = app_module.app
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()

    def setUp(self):
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM expenses")
                cur.execute("DELETE FROM budgets")
                cur.execute("DELETE FROM users")
            conn.commit()
        finally:
            conn.close()

    def post_json(self, path, payload):
        return self.client.post(path, json=payload)

    def create_profile(self, name="Test User", age=25, budget=1000, year=None, month=None):
        today = date.today()
        payload = {
            "name": name,
            "age": age,
            "monthly_budget": budget,
            "year": today.year if year is None else year,
            "month": today.month if month is None else month,
        }
        return self.post_json("/api/profile", payload)

    def add_expense(self, item="Groceries", amount=50, category="Food", expense_date=None):
        return self.post_json("/api/expenses", {
            "category": category,
            "item": item,
            "amount": amount,
            "expense_date": (expense_date or date.today()).isoformat(),
        })

    # ---------- configuration / static checks ----------

    def test_configuration_has_no_hardcoded_password_or_wildcard_cors(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn('os.environ.get("PG_PASSWORD", "', source)
        self.assertNotIn("CORS(app)", source)
        self.assertIn('_required_env("PG_PASSWORD")', source)
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", gitignore.splitlines())
        self.assertIn("!.env.example", gitignore.splitlines())
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("PG_PASSWORD=change-me", example)
        self.assertTrue((ROOT / ".env").exists())

    def test_missing_pg_password_fails_clearly_without_starting(self):
        with tempfile.TemporaryDirectory(prefix="sbm_nopass_") as tmp:
            copied_app = Path(tmp) / "app.py"
            shutil.copy2(ROOT / "app.py", copied_app)
            env = os.environ.copy()
            env.pop("PG_PASSWORD", None)
            result = subprocess.run(
                [sys.executable, str(copied_app)],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
        self.assertNotEqual(result.returncode, 0, "App should refuse to start without PG_PASSWORD")
        combined = (result.stdout or "") + (result.stderr or "")
        self.assertIn("PG_PASSWORD", combined)
        self.assertNotIn("Traceback", combined)
        # The real local password from .env must never be echoed.
        self.assertNotIn(app_module.DB_CONFIG["password"], combined)

    def test_frontend_served_and_uses_relative_api(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        response.close()
        for element_id in ("monthPicker", "expenseDateInput", "budgetPeriodHint", "monthValue"):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn("const API_BASE_URL = '/api';", html)
        self.assertNotIn("http://127.0.0.1:5000/api", html)
        self.assertNotIn("onrender.com", html)
        self.assertNotIn("setInterval(loadProfile", html)
        self.assertIn("deleteExpenseById", html)
        self.assertIn("expense_date", html)

        # Every getElementById target used in the script exists in the markup.
        js = html[html.index("<script>") + len("<script>"):html.rindex("</script>")]
        import re
        ids = set(re.findall(r"getElementById\('([^']+)'\)", js))
        for element_id in ids:
            self.assertIn(f'id="{element_id}"', html, f"Missing DOM id: {element_id}")

        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as handle:
            handle.write(js)
            tmp_name = handle.name
        try:
            node = subprocess.run(["node", "--check", tmp_name], text=True, capture_output=True)
        finally:
            Path(tmp_name).unlink(missing_ok=True)
        self.assertEqual(node.returncode, 0, node.stderr)

    def test_escape_html_covers_all_special_characters_with_node(self):
        html = (ROOT / "index (1).html").read_text(encoding="utf-8")
        js = html[html.index("<script>") + len("<script>"):html.rindex("</script>")]
        start = js.index("function escapeHtml(value)")
        end = js.index("\n}\n", start) + len("\n}")
        function_src = js[start:end]
        sample = "<img src=x onerror=\"alert('x')\">&'"
        probe = (
            function_src
            + "\nprocess.stdout.write(escapeHtml("
            + json.dumps(sample)
            + "));"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as handle:
            handle.write(probe)
            tmp_name = handle.name
        try:
            result = subprocess.run(["node", tmp_name], text=True, capture_output=True)
        finally:
            Path(tmp_name).unlink(missing_ok=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "&lt;img src=x onerror=&quot;alert(&#39;x&#39;)&quot;&gt;&amp;&#39;",
        )
        self.assertNotIn("<img", result.stdout)

    def test_legacy_console_script_import_has_no_side_effects(self):
        path = ROOT / "BudgetManager(2).py"
        spec = importlib.util.spec_from_file_location("legacy_budget_manager", path)
        module = importlib.util.module_from_spec(spec)
        buf = io.StringIO()
        with redirect_stdout(buf):
            spec.loader.exec_module(module)
        self.assertEqual(buf.getvalue(), "")
        self.assertTrue(hasattr(module, "main"))

    # ---------- profile / monthly budget ----------

    def test_profile_lifecycle_and_monthly_budgets(self):
        today = date.today()
        prev_y, prev_m = previous_month(today)

        response = self.client.get("/api/profile")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "success": True, "user": None,
            "period": {"Year": today.year, "Month": today.month},
        })

        response = self.create_profile("Ali", 25, 1000.50, prev_y, prev_m)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        user = response.get_json()["user"]
        self.assertEqual(user["Name"], "Ali")
        self.assertEqual(user["Age"], 25)
        self.assertEqual(user["Total Budget"], 1000.5)
        self.assertEqual(user["Period"], {"Year": prev_y, "Month": prev_m})
        self.assertEqual(user["Budget Status"]["status"], "ok")

        # Current month has no budget yet, but the profile still exists.
        current = self.client.get("/api/profile").get_json()["user"]
        self.assertEqual(current["Name"], "Ali")
        self.assertIsNone(current["Total Budget"])
        self.assertEqual(current["Budget Status"]["status"], "none")

        # Saving current month adds a separate budget row; previous month is unchanged.
        response = self.create_profile("Ali Updated", 26, 2500, today.year, today.month)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["user"]["Total Budget"], 2500)

        prev_profile = self.client.get(
            f"/api/profile?year={prev_y}&month={prev_m}"
        ).get_json()["user"]
        self.assertEqual(prev_profile["Name"], "Ali Updated")
        self.assertEqual(prev_profile["Age"], 26)
        self.assertEqual(prev_profile["Total Budget"], 1000.5)

        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM users")
                self.assertEqual(cur.fetchone()[0], 1)
                cur.execute("SELECT COUNT(*) FROM budgets")
                self.assertEqual(cur.fetchone()[0], 2)
        finally:
            conn.close()

    def test_concurrent_first_profile_saves_create_exactly_one_user_and_budget(self):
        today = date.today()
        payload = {"name": "Concurrent", "age": 30, "monthly_budget": 500,
                   "year": today.year, "month": today.month}
        results = []
        errors = []
        barrier = threading.Barrier(8)

        def worker(index):
            client = self.app.test_client()
            try:
                barrier.wait(timeout=10)
                name = "Concurrent" if index % 2 == 0 else "Concurrent B"
                body = dict(payload, name=name, monthly_budget=500 + index)
                response = client.post("/api/profile", json=body)
                results.append((response.status_code, response.get_json()))
            except Exception as exc:  # pragma: no cover - surfaced by assertion below
                errors.append(repr(exc))

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(errors, [])
        self.assertEqual([code for code, _ in results], [200] * 8, results)
        self.assertTrue(all(data["success"] for _, data in results))
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*), MIN(user_id), MAX(user_id) FROM users")
                self.assertEqual(cur.fetchone(), (1, 1, 1))
                cur.execute("SELECT COUNT(*), MIN(amount), MAX(amount) FROM budgets WHERE budget_year=%s AND budget_month=%s",
                            (today.year, today.month))
                count, low, high = cur.fetchone()
                self.assertEqual(count, 1)
                self.assertGreaterEqual(low, 500)
                self.assertLessEqual(high, 507)
        finally:
            conn.close()

    def test_profile_validation(self):
        today = date.today()
        valid = {"name": "Ali", "age": 25, "monthly_budget": 1000,
                 "year": today.year, "month": today.month}

        # Missing Content-Type
        response = self.client.post("/api/profile", data=json.dumps(valid))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["success"])

        # Malformed JSON
        response = self.client.post("/api/profile", data="{bad json", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["success"])

        # JSON array instead of object
        response = self.post_json("/api/profile", [1, 2])
        self.assertEqual(response.status_code, 400)

        cases = [
            {"name": ""},
            {"name": "   "},
            {"name": 123},
            {"name": "x" * 101},
            {"age": 0},
            {"age": 121},
            {"age": True},
            {"age": "25"},
            {"age": 25.5},
            {"monthly_budget": 0},
            {"monthly_budget": -5},
            {"monthly_budget": "100"},
            {"monthly_budget": True},
            {"monthly_budget": 10.999},
            {"year": 1999},
            {"year": 2101},
            {"year": 2026, "month": None},
            {"month": 13},
            {"month": 0},
            {"year": "abc"},
        ]
        for override in cases:
            payload = dict(valid)
            payload.update(override)
            response = self.post_json("/api/profile", payload)
            self.assertEqual(response.status_code, 400, f"Expected 400 for {override}: {response.get_data(as_text=True)}")
            data = response.get_json()
            self.assertIsNotNone(data)
            self.assertFalse(data["success"])
            self.assertTrue(data["message"])

        # Missing year+month is allowed and defaults to the current month.
        payload = {k: v for k, v in valid.items() if k not in ("year", "month")}
        response = self.post_json("/api/profile", payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["user"]["Period"], {"Year": today.year, "Month": today.month})

    # ---------- expenses / monthly correctness ----------

    def test_expense_requires_profile(self):
        response = self.add_expense()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["success"], False)

    def test_monthly_expense_filtering_stats_and_status(self):
        today = date.today()
        prev_y, prev_m = previous_month(today)
        prev_start, _ = month_bounds(prev_y, prev_m)
        prev_date = max(prev_start, today - timedelta(days=30))
        if prev_date.month != prev_m:
            prev_date = prev_start

        self.assertEqual(self.create_profile("Ali", 25, 1000, prev_y, prev_m).status_code, 200)
        self.assertEqual(self.create_profile("Ali", 25, 1000, today.year, today.month).status_code, 200)

        # Previous month: 850 -> warning, then +300 = 1150 -> danger.
        r1 = self.add_expense("Rent part", 850, "Bills", prev_date)
        self.assertEqual(r1.status_code, 200, r1.get_data(as_text=True))
        self.assertEqual(r1.get_json()["budget_status"]["status"], "warning")
        self.assertEqual(r1.get_json()["expense"]["Date"], prev_date.isoformat())

        r2 = self.add_expense("Food", 300.25, "Food", prev_date)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json()["budget_status"]["status"], "danger")

        # Current month: 50 -> ok; must not be mixed with previous month.
        r3 = self.add_expense("Metro", 50, "Transport", today)
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json()["budget_status"]["status"], "ok")

        current = self.client.get("/api/profile").get_json()["user"]
        self.assertEqual(current["Total Budget"], 1000.0)
        self.assertEqual(current["Summary"]["Expense Count"], 1)
        self.assertEqual(current["Summary"]["Total Spent"], 50.0)
        self.assertEqual(current["Summary"]["Remaining"], 950.0)
        self.assertEqual(current["Summary"]["Used Percent"], 5.0)
        self.assertEqual(current["Budget Status"]["status"], "ok")
        self.assertEqual([e["Item"] for e in current["Expenses"]], ["Metro"])

        previous = self.client.get(f"/api/profile?year={prev_y}&month={prev_m}").get_json()["user"]
        self.assertEqual(previous["Summary"]["Expense Count"], 2)
        self.assertEqual(previous["Summary"]["Total Spent"], 1150.25)
        self.assertEqual(previous["Summary"]["Remaining"], -150.25)
        self.assertEqual(previous["Budget Status"]["status"], "danger")
        self.assertEqual({e["Item"] for e in previous["Expenses"]}, {"Rent part", "Food"})
        self.assertTrue(all(e["Date"] == prev_date.isoformat() for e in previous["Expenses"]))

        # Filtered and unfiltered expense endpoints.
        all_expenses = self.client.get("/api/expenses").get_json()["expenses"]
        self.assertEqual(len(all_expenses), 3)
        prev_expenses = self.client.get(
            f"/api/expenses?year={prev_y}&month={prev_m}"
        ).get_json()["expenses"]
        self.assertEqual(len(prev_expenses), 2)
        cur_expenses = self.client.get(
            f"/api/expenses?year={today.year}&month={today.month}"
        ).get_json()["expenses"]
        self.assertEqual(len(cur_expenses), 1)

        # The view and profile agree.
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT year, month, budget_amount, expense_count, total_spent, remaining, used_percent "
                    "FROM monthly_summary WHERE year=%s AND month=%s",
                    (prev_y, prev_m),
                )
                row = cur.fetchone()
                self.assertEqual(row[0:2], (prev_y, prev_m))
                self.assertEqual(float(row[2]), 1000.0)
                self.assertEqual(row[3], 2)
                self.assertEqual(float(row[4]), 1150.25)
                self.assertEqual(float(row[5]), -150.25)
        finally:
            conn.close()

    def test_expense_validation(self):
        today = date.today()
        self.create_profile()
        valid = {"category": "Food", "item": "Lunch", "amount": 12.5,
                 "expense_date": today.isoformat()}

        # No JSON / malformed JSON / wrong shape
        self.assertEqual(self.client.post("/api/expenses", data="x").status_code, 400)
        self.assertEqual(self.client.post("/api/expenses", data="{", content_type="application/json").status_code, 400)
        self.assertEqual(self.post_json("/api/expenses", []).status_code, 400)

        cases = [
            {"category": ""},
            {"category": "Unknown"},
            {"category": 1},
            {"item": ""},
            {"item": "   "},
            {"item": "x" * 151},
            {"item": 5},
            {"amount": 0},
            {"amount": -1},
            {"amount": "12.5"},
            {"amount": True},
            {"amount": 1.234},
            {"amount": 10000000000},
            {"expense_date": None},
            {"expense_date": "31-12-2026"},
            {"expense_date": "2026-02-30"},
            {"expense_date": "1999-12-31"},
            {"expense_date": (today + timedelta(days=1)).isoformat()},
            {"expense_date": "abc"},
        ]
        for override in cases:
            payload = dict(valid)
            payload.update(override)
            response = self.post_json("/api/expenses", payload)
            self.assertEqual(response.status_code, 400, f"Expected 400 for {override}: {response.get_data(as_text=True)}")
            self.assertFalse(response.get_json()["success"])
            self.assertTrue(response.get_json()["message"])

        # Invalid period query params
        for query in ("year=2026", "month=12", "year=abc&month=12", "year=2026&month=13", "year=1999&month=1"):
            response = self.client.get(f"/api/expenses?{query}")
            self.assertEqual(response.status_code, 400, query)
            self.assertFalse(response.get_json()["success"])
            response = self.client.get(f"/api/profile?{query}")
            self.assertEqual(response.status_code, 400, query)

        # Whitespace is trimmed and stored cleanly.
        payload = dict(valid)
        payload["item"] = "  Lunch  "
        response = self.post_json("/api/expenses", payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["expense"]["Item"], "Lunch")

    # ---------- delete by ID / clear ----------

    def test_delete_by_id_and_clear_scope(self):
        today = date.today()
        prev_y, prev_m = previous_month(today)
        self.create_profile(year=today.year, month=today.month)
        self.create_profile(year=prev_y, month=prev_m)

        prev_day = month_bounds(prev_y, prev_m)[0]
        first = self.add_expense("Old one", 10, "Food", prev_day).get_json()["expense"]
        second = self.add_expense("Old two", 20, "Food", prev_day).get_json()["expense"]
        current = self.add_expense("Current", 30, "Food", today).get_json()["expense"]

        # Deleting a non-existent ID or bad IDs returns JSON 404.
        for bad in (999999, 0):
            response = self.client.delete(f"/api/expenses/{bad}")
            self.assertEqual(response.status_code, 404)
            self.assertFalse(response.get_json()["success"])
        response = self.client.delete("/api/expenses/not-a-number")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["success"])

        # Delete by real ID removes only that row.
        response = self.client.delete(f"/api/expenses/{first['Id']}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["deleted_id"], first["Id"])
        second_delete = self.client.delete(f"/api/expenses/{first['Id']}")
        self.assertEqual(second_delete.status_code, 404)
        remaining = self.client.get("/api/expenses").get_json()["expenses"]
        self.assertEqual({e["Id"] for e in remaining}, {second["Id"], current["Id"]})

        # Clear requires both year and month if either is present.
        for query in ("year=2026", "month=12"):
            response = self.client.delete(f"/api/expenses/clear?{query}")
            self.assertEqual(response.status_code, 400)

        # Clear selected month only.
        response = self.client.delete(f"/api/expenses/clear?year={prev_y}&month={prev_m}")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["deleted"], 1)
        self.assertEqual(body["scope"], "month")
        self.assertEqual([e["Id"] for e in self.client.get("/api/expenses").get_json()["expenses"]], [current["Id"]])

        # Clear all when no period is supplied.
        response = self.client.delete("/api/expenses/clear")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["scope"], "all")
        self.assertEqual(self.client.get("/api/expenses").get_json()["expenses"], [])

    # ---------- schema constraints ----------

    def test_database_constraints(self):
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                def assert_rejected(statement):
                    cur.execute("SAVEPOINT sp")
                    try:
                        with self.assertRaises((psycopg2.IntegrityError, psycopg2.DataError), msg=statement):
                            cur.execute(statement)
                    finally:
                        cur.execute("ROLLBACK TO SAVEPOINT sp")

                cur.execute("INSERT INTO users (name, age) VALUES ('Valid', 30)")
                cur.execute("SELECT user_id FROM users")
                self.assertEqual(cur.fetchone()[0], 1)

                # Single-user rule and users checks
                assert_rejected("INSERT INTO users (name, age) VALUES ('Second', 30)")
                assert_rejected("INSERT INTO users (user_id, name, age) VALUES (2, 'Second', 30)")
                assert_rejected("INSERT INTO users (name, age) VALUES ('   ', 30)")
                assert_rejected("INSERT INTO users (name, age) VALUES ('Bad age', 121)")
                assert_rejected("INSERT INTO users (name, age) VALUES ('" + "x" * 101 + "', 30)")

                # Monthly budget checks
                cur.execute("INSERT INTO budgets (user_id, budget_year, budget_month, amount) VALUES (1, 2026, 12, 100)")
                assert_rejected("INSERT INTO budgets (user_id, budget_year, budget_month, amount) VALUES (1, 2026, 12, 200)")
                assert_rejected("INSERT INTO budgets (user_id, budget_year, budget_month, amount) VALUES (1, 2026, 11, 0)")
                assert_rejected("INSERT INTO budgets (user_id, budget_year, budget_month, amount) VALUES (1, 2026, 13, 100)")
                assert_rejected("INSERT INTO budgets (user_id, budget_year, budget_month, amount) VALUES (1, 1999, 12, 100)")

                # Expense checks
                cur.execute(
                    "INSERT INTO expenses (user_id, category_id, item, amount, expense_date) "
                    "VALUES (1, 1, 'Lunch', 10, DATE '2026-12-01')"
                )
                assert_rejected("INSERT INTO expenses (user_id, category_id, item, amount, expense_date) VALUES (1, 1, '   ', 10, CURRENT_DATE)")
                assert_rejected("INSERT INTO expenses (user_id, category_id, item, amount, expense_date) VALUES (1, 1, 'Bad', 0, CURRENT_DATE)")
                assert_rejected("INSERT INTO expenses (user_id, category_id, item, amount, expense_date) VALUES (1, 1, 'Bad', 10, DATE '1999-12-31')")
                assert_rejected("INSERT INTO expenses (user_id, category_id, item, amount, expense_date) VALUES (1, 999, 'Bad FK', 10, CURRENT_DATE)")
                conn.rollback()
        finally:
            conn.close()

    # ---------- error handling / connection reliability ----------

    def test_database_unavailable_returns_json_500(self):
        original = dict(app_module.DB_CONFIG)
        try:
            app_module.DB_CONFIG["host"] = "127.0.0.1"
            app_module.DB_CONFIG["port"] = 1
            response = self.client.get("/api/profile")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.content_type.split(";")[0], "application/json")
            data = response.get_json()
            self.assertFalse(data["success"])
            self.assertIn("Database error", data["message"])
            self.assertNotIn("Traceback", response.get_data(as_text=True))
        finally:
            app_module.DB_CONFIG.clear()
            app_module.DB_CONFIG.update(original)

    def test_http_errors_are_json_for_api(self):
        response = self.client.get("/api/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.content_type.split(";")[0], "application/json")
        self.assertFalse(response.get_json()["success"])

        response = self.client.put("/api/profile", json={})
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.content_type.split(";")[0], "application/json")
        self.assertFalse(response.get_json()["success"])

    def test_repeated_requests_do_not_leak_connections(self):
        self.create_profile()
        conn = psycopg2.connect(**app_module.DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM pg_stat_activity WHERE datname = %s AND application_name = 'smart_budget_manager'", (TEST_DB,))
                before = cur.fetchone()[0]
            for _ in range(25):
                self.assertEqual(self.client.get("/api/profile").status_code, 200)
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM pg_stat_activity WHERE datname = %s AND application_name = 'smart_budget_manager'", (TEST_DB,))
                after = cur.fetchone()[0]
            self.assertLessEqual(after, before + 1)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
