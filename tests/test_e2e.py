"""Full end-to-end pass against a real Flask server and throw-away test DB.

Checks every endpoint with valid and invalid input, month isolation, add/delete,
restart persistence and the browser-rendered frontend (headless Chrome).
"""
from datetime import date, timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("PG_DB", "budget_db_test_e2e")
TEST_DB = "budget_db_test_e2e"
PORT = 5057
BASE_URL = f"http://127.0.0.1:{PORT}"

import psycopg2  # noqa: E402
import app as app_module  # noqa: E402


def previous_month(today):
    return (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)


def month_bounds(year, month):
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def recreate_test_db():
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

    test_cfg = dict(app_module.DB_CONFIG)
    test_cfg["dbname"] = TEST_DB
    conn = psycopg2.connect(**test_cfg)
    try:
        with conn.cursor() as cur:
            cur.execute((ROOT / "database.sql").read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def drop_test_db():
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


def http_request(method, path, payload=None, raw_body=None, content_type="application/json"):
    url = BASE_URL + path
    data = None
    headers = {}
    if raw_body is not None:
        data = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
        headers["Content-Type"] = content_type
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8")
            status = response.status
            resp_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        status = error.code
        resp_type = error.headers.get("Content-Type", "")
    parsed = None
    if body:
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = None
    return status, resp_type, parsed, body


class E2ETestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.DB_CONFIG["dbname"] = TEST_DB
        recreate_test_db()
        cls.server = None
        cls.log_path = Path(tempfile.gettempdir()) / "sbm_e2e_server.log"

    @classmethod
    def tearDownClass(cls):
        cls.stop_server()
        drop_test_db()

    @classmethod
    def start_server(cls):
        env = os.environ.copy()
        env["PG_DB"] = TEST_DB
        env["PORT"] = str(PORT)
        env["FLASK_HOST"] = "127.0.0.1"
        env["PYTHONUNBUFFERED"] = "1"
        log_file = open(cls.log_path, "w", encoding="utf-8")
        cls.server = subprocess.Popen(
            [sys.executable, str(ROOT / "app.py")],
            cwd=str(ROOT),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        cls.log_file = log_file
        deadline = time.time() + 15
        while time.time() < deadline:
            if cls.server.poll() is not None:
                log_file.flush()
                log = cls.log_path.read_text(encoding="utf-8", errors="replace")
                raise AssertionError(f"Server exited early with {cls.server.returncode}:\n{log[-2000:]}")
            try:
                with urllib.request.urlopen(BASE_URL + "/", timeout=1) as response:
                    if response.status == 200:
                        return
            except Exception:
                time.sleep(0.2)
        raise AssertionError("Server did not become ready in time")

    @classmethod
    def stop_server(cls):
        if cls.server is not None:
            cls.server.terminate()
            try:
                cls.server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                cls.server.kill()
                cls.server.wait(timeout=5)
            cls.server = None
        if getattr(cls, "log_file", None):
            try:
                cls.log_file.close()
            except Exception:
                pass
            cls.log_file = None

    def assert_json(self, result, expected_status, success=None):
        status, content_type, data, body = result
        self.assertEqual(status, expected_status, f"Unexpected status; body={body[:500]}")
        self.assertIn("application/json", content_type, f"Not JSON: {body[:300]}")
        self.assertIsInstance(data, dict, f"JSON body missing: {body[:300]}")
        if success is not None:
            self.assertEqual(data.get("success"), success, body[:500])
        return data

    def test_full_end_to_end_pass(self):
        today = date.today()
        prev_y, prev_m = previous_month(today)
        prev_start, _ = month_bounds(prev_y, prev_m)
        prev_date = prev_start.isoformat()
        today_s = today.isoformat()
        self.start_server()

        # 1) Frontend served
        status, content_type, _, html = http_request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Smart Budget Manager", html)
        self.assertIn("id=\"monthPicker\"", html)
        self.assertIn("id=\"expenseDateInput\"", html)
        self.assertIn("const API_BASE_URL = '/api';", html)

        # 2) Empty state
        data = self.assert_json(http_request("GET", "/api/profile"), 200, True)
        self.assertIsNone(data["user"])
        data = self.assert_json(http_request("GET", "/api/expenses"), 200, True)
        self.assertEqual(data["expenses"], [])

        # 3) Invalid profile requests
        self.assert_json(
            http_request("POST", "/api/profile", raw_body="name=x", content_type="text/plain"),
            400, False,
        )
        self.assert_json(
            http_request("POST", "/api/profile", raw_body="{broken", content_type="application/json"),
            400, False,
        )
        self.assert_json(http_request("POST", "/api/profile", payload={}), 400, False)
        for invalid in (
            {"name": "   ", "age": 20, "monthly_budget": 100, "year": prev_y, "month": prev_m},
            {"name": "Ali", "age": 0, "monthly_budget": 100, "year": prev_y, "month": prev_m},
            {"name": "Ali", "age": 20, "monthly_budget": 0, "year": prev_y, "month": prev_m},
            {"name": "Ali", "age": 20, "monthly_budget": 100, "year": prev_y, "month": 13},
        ):
            self.assert_json(http_request("POST", "/api/profile", payload=invalid), 400, False)

        # 4) Expense before profile
        data = self.assert_json(
            http_request("POST", "/api/expenses", payload={
                "category": "Food", "item": "Lunch", "amount": 10, "expense_date": today_s
            }),
            400, False,
        )
        self.assertIn("profile", data["message"].lower())

        # 5) Create profile + previous month budget, then add current month budget
        data = self.assert_json(
            http_request("POST", "/api/profile", payload={
                "name": "E2E User", "age": 22, "monthly_budget": 1000.50,
                "year": prev_y, "month": prev_m,
            }),
            200, True,
        )
        self.assertEqual(data["user"]["Total Budget"], 1000.5)
        self.assertEqual(data["user"]["Period"], {"Year": prev_y, "Month": prev_m})

        data = self.assert_json(
            http_request("POST", "/api/profile", payload={
                "name": "E2E User", "age": 23, "monthly_budget": 2000,
                "year": today.year, "month": today.month,
            }),
            200, True,
        )
        self.assertEqual(data["user"]["Name"], "E2E User")
        self.assertEqual(data["user"]["Age"], 23)
        self.assertEqual(data["user"]["Total Budget"], 2000.0)

        # 6) Expense validations (profile exists now)
        for invalid in (
            {"category": "Unknown", "item": "X", "amount": 10, "expense_date": today_s},
            {"category": "Food", "item": "   ", "amount": 10, "expense_date": today_s},
            {"category": "Food", "item": "X", "amount": 0, "expense_date": today_s},
            {"category": "Food", "item": "X", "amount": 10.999, "expense_date": today_s},
            {"category": "Food", "item": "X", "amount": 10, "expense_date": "bad-date"},
            {"category": "Food", "item": "X", "amount": 10, "expense_date": (today + timedelta(days=1)).isoformat()},
            {"category": "Food", "item": "X", "amount": 10},
        ):
            self.assert_json(http_request("POST", "/api/expenses", payload=invalid), 400, False)

        # 7) Add expenses across two months and check budget statuses
        r = http_request("POST", "/api/expenses", payload={
            "category": "Bills", "item": "Previous One", "amount": 801, "expense_date": prev_date,
        })
        data = self.assert_json(r, 200, True)
        self.assertEqual(data["budget_status"]["status"], "warning")
        prev_one_id = data["expense"]["Id"]

        data = self.assert_json(http_request("POST", "/api/expenses", payload={
            "category": "Food", "item": "Previous Two", "amount": 300, "expense_date": prev_date,
        }), 200, True)
        self.assertEqual(data["budget_status"]["status"], "danger")
        prev_two_id = data["expense"]["Id"]

        data = self.assert_json(http_request("POST", "/api/expenses", payload={
            "category": "Transport", "item": "Current Coffee", "amount": 100, "expense_date": today_s,
        }), 200, True)
        self.assertEqual(data["budget_status"]["status"], "ok")
        current_id = data["expense"]["Id"]

        # 8) Month isolation and summaries
        prev_profile = self.assert_json(
            http_request("GET", f"/api/profile?year={prev_y}&month={prev_m}"), 200, True
        )["user"]
        self.assertEqual(prev_profile["Total Budget"], 1000.5)
        self.assertEqual(prev_profile["Summary"]["Expense Count"], 2)
        self.assertEqual(prev_profile["Summary"]["Total Spent"], 1101.0)
        self.assertEqual(prev_profile["Summary"]["Remaining"], -100.5)
        self.assertEqual(prev_profile["Budget Status"]["status"], "danger")
        self.assertEqual({e["Item"] for e in prev_profile["Expenses"]}, {"Previous One", "Previous Two"})

        cur_profile = self.assert_json(
            http_request("GET", f"/api/profile?year={today.year}&month={today.month}"), 200, True
        )["user"]
        self.assertEqual(cur_profile["Total Budget"], 2000.0)
        self.assertEqual(cur_profile["Summary"]["Expense Count"], 1)
        self.assertEqual(cur_profile["Summary"]["Total Spent"], 100.0)
        self.assertEqual(cur_profile["Summary"]["Remaining"], 1900.0)
        self.assertEqual(cur_profile["Budget Status"]["status"], "ok")
        self.assertEqual([e["Item"] for e in cur_profile["Expenses"]], ["Current Coffee"])

        # Default profile = current month
        default_profile = self.assert_json(http_request("GET", "/api/profile"), 200, True)["user"]
        self.assertEqual(default_profile["Period"], {"Year": today.year, "Month": today.month})

        # Expense list filters
        all_expenses = self.assert_json(http_request("GET", "/api/expenses"), 200, True)["expenses"]
        self.assertEqual(len(all_expenses), 3)
        prev_expenses = self.assert_json(
            http_request("GET", f"/api/expenses?year={prev_y}&month={prev_m}"), 200, True
        )["expenses"]
        self.assertEqual(len(prev_expenses), 2)
        current_expenses = self.assert_json(
            http_request("GET", f"/api/expenses?year={today.year}&month={today.month}"), 200, True
        )["expenses"]
        self.assertEqual(len(current_expenses), 1)

        # Invalid periods
        for query in ("year=2026", "month=12", "year=2026&month=0", "year=abc&month=12"):
            self.assert_json(http_request("GET", f"/api/profile?{query}"), 400, False)
            self.assert_json(http_request("GET", f"/api/expenses?{query}"), 400, False)
            self.assert_json(http_request("DELETE", f"/api/expenses/clear?{query}"), 400, False)

        # HTTP error shapes
        self.assert_json(http_request("GET", "/api/not-real"), 404, False)
        self.assert_json(http_request("PUT", "/api/profile", payload={}), 405, False)
        self.assert_json(http_request("DELETE", "/api/expenses/999999"), 404, False)

        # 9) Delete by real ID (not list index)
        data = self.assert_json(http_request("DELETE", f"/api/expenses/{prev_one_id}"), 200, True)
        self.assertEqual(data["deleted_id"], prev_one_id)
        self.assert_json(http_request("DELETE", f"/api/expenses/{prev_one_id}"), 404, False)
        # Previous month now has only prev_two_id (300)
        prev_profile = self.assert_json(
            http_request("GET", f"/api/profile?year={prev_y}&month={prev_m}"), 200, True
        )["user"]
        self.assertEqual([e["Id"] for e in prev_profile["Expenses"]], [prev_two_id])

        # 10) Clear selected month only
        data = self.assert_json(
            http_request("DELETE", f"/api/expenses/clear?year={prev_y}&month={prev_m}"), 200, True
        )
        self.assertEqual(data["scope"], "month")
        self.assertEqual(data["deleted"], 1)
        self.assertEqual(
            len(self.assert_json(http_request("GET", "/api/expenses"), 200, True)["expenses"]), 1
        )

        # 11) Add a persistence-check expense in previous month, then restart server
        data = self.assert_json(http_request("POST", "/api/expenses", payload={
            "category": "Shopping", "item": "Persist check", "amount": 125,
            "expense_date": prev_date,
        }), 200, True)
        persisted_id = data["expense"]["Id"]
        self.stop_server()
        self.start_server()

        prev_profile = self.assert_json(
            http_request("GET", f"/api/profile?year={prev_y}&month={prev_m}"), 200, True
        )["user"]
        self.assertEqual(prev_profile["Total Budget"], 1000.5)
        self.assertEqual([e["Item"] for e in prev_profile["Expenses"]], ["Persist check"])
        self.assertEqual(prev_profile["Expenses"][0]["Id"], persisted_id)
        cur_profile = self.assert_json(
            http_request("GET", f"/api/profile?year={today.year}&month={today.month}"), 200, True
        )["user"]
        self.assertEqual([e["Item"] for e in cur_profile["Expenses"]], ["Current Coffee"])

        # 12) Clear all (no period) at the end, then add one current expense for browser test
        data = self.assert_json(http_request("DELETE", "/api/expenses/clear"), 200, True)
        self.assertEqual(data["scope"], "all")
        self.assertEqual(data["deleted"], 2)
        self.assertEqual(http_request("GET", "/api/expenses")[2]["expenses"], [])
        xss_item = '<b>Browser</b> & "Check" <img src=x onerror=window.__xss=1>'
        self.assert_json(http_request("POST", "/api/expenses", payload={
            "category": "Food", "item": xss_item, "amount": 42.5, "expense_date": today_s,
        }), 200, True)

        # 13) Real browser render (headless Chrome runs the frontend JS and calls the live API)
        chrome_candidates = [
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        ]
        browser = next((p for p in chrome_candidates if p.exists()), None) or (
            shutil.which("google-chrome") or shutil.which("chromium")
        )
        if browser is None:
            self.skipTest("No Chromium-based browser found for DOM render check")
        with tempfile.TemporaryDirectory(prefix="sbm_chrome_") as profile_dir:
            cmd = [
                str(browser), "--headless=new", "--disable-gpu", "--no-sandbox",
                f"--user-data-dir={profile_dir}", "--virtual-time-budget=6000",
                "--dump-dom", BASE_URL + "/",
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=90,
                encoding="utf-8", errors="replace",
            )
        dom = result.stdout or ""
        self.assertEqual(result.returncode, 0, (result.stderr or "")[-800:])
        dom = result.stdout or ""
        self.assertIn("&lt;b&gt;Browser&lt;/b&gt; &amp; ", dom,
                      "XSS test item was not rendered as escaped text")
        self.assertIn("&lt;img src=x onerror=window.__xss=1&gt;", dom,
                      "XSS test item image part was not rendered as escaped text")
        self.assertIn("Check", dom)
        self.assertNotIn("<img src=x onerror=window.__xss=1>", dom,
                         "Raw XSS markup reached the DOM unescaped")
        self.assertIn("$2,000.00", dom, "Current month budget not rendered")
        self.assertIn("$42.50", dom, "Current month spending not rendered")
        self.assertIn("$1,957.50", dom, "Remaining budget not rendered")
        self.assertIn("deleteExpenseById(", dom, "Delete button not rendered")
        expected_month = today.strftime("%b %Y")
        self.assertIn(expected_month, dom, "Selected month label not rendered")


if __name__ == "__main__":
    unittest.main(verbosity=2)
