# Smart Budget Manager — Setup & User Guide

Smart Budget Manager is a single-user, **monthly** expense tracker built with **Flask**, **plain HTML/JavaScript** and **local PostgreSQL**. Each calendar month has its own budget; expenses carry the date the user enters (for example yesterday's receipt), and the dashboard shows the budget, spending, remaining amount and status for the month selected in the month picker.

No login, no cloud database and no internet deployment are used. Everything runs on your own PC.

---

## 1. Files in this project

| File | What it is |
|---|---|
| `app.py` | Flask backend: serves the page and the `/api` JSON endpoints using PostgreSQL |
| `index (1).html` | Frontend (Tailwind/Lucide design kept; calls the API on the same origin at `/api`) |
| `database.sql` | Creates the complete schema for a **new/empty** database: 4 tables, constraints, triggers, indexes, 6 categories and the `monthly_summary` view |
| `migrations/001_monthly_budgets.sql` | One-time, non-destructive upgrade for an **existing old database** (the one that had `users.total_budget`) |
| `.env` | Your local database settings (already created; **never share or commit this file**) |
| `.env.example` | Template showing which settings are needed, with fake placeholder values |
| `.gitignore` | Ignores `.env`, Python caches and other temporary files |
| `requirements.txt` | Pinned Python packages (`Flask`, `psycopg2-binary`, `python-dotenv`) |
| `tests/` | Automated tests: API/validation (`test_app.py`), migration (`test_migration.py`), full end-to-end (`test_e2e.py`) |
| `BudgetManager(2).py` | Original console prototype, kept as an archived reference; importing it does nothing |
| `Documents/` | SRS, SDS, DFD, ERD, EER and Semantic Net `.docx` files, generated from `Documents/docs_build/` |
| `TASKS.md`, `PROJECT_REPORT.md`, `FINAL_REPORT.md` | Task tracker, original issue report and final summary (Roman Urdu) |
| `database_backup/` (if present) | Local SQL dump of the database made before migration |

---

## 2. Database design (4 tables)

- **`users`** — single profile: `user_id` (always `1`, enforced by PRIMARY KEY, DEFAULT 1 and `CHECK (user_id = 1)`), `name`, `age` (1–120), `created_at`, `updated_at`.
- **`budgets`** — one monthly budget per user per month: `user_id`, `budget_year`, `budget_month`, `amount` (> 0), with `UNIQUE (user_id, budget_year, budget_month)`.
- **`categories`** — the 6 fixed categories: Food, Transport, Shopping, Bills, Entertainment, Other.
- **`expenses`** — `user_id` and `category_id` foreign keys, `item` (not blank), `amount` (> 0), `expense_date` (required, real calendar date from 2000-01-01 onwards; the API also rejects future dates).
- **`monthly_summary` view** — per budget month: `budget_amount`, `expense_count`, `total_spent`, `remaining`, `used_percent`.
- **Triggers** keep `users.updated_at` and `budgets.updated_at` current; **indexes** cover expenses by user, date, user+date and category.

**Budget status rules (selected month):**
- no budget saved for that month → `none` ("No budget set for this month")
- spending > budget → `danger`
- spending ≥ 80% of budget → `warning`
- otherwise → `ok`

> Currency is USD (`$`), matching the original dashboard.

---

## 3. First-time setup (new computer / new database)

PostgreSQL 18 is installed at `C:\PostgreSQL\18` with the service running. `psql` is not on PATH, so use the full path.

### Step 1 — Create the database (once)

Open **SQL Shell (psql)** or Command Prompt:

```bat
"C:\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE budget_db;"
```

(You will be asked for the `postgres` password.)

### Step 2 — Create the tables (once, empty database only)

```bat
cd /d "C:\Users\DELL\Desktop\Smart budget manager"
"C:\PostgreSQL\18\bin\psql.exe" -U postgres -d budget_db -f database.sql
```

Expected output includes `CREATE TABLE`, `CREATE INDEX`, `CREATE TRIGGER`, `CREATE VIEW` and `INSERT 0 6`.

> **Already have the old database?** Do **not** run `database.sql` on it and do **not** delete it. Back it up first (Section 6), then run the migration in Section 5. For this project's existing `budget_db`, the migration has already been applied.

### Step 3 — Install Python packages (once)

```bat
cd /d "C:\Users\DELL\Desktop\Smart budget manager"
pip install -r requirements.txt
```

### Step 4 — Check `.env` (once)

`.env` already contains your local settings. It is ignored by git. If you move the project or change your PostgreSQL password, copy `.env.example` to `.env` and fill in real values:

```env
PG_HOST=localhost
PG_PORT=5432
PG_DB=budget_db
PG_USER=postgres
PG_PASSWORD=<your real PostgreSQL password>
```

- Never put the password in `app.py`, README, docs or screenshots.
- `PG_PASSWORD` is **required**; the app does not fall back to a hard-coded password.
- Optional: `PORT=5000` (default 5000), `FLASK_HOST=127.0.0.1` (default local only).

### Step 5 — Run the app (every time)

```bat
cd /d "C:\Users\DELL\Desktop\Smart budget manager"
python app.py
```

Open **http://127.0.0.1:5000** in Chrome, Edge or Firefox.

> Open the page through the Flask address above. Do not double-click `index (1).html` directly from disk: the API is same-origin, so cross-origin calls are intentionally not allowed.

---

## 4. Using the app (monthly workflow)

1. **Choose the month** in the **Month** picker at the top of the Monthly Overview (defaults to the current month). The month label also appears next to "Monthly Budget" in the profile form.
2. **Save your profile and that month's budget**: Name, Age, Monthly Budget → **Save Profile**. Saving again updates your name/age and changes only the budget of the currently selected month. Other months keep their own budgets.
3. **Add an expense**: Category, Item, Amount and **Expense Date** (defaults to today; past dates allowed; future dates rejected). After adding, the dashboard switches to the month of that expense date so you can see it immediately.
4. **Read the dashboard** for the selected month: Budget, Spent, Remaining, progress bar, expense count, month label, top category and status message. If that month has no budget yet, the budget/remaining show `—` and the status says "No budget set for this month".
5. **Switch months** with the month picker. Each month shows only its own budget and expenses.
6. **Delete one expense** using its row's **Delete** button (deletes by database ID, not list position).
7. **Clear a month**: the **Clear Month** button removes only the selected month's expenses after confirmation. To remove *all* expenses across every month, call the API `DELETE /api/expenses/clear` without `year`/`month` (the button is intentionally month-scoped).
8. Toasts show success or the server's validation/error message. There is no background polling, so typed form values are never overwritten.

---

## 5. Upgrading an existing old database (migration)

`migrations/001_monthly_budgets.sql` is for a database that still has the old 3-table schema (`users.total_budget`). **It is already applied to this project's `budget_db`. Do not run it again unless you are upgrading another old copy.**

What it does (in one transaction, no rows deleted, no table dropped/truncated):
1. Stops if there is more than one user or a user with `user_id <> 1`.
2. Creates `budgets`.
3. Copies the old `users.total_budget` into `budgets` for every month that already has an expense **and** for the current month.
4. Adds the single-user, non-blank and date-range constraints, and the `DEFAULT 1` for `user_id`.
5. Only after verifying every user has at least one budget row, drops the old `monthly_summary` view and then the duplicated `users.total_budget` column.
6. Adds indexes, the `budgets` updated_at trigger and the corrected `monthly_summary` view.

For this project's existing data, the old value `200000.00` was copied to **October 2026** (the month with the existing expense) and **December 2026** (the current month). The existing user (`taha`) and expense (`Food / chana / 6000.00 / 2026-10-20`) were preserved.

Apply to another old database **only after a backup**:

```bat
"C:\PostgreSQL\18\bin\pg_dump.exe" -U postgres -Fc -f "backup_before_migration.dump" budget_db
"C:\PostgreSQL\18\bin\psql.exe" -U postgres -d budget_db -v ON_ERROR_STOP=1 -f migrations\001_monthly_budgets.sql
```

The migration is safe to run again on an already-migrated database (it skips the backfill and column drop when `total_budget` is gone).

---

## 6. Backup and restore (recommended before any schema change)

```bat
:: Backup
"C:\PostgreSQL\18\bin\pg_dump.exe" -U postgres -Fc -f "backup_budget_db.dump" budget_db

:: Restore into a NEW empty database (never overwrite live data without a backup)
"C:\PostgreSQL\18\bin\createdb.exe" -U postgres budget_db_restore_test
"C:\PostgreSQL\18\bin\pg_restore.exe" -U postgres -d budget_db_restore_test "backup_budget_db.dump"
```

---

## 7. Running the automated tests

Tests **never touch `budget_db`**. They create and use separate throw-away databases (`budget_db_test`, `budget_db_test_migration`, `budget_db_test_e2e`) through the credentials in `.env`.

```bat
cd /d "C:\Users\DELL\Desktop\Smart budget manager"
python -m unittest tests.test_app -v
python -m unittest tests.test_migration -v
python -m unittest tests.test_e2e -v
```

- `test_app.py` — schema constraints, singleton user, profile/monthly budgets, validation (valid + invalid inputs), monthly isolation, status thresholds, delete by ID, clear scope, JSON errors, DB outage, connection leak check, frontend JS syntax (`node --check`) and DOM-id check.
- `test_migration.py` — builds an old-schema database, runs the migration twice, checks data preservation, budgets backfill, view totals and single-user rule.
- `test_e2e.py` — starts the real Flask server on port 5057 against a fresh test database, exercises every endpoint over real HTTP (valid + invalid), month switching, add/delete/clear, restarts the server to verify persistence, and renders the frontend in headless Chrome/Edge to confirm live data appears.

The E2E test starts its own server; stop any other `python app.py` instance first only if port 5057 is busy (the default app port 5000 does not conflict).

---

## 8. API summary

Base path: `/api` (same origin). Responses are JSON `{ "success": true, ... }` or errors `{ "success": false, "message": "..." }`.

| Method & path | Purpose |
|---|---|
| `GET /` | Serves `index (1).html` |
| `GET /api/profile` or `GET /api/profile?year=YYYY&month=M` | Profile + that month's budget, expenses, summary and status. No year/month = current month. No profile returns `user: null`. |
| `POST /api/profile` | Body `{name, age, monthly_budget, year?, month?}`. Atomically upserts profile and that month's budget. |
| `GET /api/expenses` or `GET /api/expenses?year=YYYY&month=M` | List all expenses, or only one month. |
| `POST /api/expenses` | Body `{category, item, amount, expense_date}` (date required, `YYYY-MM-DD`, not future). Returns expense + `budget_status` for that expense's month. Requires a saved profile. |
| `DELETE /api/expenses/<expense_id>` | Deletes that exact expense row; 404 JSON if not found. |
| `DELETE /api/expenses/clear` or `DELETE /api/expenses/clear?year=YYYY&month=M` | Clears one month when both year and month are given, otherwise clears all expenses. |

Status codes: `200` success, `400` validation/JSON errors, `404` unknown route or expense ID, `405` wrong method, `413` body too large, `500` safe JSON for database/unexpected errors (details only in the server log).

Allowed values: `name` 1–100 chars, `age` integer 1–120, `monthly_budget`/`amount` number > 0 with at most 2 decimals (max 9,999,999,999.99), `year` 2000–2100, `month` 1–12 (year and month must be supplied together), `category` one of the 6 database categories, `item` 1–150 chars, `expense_date` between 2000-01-01 and today.

---

## 9. Useful SQL for your assignment

```sql
-- Monthly report for every budget month
SELECT * FROM monthly_summary ORDER BY year, month;

-- Current month totals (example)
SELECT * FROM monthly_summary WHERE year = EXTRACT(YEAR FROM CURRENT_DATE)
  AND month = EXTRACT(MONTH FROM CURRENT_DATE);

-- Top spending categories (all time)
SELECT c.category_name, SUM(e.amount) AS total
FROM expenses e
JOIN categories c ON c.category_id = e.category_id
GROUP BY c.category_name
ORDER BY total DESC;

-- List tables and views
\dt
\dv
```

---

## 10. Regenerating the documents (optional)

```bat
cd /d "C:\Users\DELL\Desktop\Smart budget manager"
python Documents\docs_build\generate_diagrams.py
node Documents\docs_build\generate_docs.js
```

This regenerates the diagram PNGs and the six `.docx` files in `Documents/`. The generator uses the local `node_modules` inside `Documents\docs_build`.

---

## 11. Troubleshooting

- **"is not recognized" for `psql`** → use the full path `"C:\PostgreSQL\18\bin\psql.exe"` as shown above.
- **`PG_PASSWORD is not set` / configuration error at startup** → create/fix `.env` (Step 4); do not add the password to `app.py`.
- **"password authentication failed"** → the `PG_USER`/`PG_PASSWORD` in `.env` is wrong.
- **"database budget_db does not exist"** → run Step 1, or fix `PG_DB` in `.env`.
- **"Database error. Please try again."** → PostgreSQL service is stopped or unreachable; start the `postgresql-x64-18` service and retry. Full details are printed in the terminal running `python app.py`.
- **Frontend shows "Error connecting to server"** → make sure `python app.py` is still running and you opened `http://127.0.0.1:5000` (not the HTML file directly).
- **Expense button says "Please save your profile first"** → save the profile once in the selected month; expenses need the single profile row to exist.
- **Wrong month is showing** → use the Month picker in the dashboard; the profile budget field always edits the selected month only.
- **Old version fails with `column "total_budget" does not exist`** → you are running old code against the migrated database. Use the updated `app.py` from this project, or restore the pre-migration dump if you really need the old schema.
- **Migration stopped with a message about >1 users or user_id <> 1** → the old database violates the single-user decision; inspect it before migrating (no data was changed because the migration runs in one transaction).
- **To restore the previous version** → it is kept outside the project in `..\Smart budget manager_backup_20261231-120400\` together with `budget_db.dump`.
