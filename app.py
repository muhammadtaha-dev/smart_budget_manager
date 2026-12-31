from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
import logging
import os
import re

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
import psycopg2
from psycopg2.extras import RealDictCursor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

SINGLE_USER_ID = 1
FRONTEND_FILE = "index (1).html"
MAX_MONEY = Decimal("9999999999.99")


def _required_env(name):
    value = os.environ.get(name)
    if value is None or value == "":
        # SystemExit prints a short message and exits 1 when app.py is started,
        # without showing a Python traceback.
        raise SystemExit(
            f"Configuration error: {name} is missing. "
            "Copy .env.example to .env and set your local PostgreSQL credentials."
        )
    return value


def _load_db_config():
    try:
        port = int(os.environ.get("PG_PORT", "5432"))
    except ValueError as exc:
        raise SystemExit("Configuration error: PG_PORT must be an integer.") from exc
    return {
        "host": os.environ.get("PG_HOST", "localhost"),
        "port": port,
        "dbname": os.environ.get("PG_DB", "budget_db"),
        "user": os.environ.get("PG_USER", "postgres"),
        "password": _required_env("PG_PASSWORD"),
    }


DB_CONFIG = _load_db_config()
try:
    CONNECT_TIMEOUT = max(1, int(os.environ.get("PG_CONNECT_TIMEOUT", "5")))
    STATEMENT_TIMEOUT_MS = max(1000, int(os.environ.get("PG_STATEMENT_TIMEOUT_MS", "5000")))
except ValueError as exc:
    raise SystemExit("Configuration error: PG_CONNECT_TIMEOUT and PG_STATEMENT_TIMEOUT_MS must be integers.") from exc

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
app.json.sort_keys = False
logger = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def get_db():
    """Open one short-lived connection with bounded connect/query time."""
    return psycopg2.connect(
        **DB_CONFIG,
        connect_timeout=CONNECT_TIMEOUT,
        options=f"-c statement_timeout={STATEMENT_TIMEOUT_MS}",
        application_name="smart_budget_manager",
    )


@contextmanager
def db_session(commit=False):
    """Consistent connection lifecycle: commit on success, rollback on error, always close."""
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_json_body():
    if not request.is_json:
        raise ApiError("Request body must be JSON (Content-Type: application/json).", 400)
    data = request.get_json(silent=True)
    if data is None:
        raise ApiError("Invalid JSON body.", 400)
    if not isinstance(data, dict):
        raise ApiError("JSON body must be an object.", 400)
    return data


def parse_text(value, field, max_length):
    if not isinstance(value, str):
        raise ApiError(f"{field} must be text.", 400)
    cleaned = value.strip()
    if not cleaned:
        raise ApiError(f"{field} cannot be empty.", 400)
    if len(cleaned) > max_length:
        raise ApiError(f"{field} must be at most {max_length} characters.", 400)
    if "\x00" in cleaned:
        raise ApiError(f"{field} contains an invalid character.", 400)
    return cleaned


def parse_age(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError("age must be a whole number between 1 and 120.", 400)
    if value < 1 or value > 120:
        raise ApiError("age must be between 1 and 120.", 400)
    return value


def parse_money(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ApiError(f"{field} must be a number.", 400)
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ApiError(f"{field} must be a valid number.", 400)
    if not amount.is_finite() or amount <= 0:
        raise ApiError(f"{field} must be greater than 0.", 400)
    if amount > MAX_MONEY:
        raise ApiError(f"{field} is too large.", 400)
    try:
        quantized = amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ApiError(f"{field} has too many digits.", 400)
    if quantized != amount:
        raise ApiError(f"{field} can have at most 2 decimal places.", 400)
    return quantized


def parse_int_range(value, field, minimum, maximum):
    if isinstance(value, bool):
        raise ApiError(f"{field} must be a whole number.", 400)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r"\d+", value.strip()):
        number = int(value.strip())
    else:
        raise ApiError(f"{field} must be a whole number.", 400)
    if number < minimum or number > maximum:
        raise ApiError(f"{field} must be between {minimum} and {maximum}.", 400)
    return number


def parse_year(value):
    return parse_int_range(value, "year", 2000, 2100)


def parse_month(value):
    return parse_int_range(value, "month", 1, 12)


def current_period():
    today = date.today()
    return today.year, today.month


def parse_query_period(default_to_current):
    year_raw = request.args.get("year")
    month_raw = request.args.get("month")
    if year_raw is None and month_raw is None:
        return current_period() if default_to_current else None
    if year_raw is None or month_raw is None:
        raise ApiError("Both 'year' and 'month' query parameters are required together.", 400)
    return parse_year(year_raw), parse_month(month_raw)


def parse_payload_period(data):
    year_raw = data.get("year")
    month_raw = data.get("month")
    if year_raw is None and month_raw is None:
        return current_period()
    if year_raw is None or month_raw is None:
        raise ApiError("Both 'year' and 'month' are required together.", 400)
    return parse_year(year_raw), parse_month(month_raw)


def parse_expense_date(value):
    if not isinstance(value, str):
        raise ApiError("expense_date is required in YYYY-MM-DD format.", 400)
    raw = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        raise ApiError("expense_date must be in YYYY-MM-DD format.", 400)
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        raise ApiError("expense_date is not a valid calendar date.", 400)
    if parsed < date(2000, 1, 1) or parsed > date.today():
        raise ApiError("expense_date must be between 2000-01-01 and today.", 400)
    return parsed


def get_current_user(cur):
    """The application is single-user: work with the enforced singleton row."""
    cur.execute(
        "SELECT user_id, name, age FROM users WHERE user_id = %s",
        (SINGLE_USER_ID,),
    )
    return cur.fetchone()


def get_expenses(cur, user_id, year=None, month=None):
    """Expenses for one user, optionally filtered to one month, oldest first."""
    params = [user_id]
    period_clause = ""
    if year is not None and month is not None:
        period_clause = """
          AND e.expense_date >= make_date(%s, %s, 1)
          AND e.expense_date <  (make_date(%s, %s, 1) + INTERVAL '1 month')::DATE
        """
        params.extend([year, month, year, month])
    cur.execute(
        f"""
        SELECT e.expense_id,
               c.category_name,
               e.item,
               e.amount,
               e.expense_date,
               TRIM(TO_CHAR(e.expense_date, 'Month')) AS month,
               EXTRACT(YEAR FROM e.expense_date)::INT AS year
        FROM expenses e
        JOIN categories c ON c.category_id = e.category_id
        WHERE e.user_id = %s
        {period_clause}
        ORDER BY e.expense_date ASC, e.expense_id ASC
        """,
        tuple(params),
    )
    return [expense_to_json(row) for row in cur.fetchall()]


def expense_to_json(row):
    return {
        "Id": row["expense_id"],
        "Category": row["category_name"],
        "Item": row["item"],
        "Amount": float(row["amount"]),
        "Date": row["expense_date"].isoformat(),
        "Month": row["month"],
        "Year": row["year"],
    }


def get_month_summary(cur, user_id, year, month):
    cur.execute(
        """
        SELECT budget_amount, expense_count, total_spent, remaining, used_percent
        FROM monthly_summary
        WHERE user_id = %s AND year = %s AND month = %s
        """,
        (user_id, year, month),
    )
    return cur.fetchone()


def budget_status(total_budget, total_spent):
    """Monthly thresholds: over 100% = danger, 80-100% = warning, else ok."""
    if total_budget is None or total_budget <= 0:
        return {"status": "none", "message": "No budget set for this month."}
    budget = Decimal(str(total_budget))
    spent = Decimal(str(total_spent))
    if spent > budget:
        return {"status": "danger", "message": "Danger! Budget exceeded."}
    if spent >= budget * Decimal("0.8"):
        return {"status": "warning", "message": "Warning! Near budget limit."}
    return {"status": "ok", "message": "Budget is under control!"}


def build_user_payload(cur, user, year, month):
    expenses = get_expenses(cur, user["user_id"], year, month)
    summary_row = get_month_summary(cur, user["user_id"], year, month)

    if summary_row is not None:
        budget_amount = float(summary_row["budget_amount"])
        total_spent = float(summary_row["total_spent"])
        remaining = float(summary_row["remaining"])
        used_percent = float(summary_row["used_percent"])
        expense_count = int(summary_row["expense_count"])
    else:
        budget_amount = None
        total_spent = round(sum((exp["Amount"] for exp in expenses), 0.0), 2)
        remaining = None
        used_percent = None
        expense_count = len(expenses)

    return {
        "Name": user["name"],
        "Age": user["age"],
        "Total Budget": budget_amount,
        "Period": {"Year": year, "Month": month},
        "Expenses": expenses,
        "Summary": {
            "Year": year,
            "Month": month,
            "Budget": budget_amount,
            "Expense Count": expense_count,
            "Total Spent": round(total_spent, 2),
            "Remaining": None if remaining is None else round(remaining, 2),
            "Used Percent": None if used_percent is None else round(used_percent, 2),
        },
        "Budget Status": budget_status(budget_amount, total_spent),
    }


# ================= ROUTES =================

@app.route("/")
def home():
    return send_from_directory(BASE_DIR, FRONTEND_FILE)


@app.route("/api/profile", methods=["GET"])
def get_profile():
    year, month = parse_query_period(default_to_current=True)
    with db_session() as cur:
        user = get_current_user(cur)
        if user is None:
            return jsonify({
                "success": True,
                "user": None,
                "period": {"Year": year, "Month": month},
            })
        return jsonify({
            "success": True,
            "user": build_user_payload(cur, user, year, month),
        })


@app.route("/api/profile", methods=["POST"])
def save_profile():
    data = get_json_body()
    name = parse_text(data.get("name"), "name", 100)
    age = parse_age(data.get("age"))
    monthly_budget = parse_money(data.get("monthly_budget"), "monthly_budget")
    year, month = parse_payload_period(data)

    with db_session(commit=True) as cur:
        # Atomic singleton insert: if the row already exists this is a no-op.
        cur.execute(
            """
            INSERT INTO users (name, age)
            VALUES (%s, %s)
            ON CONFLICT (user_id) DO NOTHING
            """,
            (name, age),
        )
        cur.execute(
            """
            UPDATE users
            SET name = %s, age = %s
            WHERE user_id = %s
            RETURNING user_id, name, age
            """,
            (name, age, SINGLE_USER_ID),
        )
        user = cur.fetchone()
        if user is None:
            raise ApiError("Profile could not be saved.", 500)

        cur.execute(
            """
            INSERT INTO budgets (user_id, budget_year, budget_month, amount)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (user_id, budget_year, budget_month)
            DO UPDATE SET amount = EXCLUDED.amount
            """,
            (user["user_id"], year, month, monthly_budget),
        )
        payload = build_user_payload(cur, user, year, month)

    return jsonify({"success": True, "user": payload})


@app.route("/api/expenses", methods=["GET"])
def get_expenses_route():
    period = parse_query_period(default_to_current=False)
    with db_session() as cur:
        user = get_current_user(cur)
        if user is None:
            return jsonify({"success": True, "expenses": []})
        if period is None:
            expenses = get_expenses(cur, user["user_id"])
        else:
            expenses = get_expenses(cur, user["user_id"], period[0], period[1])
        return jsonify({"success": True, "expenses": expenses})


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = get_json_body()
    category_name = parse_text(data.get("category"), "category", 50)
    item = parse_text(data.get("item"), "item", 150)
    amount = parse_money(data.get("amount"), "amount")
    expense_date = parse_expense_date(data.get("expense_date"))

    with db_session(commit=True) as cur:
        user = get_current_user(cur)
        if user is None:
            raise ApiError("Create profile first.", 400)

        cur.execute(
            "SELECT category_id FROM categories WHERE category_name = %s",
            (category_name,),
        )
        category = cur.fetchone()
        if category is None:
            raise ApiError("Unknown category. Choose one of the six listed categories.", 400)

        cur.execute(
            """
            INSERT INTO expenses (user_id, category_id, item, amount, expense_date)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING expense_id
            """,
            (user["user_id"], category["category_id"], item, amount, expense_date),
        )
        expense_id = cur.fetchone()["expense_id"]

        cur.execute(
            """
            SELECT e.expense_id,
                   c.category_name,
                   e.item,
                   e.amount,
                   e.expense_date,
                   TRIM(TO_CHAR(e.expense_date, 'Month')) AS month,
                   EXTRACT(YEAR FROM e.expense_date)::INT AS year
            FROM expenses e
            JOIN categories c ON c.category_id = e.category_id
            WHERE e.expense_id = %s
            """,
            (expense_id,),
        )
        row = cur.fetchone()
        period_year = int(row["year"])
        period_month = row["expense_date"].month
        summary_row = get_month_summary(cur, user["user_id"], period_year, period_month)
        if summary_row is not None:
            month_budget = float(summary_row["budget_amount"])
            month_spent = float(summary_row["total_spent"])
        else:
            month_budget = None
            cur.execute(
                """
                SELECT COALESCE(SUM(amount), 0) AS total
                FROM expenses
                WHERE user_id = %s
                  AND expense_date >= make_date(%s, %s, 1)
                  AND expense_date <  (make_date(%s, %s, 1) + INTERVAL '1 month')::DATE
                """,
                (user["user_id"], period_year, period_month, period_year, period_month),
            )
            month_spent = float(cur.fetchone()["total"])

        expense = expense_to_json(row)
        status = budget_status(month_budget, month_spent)

    return jsonify({
        "success": True,
        "expense": expense,
        "budget_status": status,
    })


@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    if expense_id <= 0:
        raise ApiError("Expense not found.", 404)
    with db_session(commit=True) as cur:
        user = get_current_user(cur)
        if user is None:
            raise ApiError("Expense not found.", 404)
        cur.execute(
            """
            DELETE FROM expenses
            WHERE expense_id = %s AND user_id = %s
            RETURNING expense_id
            """,
            (expense_id, user["user_id"]),
        )
        deleted = cur.fetchone()
        if deleted is None:
            raise ApiError("Expense not found.", 404)
    return jsonify({"success": True, "deleted_id": int(deleted["expense_id"])})


@app.route("/api/expenses/clear", methods=["DELETE"])
def clear_expenses():
    period = parse_query_period(default_to_current=False)
    with db_session(commit=True) as cur:
        user = get_current_user(cur)
        if user is None:
            deleted = 0
        elif period is None:
            cur.execute("DELETE FROM expenses WHERE user_id = %s", (user["user_id"],))
            deleted = cur.rowcount
        else:
            year, month = period
            cur.execute(
                """
                DELETE FROM expenses
                WHERE user_id = %s
                  AND expense_date >= make_date(%s, %s, 1)
                  AND expense_date <  (make_date(%s, %s, 1) + INTERVAL '1 month')::DATE
                """,
                (user["user_id"], year, month, year, month),
            )
            deleted = cur.rowcount

    response = {"success": True, "deleted": int(deleted), "scope": "all" if period is None else "month"}
    if period is not None:
        response["year"], response["month"] = period
    return jsonify(response)


# ================= ERROR HANDLERS =================

@app.errorhandler(ApiError)
def handle_api_error(error):
    return jsonify({"success": False, "message": error.message}), error.status


@app.errorhandler(psycopg2.Error)
def handle_database_error(error):
    logger.exception("PostgreSQL error")
    return jsonify({
        "success": False,
        "message": "Database error. Check the PostgreSQL connection and try again.",
    }), 500


@app.errorhandler(404)
def handle_not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "Endpoint not found."}), 404
    return error


@app.errorhandler(405)
def handle_method_not_allowed(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "Method not allowed for this endpoint."}), 405
    return error


@app.errorhandler(413)
def handle_too_large(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "Request body is too large."}), 413
    return error


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error
    logger.exception("Unexpected server error")
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "Unexpected server error."}), 500
    return "Internal Server Error", 500


if __name__ == "__main__":
    try:
        test_conn = get_db()
        test_conn.close()
        print("Connected to PostgreSQL database:", DB_CONFIG["dbname"])
    except psycopg2.Error:
        print("Could NOT connect to PostgreSQL. Check .env settings and that the database exists.")

    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    app.run(host=host, port=port, debug=False)
