# Smart Budget Manager — Project Analysis & DBMS Report

> **Scope note:** Yeh sirf analysis report hai. Kisi bhi existing file ko modify, delete ya refactor nahi kiya gaya; sirf yeh `PROJECT_REPORT.md` create ki gayi hai. Neeche har claim project files aur unke line numbers par based hai.
>
> **Live testing note:** Analysis static code reading par based hai. Main ne live PostgreSQL database par queries run nahi ki, na hi Render/Supabase par deploy kar ke test kiya. Is liye "Working" ka matlab yahan **code-level working** hai; actual runtime aap ke database, credentials aur environment par depend karega. Jahan kuch verify nahi hua, wahan clearly likha gaya hai.

> **Sab se pehle important finding:** Yeh project pehle se hi **real PostgreSQL database** use kar raha hai (`app.py:4-5`, `app.py:14-27`, `database.sql:15-109`). Purani `budget_data.json` file project mein maujood nahi hai; `README.md:3` bhi saaf kehta hai ke JSON storage ko PostgreSQL se replace kar diya gaya hai. Frontend mein `localStorage` ya `sessionStorage` bhi use nahi ho raha. Is liye teacher ka "real database" wala requirement **code ke hisaab se already satisfy hota hai**. Baqi gaps single-user design, monthly budget model, validation, security aur cloud deployment ke hain.

---

## 1. Project Overview, Folder Structure aur File Purposes

### 1.1 Project overview

Smart Budget Manager ek web-based personal budget tracker hai. User apna profile (name, age, total budget) banata hai, six fixed categories mein expenses add karta hai, aur dashboard par budget, spent, remaining, percentage aur top category dekhta hai (`index (1).html:499-640`). Budget 80% se upar jaye to "Warning" aur budget se zyada ho jaye to "Danger" status aata hai (`app.py:78-86`, `index (1).html:760-772`).

System three-tier style mein hai:

- **Presentation tier:** `index (1).html` — single-page HTML/CSS/JavaScript frontend.
- **Application tier:** `app.py` — Flask REST API, validation/error handling ka kaam bhi yahan hona chahiye tha, lekin abhi zyada tar logic database par chhoda gaya hai.
- **Data tier:** PostgreSQL database `budget_db` — tables `users`, `categories`, `expenses`, ek trigger, do indexes aur ek view `monthly_summary` (`database.sql:15-109`).

Iske ilawa ek purana console prototype `BudgetManager(2).py` bhi project mein para hua hai. Yeh web app se connected nahi hai; iski data sirf memory mein rehti hai aur program band hone par khatam ho jati hai (`BudgetManager(2).py:7-8`, `BudgetManager(2).py:69-81`).

`Documents` folder mein course documentation (SRS, SDS, DFD, ERD, EER, Semantic Net) aur unko generate karne wale scripts/ diagrams hain. `Documents/docs_build/node_modules` third-party npm packages hain; unhe project logic ka hissa nahi mana gaya.

### 1.2 Folder structure

```text
Smart budget manager/
├── app.py
├── index (1).html
├── database.sql
├── BudgetManager(2).py
├── requirements.txt
├── README.md
└── Documents/
    ├── SRS_Smart_Budget_Manager.docx
    ├── SDS_Smart_Budget_Manager.docx
    ├── DFD_Smart_Budget_Manager.docx
    ├── ERD_Smart_Budget_Manager.docx
    ├── EER_Smart_Budget_Manager.docx
    ├── Semantic_Net_Smart_Budget_Manager.docx
    └── docs_build/
        ├── generate_diagrams.py
        ├── generate_docs.js
        ├── package.json
        ├── package-lock.json
        ├── diagrams/
        │   ├── architecture.png
        │   ├── dfd_level0.png, dfd_level1.png, dfd_level2.png
        │   ├── erd.png, eer.png, semantic_net.png
        └── node_modules/   (third-party npm packages)
```

Root folder mein **`.gitignore` maujood nahi hai**, na `.env`, `Procfile`, `render.yaml`, `Dockerfile`, ya koi `budget_data.json` (analysis ke waqt root listing aur search se verify kiya).

### 1.3 Har file ka purpose aur evidence

| File / Folder | Purpose | Evidence / Notes |
|---|---|---|
| `app.py` | Flask backend aur REST API. PostgreSQL se psycopg2 ke zariye connect hota hai, profile/expenses read-write karta hai, budget status calculate karta hai, aur root URL par frontend file serve karta hai. | `app.py:1-27`, routes `app.py:90-294`, dev server `app.py:297-315` |
| `index (1).html` | Single-page frontend: profile form, add expense form, dashboard, expense list, toasts. JavaScript `fetch` se API call karta hai. | UI `index (1).html:462-653`, config/state `655-692`, logic `694-1020` |
| `database.sql` | PostgreSQL schema: `users`, `categories`, `expenses`, indexes, trigger, seed data aur `monthly_summary` view. | `database.sql:15-109` |
| `BudgetManager(2).py` | Purana console-only prototype. Input/print loop chalata hai; koi database ya file storage nahi. | `BudgetManager(2).py:7-8`, `59-154`; koi import/file/SQL nahi |
| `requirements.txt` | Python dependencies: `flask`, `flask-cors`, `psycopg2-binary`. Gunicorn ya auth library nahi. | `requirements.txt:1-3` |
| `README.md` | Setup guide (PostgreSQL create karna, `database.sql` run karna, Python packages install karna, app chalana). | `README.md:1-105`; password-related instructions `57-65` |
| `Documents/*.docx` | Course deliverables: SRS, SDS, DFD, ERD, EER, Semantic Net. | `Documents/docs_build/generate_docs.js:608-643` inko generate karta hai |
| `Documents/docs_build/generate_diagrams.py` | Matplotlib se architecture, DFD, ERD, EER aur semantic-net PNG diagrams banata hai. | `generate_diagrams.py:1-10`, `136-168`, `170-403` |
| `Documents/docs_build/generate_docs.js` | Node `docx` library se six Word documents generate karta hai. | `generate_docs.js:1-10`, `608-645` |
| `Documents/docs_build/package.json` | Docs generator ki npm dependencies: `docx`, `image-size`. | `package.json:1-6` |
| `Documents/docs_build/package-lock.json` | npm dependency lockfile. | `package-lock.json:1-188` |
| `Documents/docs_build/diagrams/*.png` | Generated diagrams jo Word docs mein embed hote hain. | `generate_diagrams.py:9-10`, `129-133` |
| `Documents/docs_build/node_modules/` | Third-party npm packages (docx, jszip, etc.). Project logic nahi. | `package-lock.json` |

---

## 2. Tech Stack aur Frontend–Backend Communication

### 2.1 Tech stack

| Layer | Technology | Evidence |
|---|---|---|
| Frontend | HTML5, inline CSS, vanilla JavaScript, Tailwind CSS (CDN), Lucide icons (CDN), Google Fonts | `index (1).html:1-12`, `655-1020` |
| Backend | Python + Flask, `flask-cors`, `psycopg2-binary` | `app.py:1-5`, `requirements.txt:1-3` |
| Database | PostgreSQL (`budget_db` default), `psycopg2` driver, `RealDictCursor` | `app.py:3-5`, `14-27`; `database.sql:1-109` |
| Dev server | Flask built-in server, `0.0.0.0`, port `PORT` env ya 5000 | `app.py:297-315` |
| Docs tooling | Python matplotlib, Node.js `docx` + `image-size` | `generate_diagrams.py:2-7`, `generate_docs.js:2-11`, `package.json:1-6` |

### 2.2 Frontend backend se kaise baat karta hai

1. Browser `GET /` open karta hai. Flask ka `home()` function current directory se `index (1).html` serve karta hai (`app.py:23`, `app.py:90-92`).
2. Page load hote hi `loadProfile()` chalta hai (`index (1).html:1016-1017`) aur `GET /api/profile` call karta hai (`index (1).html:829-832`).
3. Har API call `fetch` se hoti hai. Base URL JavaScript mein hardcoded hai:

```js
const API_BASE_URL = 'http://127.0.0.1:5000/api';
// const API_BASE_URL = 'https://smart-budget-manager.onrender.com/api';
```

Active URL `http://127.0.0.1:5000/api` hai (`index (1).html:660`); Render wala URL sirf comment mein hai (`index (1).html:662`). README bhi kehta hai ke online version ke liye manually URL swap karna hoga (`README.md:105`).

4. POST requests JSON bhejti hain (`Content-Type: application/json`), body `JSON.stringify(...)` se banti hai (`index (1).html:870-874`, `917-921`). Koi authentication header ya token nahi bheja jata.
5. Flask route `get_db()` se naya PostgreSQL connection kholta hai, parameterized SQL (`%s`) chalata hai, commit/rollback karta hai, aur `jsonify` se JSON response deta hai (`app.py:26-27`, `95-294`).
6. Frontend response ko `await response.json()` se parse karta hai (`index (1).html:831-832`, `876`, `923`, `960`, `991`). `response.ok` check nahi hota.
7. State sirf JavaScript memory mein hai: `currentUser`, `expenses`, `isProcessing` (`index (1).html:663-666`). Har 5 second mein `loadProfile()` dobara call hota hai (`index (1).html:1019-1020`).

### 2.3 CORS aur external resources

- Backend mein `CORS(app)` bina kisi origin restriction ke lagaya gaya hai (`app.py:8`). Iska matlab default configuration mein kisi bhi origin se API access allow hota hai. Jab page Flask ke `/` se serve ho raha ho to same-origin hota hai, lekin `index (1).html` ko directly file khol kar bhi chalane ke liye CORS allow kiya gaya hai (README: `README.md:75`). Security ke liye yeh overbroad hai.
- Frontend Tailwind, Lucide aur Google Fonts ko public CDN se load karta hai (`index (1).html:8-12`). In scripts par `integrity`/SRI attribute nahi hai. Docs khud admit karte hain ke CDN assets internet ki wajah se external dependency hain (`generate_docs.js:332`).

## 3. Features Table: Working / Partially Working / Missing

> Status **code-level** hai, kyunki live database par end-to-end test nahi kiya gaya. "Working" ka matlab hai ke code aur schema mein feature ka poora flow maujood hai, lekin valid DB setup aur valid input ki condition par.

| # | Feature | Status | Evidence aur wajah |
|---|---|---|---|
| 1 | Budget profile create/update | **Working** (single profile) | Form `index (1).html:499-528`; `saveProfile()` `852-891`; `POST /api/profile` `app.py:121-156`; `users` table `database.sql:15-22`. Sirf first row update hoti hai, multi-user nahi. |
| 2 | Saved profile aur expenses load karna | **Working** | `loadProfile()` `index (1).html:829-849`, initial call `1017`; `GET /api/profile` `app.py:108-118`; DB se `get_current_user` + `get_expenses` `30-66`. |
| 3 | Expense add karna (category, item, amount) | **Working** (valid input par) | Form `index (1).html:542-564`; `addExpense()` `894-946`; `POST /api/expenses` `app.py:172-239`; `expenses` table `database.sql:43-51`. Invalid input par 500 error aa sakta hai (Section 6). |
| 4 | Expense list dikhana | **Working** | `get_expenses()` `app.py:38-66`; `renderExpensesList()` `index (1).html:779-816`; oldest-first order `app.py:51`. |
| 5 | Single expense delete karna | **Partially working** | UI delete button index bhejta hai `index (1).html:807`, `956`; backend `OFFSET index` se delete karta hai `app.py:242-277`. Sequential single-tab use mein chalta hai, lekin concurrent/multi-tab mein galat expense delete ho sakta hai. |
| 6 | Clear all expenses | **Working** | Confirmation `index (1).html:980`; `DELETE /api/expenses/clear` call `987`; backend `DELETE ... WHERE user_id` `app.py:280-294`. |
| 7 | Dashboard Budget / Spent / Remaining / % | **Partially working** | UI `index (1).html:579-603`; calculation `719-755`. `totalSpent` **saare expenses ka all-time sum** hai (`721`), sirf current month ka nahi. Is liye "Monthly Overview" monthly nahi hai. |
| 8 | Budget status: ok / warning / danger | **Partially working** | Backend `budget_status()` `app.py:78-86`; frontend colors/messages `index (1).html:760-772`. Logic maujood hai, lekin all-time spending par lagta hai; `total_budget <= 0` par backend "ok" deta hai jabke frontend danger dikhata hai (`app.py:80-81` vs `index (1).html:760-763`). |
| 9 | Top spending category | **Working** (all-time) | Frontend `calculateStats()` `index (1).html:725-738`; display `752`. Monthly filter nahi hai; expenses na hon to "—". |
| 10 | Expense count | **Working** (all-time) | `index (1).html:750`; `expenses.length`. |
| 11 | "Month" stat card | **Partially working** | `index (1).html:751`: agar koi bhi expense hai to current month ka pehla 3-letter abbreviation dikhata hai, chahe expense kis month ka ho. Data se derive nahi hota. |
| 12 | Database monthly report (`monthly_summary` view) | **Partially working / UI se missing** | View `database.sql:92-109` mein bana hai, lekin `app.py` ya `index (1).html` mein iska koi use nahi (code search se verify). Semantics bhi galat hain: har month ke spending ko single lifetime `total_budget` se subtract karta hai (`database.sql:97-101`). |
| 13 | Expense ki date choose/backdate karna | **Missing** | Form mein date field nahi (`index (1).html:542-564`); API date accept nahi karta (`app.py:172-198`); DB default `CURRENT_DATE` (`database.sql:49`). Har expense server ki current date se save hota hai. |
| 14 | Expense edit/update karna | **Missing** | Koi `PUT`/`PATCH` route nahi; sirf add/delete/clear hain (`app.py:172-294`). UI mein bhi edit button nahi. |
| 15 | Multi-user accounts, login/logout, per-user data isolation | **Missing** | Koi auth/session/token nahi; `get_current_user()` hamesha first row uthata hai (`app.py:30-35`); frontend koi identity/token nahi bhejta (`index (1).html:828-1006`). |
| 16 | Server-side validation aur friendly JSON errors | **Partially working / missing** | Frontend basic checks karta hai (`index (1).html:856-863`, `903-910`), lekin backend raw values DB ko deta hai (`app.py:123-135`, `174-197`). DB constraint error par `psycopg2.Error` re-raise hota hai (`152-154`, `235-237`) => 500 HTML. |
| 17 | Per-month / historical budget | **Missing** | Sirf ek `users.total_budget` column hai (`database.sql:19`); koi period/month/year nahi. Docs isay future extension kehte hain (`generate_docs.js:440`). |
| 18 | Category management (add/edit/delete) | **Missing** (by design fixed) | Six fixed categories seed hoti hain (`database.sql:77-84`); UI dropdown fixed (`index (1).html:545-553`); unknown category API reject karta hai (`app.py:183-189`). |
| 19 | Currency selection / localization | **Missing** | Currency hardcoded `USD` aur symbol `$` (`index (1).html:586-590`, `705-712`); database mein currency column nahi. |
| 20 | Gunicorn / Render deployment readiness | **Partially working / missing** | `PORT` handling aur `0.0.0.0` bind sirf direct-run block mein hai (`app.py:312-315`). `requirements.txt` mein gunicorn nahi (`1-3`); API URL localhost (`index (1).html:660`); DB defaults localhost (`app.py:15-19`); koi Procfile/deploy config nahi. |
| 21 | Backend endpoints `GET /api/init` aur `GET /api/expenses` | **Working** (backend), frontend unused | Routes `app.py:95-105`, `159-169`. Frontend inhe kabhi call nahi karta; `loadProfile()` sirf `/api/profile` use karta hai (`index (1).html:831`). |
| 22 | Responsive UI aur toast feedback | **Working** | Responsive CSS/media queries `index (1).html:62-128`, `448-453`; toast helper `695-703`. |

---

## 4. All API Endpoints

Total **8 routes** hain: 1 HTML page route aur 7 API routes. Frontend in mein se sirf **5 API routes** call karta hai. `GET /api/init` aur `GET /api/expenses` backend mein maujood hain lekin frontend se unused hain.

### 4.1 Common response objects

`user` object ka shape (`app.py:69-75`):

```json
{
  "Name": "Ali",
  "Age": 22,
  "Total Budget": 2500.0,
  "Expenses": [
    {
      "Id": 1,
      "Category": "Food",
      "Item": "Groceries",
      "Amount": 45.5,
      "Month": "December",
      "Year": 2026
    }
  ]
}
```

`budget_status` object ka shape (`app.py:78-86`):

```json
{ "status": "ok | warning | danger", "message": "..." }
```

### 4.2 Endpoint table

| # | Method & Path | Request body | Success response | Error / other response | Frontend caller |
|---|---|---|---|---|---|
| 1 | `GET /` | None | `200` HTML: `index (1).html` served from current directory (`app.py:90-92`) | File na mile to 404/HTML error | Browser page load / Flask root |
| 2 | `GET /api/init` | None | `200 {"success": true, "user": null}` agar koi user nahi; warna `{"success": true, "user": {...}}` (`app.py:95-105`) | DB error unhandled => 500 HTML (koi `except` nahi, sirf `finally`) | **Koi frontend call nahi** |
| 3 | `GET /api/profile` | None | `200 {"success": true, "user": {...}}` agar profile hai (`app.py:108-118`) | No profile: `200 {"success": false, "message": "No profile found"}` (`115`). DB error => 500 HTML. | `loadProfile()` `index (1).html:831`; initial load `1017`; auto-refresh `1020`; after save/add/delete/clear (`879`, `928`, `963`, `994`) |
| 4 | `POST /api/profile` | JSON: `{ "name": string, "age": int, "total_budget": number }` (`index (1).html:870-874`) | `200 {"success": true, "user": {...}}`. Agar first user nahi to INSERT, warna UPDATE (`app.py:121-156`) | Missing/invalid values par DB constraint error => `psycopg2.Error` re-raised => 500 HTML; koi 400 JSON validation response nahi (`app.py:152-154`) | `saveProfile()` `index (1).html:870-874` |
| 5 | `GET /api/expenses` | None | `200 {"success": true, "expenses": [...]}`; no profile par empty list (`app.py:159-169`) | DB error unhandled => 500 HTML | **Koi frontend call nahi** |
| 6 | `POST /api/expenses` | JSON: `{ "category": string, "item": string, "amount": number }` (`index (1).html:917-921`) | `200 {"success": true, "expense": {...}, "budget_status": {...}}` (`app.py:230-234`) | No profile: `400 {"success": false, "message": "Create profile first"}` (`180-181`). Unknown category: `400 {"success": false, "message": "Unknown category"}` (`188-189`). DB constraint/length/numeric error => 500 HTML (`235-237`). | `addExpense()` `index (1).html:917-921` |
| 7 | `DELETE /api/expenses/<int:index>` | None; `index` path mein 0-based list position (`app.py:244-246`) | `200 {"success": true}` (`app.py:272`) | No profile: `400 {"success": false, "message": "No profile"}` (`251-252`). Index out of range: `404 {"success": false, "message": "Expense not found"}` (`270-271`). DB error => 500 HTML. | `deleteExpenseByIndex(index)` `index (1).html:949-958`; button click `807` |
| 8 | `DELETE /api/expenses/clear` | None | `200 {"success": true}`; current user ke saare expenses delete; user na ho to no-op (`app.py:280-294`) | DB error => 500 HTML | `clearAllExpenses()` `index (1).html:976-989` |

### 4.3 Important API notes

- **Authentication nahi hai:** kisi bhi endpoint par login, token, session ya API key check nahi hota (`app.py:7-8`, `90-294`).
- **Authorization nahi hai:** expenses hamesha `get_current_user(cur)` ke through first user se scope hote hain, request se user identify nahi hota (`app.py:30-35`, `163-167`, `178-198`, `249-266`, `284-288`).
- **Delete by index:** backend `OFFSET %s LIMIT 1` use karta hai, jahan `%s` frontend ka rendered index hai (`app.py:254-266`). Yeh ID-based delete nahi hai, is liye stale list ya concurrent changes par galat row delete ho sakti hai.
- **`/api/init` aur `GET /api/expenses` duplicate/unused:** `/api/init` aur `/api/profile` almost same data dete hain; frontend `/api/profile` use karta hai. `GET /api/expenses` bhi unused hai (`app.py:95-118`, `159-169`).
- **Error format consistent nahi:** JSON validation errors sirf 3 cases mein hain (no profile, unknown category, not found). Baqi DB errors Flask ke default 500 HTML page par jate hain, jise frontend `response.json()` parse nahi kar pata.
- **Endpoint count docs se mismatch:** `generate_docs.js:418` "6 REST endpoints" kehta hai, lekin usi file ki appendix `400-406` mein 7 endpoints list hain; actual code mein bhi 7 API routes hain. Low-severity documentation inconsistency.

---

## 5. Current Data Storage

### 5.1 Data kahan aur kaise save hota hai?

- **Database:** PostgreSQL, default database name `budget_db`; connection settings `DB_CONFIG` mein environment variables `PG_HOST`, `PG_PORT`, `PG_DB`, `PG_USER`, `PG_PASSWORD` se aate hain (`app.py:14-20`). Default host `localhost`, port `5432`, user `postgres` hain. Password ke liye source mein ek hardcoded fallback maujood hai; value yahan deliberately redact ki gayi hai (`app.py:19`).
- **Driver:** `psycopg2`, results ke liye `RealDictCursor` (`app.py:4-5`, `99`).
- **Connection pattern:** Har request apna naya connection `get_db()` se kholti hai aur `finally` mein close karti hai (`app.py:26-27`, e.g. `97-105`, `110-118`, `124-156`). Koi connection pool nahi.
- **Writes:** `POST /api/profile`, `POST /api/expenses`, `DELETE /api/expenses/<index>`, `DELETE /api/expenses/clear` `conn.commit()` karte hain (`app.py:149`, `220`, `268`, `288`). Write routes `psycopg2.Error` par `conn.rollback()` karke error dubara raise karte hain (`152-154`, `235-237`, `273-275`, `290-292`).
- **Reads:** `GET /api/init`, `/api/profile`, `/api/expenses` sirf SELECT karte hain (`app.py:95-118`, `159-169`).
- **JSON file / localStorage / SQLite:** Kahin bhi persistent file storage ya browser storage nahi hai. `budget_data.json` sirf README mein purani history ke tor par mention hai (`README.md:3`), file maujood nahi. JSON sirf API request/response format hai.
- **Old console script:** `BudgetManager(2).py` sirf in-memory list/dict use karta hai (`budget_list` line `8`, `budget_info` lines `69-77`, append line `110-112`); exit par data khatam. Yeh web app ki database se connect nahi hai.

### 5.2 Full data structure

#### Tables aur columns (`database.sql`)

| Table | Column | Type / Default | Constraints | Evidence |
|---|---|---|---|---|
| `users` | `user_id` | `SERIAL` | `PRIMARY KEY` | `database.sql:16` |
| `users` | `name` | `VARCHAR(100)` | `NOT NULL` | `17` |
| `users` | `age` | `INTEGER` | `NOT NULL`, `CHECK (age BETWEEN 1 AND 120)` | `18` |
| `users` | `total_budget` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (total_budget >= 0)` | `19` |
| `users` | `created_at` | `TIMESTAMPTZ` default `NOW()` | `NOT NULL` | `20` |
| `users` | `updated_at` | `TIMESTAMPTZ` default `NOW()` | `NOT NULL`; trigger update par refresh karta hai | `21`, `60-71` |
| `categories` | `category_id` | `SERIAL` | `PRIMARY KEY` | `32` |
| `categories` | `category_name` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | `33` |
| `expenses` | `expense_id` | `SERIAL` | `PRIMARY KEY` | `44` |
| `expenses` | `user_id` | `INTEGER` | `NOT NULL`, FK -> `users(user_id)` `ON DELETE CASCADE` | `45` |
| `expenses` | `category_id` | `INTEGER` | `NOT NULL`, FK -> `categories(category_id)` (default `NO ACTION`) | `46` |
| `expenses` | `item` | `VARCHAR(150)` | `NOT NULL` | `47` |
| `expenses` | `amount` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (amount > 0)` | `48` |
| `expenses` | `expense_date` | `DATE` default `CURRENT_DATE` | `NOT NULL` | `49` |
| `expenses` | `created_at` | `TIMESTAMPTZ` default `NOW()` | `NOT NULL` | `50` |

#### Additional database objects

- **Indexes:** `idx_expenses_user` on `expenses(user_id)` aur `idx_expenses_date` on `expenses(expense_date)` (`database.sql:54-55`).
- **Trigger:** `trg_users_updated_at`, `BEFORE UPDATE ON users`, function `set_updated_at()` `NEW.updated_at = NOW()` karta hai (`database.sql:60-71`).
- **Seed data:** `categories` mein 6 rows: Food, Transport, Shopping, Bills, Entertainment, Other; `ON CONFLICT DO NOTHING` (`database.sql:77-84`).
- **View `monthly_summary`:** `users` aur `expenses` join karke per user per month `expense_count`, `total_spent`, `remaining` deta hai (`database.sql:92-109`). **Yeh view app mein kahin use nahi hota**; aur `remaining = total_budget - us month ka total_spent` calculate karta hai, jo lifetime budget aur monthly spend ko mix karta hai.
- **Derived fields:** `Month` aur `Year` columns mein store nahi hote; `get_expenses()` `expense_date` se `TRIM(TO_CHAR(..., 'Month'))` aur `EXTRACT(YEAR ...)` se derive karta hai (`app.py:46-47`). `Id` API mein `expense_id` hai (`app.py:58`).

#### Relationships

- `users` 1 : N `expenses` — ek user ke many expenses; har expense ka ek user zaroori (`expenses.user_id NOT NULL`, FK `database.sql:45`). User delete hone par uske expenses cascade delete (`line 45`).
- `categories` 1 : N `expenses` — ek category many expenses ko classify karti hai; har expense ki ek category zaroori (`expenses.category_id NOT NULL`, FK `database.sql:46`). Category delete default `NO ACTION` se block hogi.

#### API-level data structure

Backend frontend ko snake_case DB columns ko PascalCase/space wali JSON keys mein convert karke deta hai (`app.py:56-75`):

```text
User:
  Name           <- users.name
  Age            <- users.age
  Total Budget   <- float(users.total_budget)
  Expenses[]:
    Id           <- expenses.expense_id
    Category     <- categories.category_name
    Item         <- expenses.item
    Amount       <- float(expenses.amount)
    Month        <- expense_date se month name
    Year         <- expense_date se year
```

#### Actual database state limitations

1. **One global profile:** `get_current_user()` first row (`ORDER BY user_id LIMIT 1`) leta hai (`app.py:30-35`). Table multiple rows rakh sakta hai, lekin app effectively sirf sab se chhote `user_id` wale user ko use karta hai; baqi rows unreachable/orphan ban jati hain.
2. **One lifetime budget:** `users.total_budget` ek hi value hai; na month/year, na budget history. UI isay "Total Monthly Budget" kehti hai (`index (1).html:523`) lekin DB mein monthly period nahi hai (`database.sql:19`).
3. **All-time aggregation:** expenses load/aggregate karte waqt koi date filter nahi (`app.py:38-66`, `216-218`; `index (1).html:719-723`). Budget status aur dashboard pure lifetime totals dikhate hain.
4. **Expense date fixed to today:** API date input nahi leta aur DB default `CURRENT_DATE` use karta hai (`database.sql:49`, `app.py:191-198`). Purani dates ya future dates add karna possible nahi (direct SQL ke ilawa).
5. **No soft delete/audit/edit:** Expenses ka koi `updated_at` ya audit trail nahi; delete physical hota hai (`app.py:254-266`, `287`). Expense edit ka feature nahi.
6. **No account/auth tables:** users table mein email/password/auth ID nahi; koi login identity nahi.

### 5.3 Gunicorn ke under app chalne par data load hota hai?

**Startup par nahi; per request par.**

- Gunicorn WSGI object `app` ko import karta hai, misal ke tor par `gunicorn app:app` (repo mein gunicorn command/config maujood nahi, yeh standard example hai).
- Import ke waqt module-level code chalta hai: imports, `app = Flask(__name__)`, `CORS(app)`, `DB_CONFIG`, `FRONTEND_FILE`, aur function definitions (`app.py:1-96`).
- `if __name__ == "__main__":` block (lines `297-315`) **gunicorn ke under nahi chalta**, kyunki imported module ka `__name__` `"app"` hota hai, `"__main__"` nahi. Is liye:
  - startup wali "Connected to PostgreSQL..." / "Could NOT connect..." check print nahi hoti;
  - `app.run(host="0.0.0.0", port=port)` nahi chalta (theek hai, gunicorn server chalata hai);
  - koi table/schema auto-create ya seed nahi hota.
- Data startup par memory mein load nahi hota. Har API request apna DB connection kholti hai aur SQL execute karti hai (`app.py:97-105`, `110-118`, etc.). Browser page kholne par JS `loadProfile()` `GET /api/profile` call karta hai aur data us waqt DB se aata hai (`index (1).html:829-849`, `1017`).
- Agar multiple gunicorn workers hain, har worker independent hai; state worker memory mein nahi, database mein hai (single source of truth), lekin har request naya DB connection banati hai (pool nahi).

### 5.4 Render par restart/redeploy ke baad kya hota hai?

Yeh is baat par depend karta hai ke Render par **kaunsa database** configure hai. Repo mein deployment config nahi hai, is liye exact Render settings verify nahi ki ja saktin; yeh scenarios code se explain hain:

**Scenario A — Render web service + managed PostgreSQL (Render Postgres ya Supabase) aur sahi `PG_*` env vars**

- Web service restart/redeploy par app process naya start hota hai, lekin data managed PostgreSQL mein rehta hai. App ka koi local file data nahi hai jo delete ho.
- Redeploy ke baad browser page load hoga, `loadProfile()` API call karega, aur wahi DB rows wapas aa jayengi.
- Schema aur seed categories pehle se us cloud database mein apply honi chahiye, warna pehli request par connection error ya "Unknown category" aayega.
- Managed DB provider/plan par data retention aur backups depend karte hain; free plan expire/delete hone par data bhi ja sakta hai (current provider terms check karein).

**Scenario B — Render web service default/local settings ke saath**

- `DB_CONFIG` defaults `host=localhost`, `db=budget_db`, `user=postgres` use karta hai (`app.py:14-20`). Render container ke andar `localhost` ka matlab Render ka apna container hota hai, aap ke PC ka PostgreSQL nahi; wahan PostgreSQL nahi hoga, is liye har API call connection error degi.
- Agar `PG_*` env vars set hi nahi hain to Render par app practically data load nahi kar payega, aur HTML page load hone ke baad `loadProfile()` ka fetch fail hoga (UI mein silent console error, `index (1).html:846-848`).
- Render ka local filesystem ephemeral hota hai; agar kabhi SQLite/JSON file wahan save ki jati to restart/redeploy par data delete hota. Abhi aisa koi file storage nahi hai, is liye yeh issue apply nahi hota — lekin cloud DB use karna zaroori hai.

**Deployment blockers jo is repo mein dikhte hain**

1. `requirements.txt` mein `gunicorn` nahi (`requirements.txt:1-3`), aur na koi `Procfile`/`render.yaml` start command define karta hai. Render par `gunicorn app:app` chalane ke liye gunicorn install karna aur `0.0.0.0:$PORT` par bind karna hoga.
2. `DB_CONFIG` sirf alag `PG_*` variables padhta hai; single `DATABASE_URL` ya `sslmode` option support nahi karta (`app.py:14-20`). Cloud PostgreSQL providers aksar connection string + TLS dete hain; env vars manually set karne honge ya code update karna hoga.
3. Frontend ka active API URL `http://127.0.0.1:5000/api` hai (`index (1).html:660`). Render par hosted page browser mein khulega aur us page ka JS **visitor ke computer ka localhost** call karega, Render backend nahi. Jab tak URL relative `/api` ya Render URL par switch na ho, cloud deployment ka frontend backend se baat nahi karega. README khud manual swap kehta hai (`README.md:105`).
4. `home()` current working directory se file serve karta hai (`send_from_directory(".", FRONTEND_FILE)`, `app.py:92`), module directory se nahi. Gunicorn agar project root se start ho to theek hai; warna `/` par file na milne ka risk hai.
5. Schema `database.sql` manually run karna padta hai; app ke paas migration/auto-init nahi (`README.md:27-48`). Render par fresh DB ke liye yeh step alag se karna hoga.
6. `app.py:297-315` ka connection check gunicorn mein skip hota hai, is liye galat credentials/DB ka pata startup par nahi, pehli request par 500 se chalta hai.

### 5.5 Storage design ki summary limitations

- Single-user global profile, multi-user isolation nahi.
- Single lifetime budget, monthly budget entity nahi.
- Dashboard/status all-time hain, monthly nahi; `monthly_summary` unused.
- Expense date change nahi ho sakti.
- Delete-by-index fragile hai.
- Server-side constraints partial hain; app validation nahi.
- Per-request connection, koi pool/timeout/health check nahi.
- Security: no auth, no RLS, open CORS, hardcoded password fallback.
- Cloud config missing; manual DB setup.

---

## 6. Bugs aur Security Issues (Severity Order)

Severity definition: **Critical** = data leak/loss ya complete auth bypass; **High** = major functional/security/deployment failure; **Medium** = data integrity or reliability issue; **Low** = minor/edge/doc issue.

| ID | Severity | Issue | Evidence | Impact aur fix direction |
|---|---|---|---|---|
| CR-1 | **Critical** | Source mein hardcoded default DB password fallback | `app.py:19` (value redacted); README source file edit karne ko kehta hai `README.md:57-65`; `.gitignore` absent | Repo/course submission share hone par DB credential leak; default password se unauthorized DB access possible. Fix: fallback remove karein, `PG_PASSWORD`/`DATABASE_URL` required karein, missing ho to startup fail; password rotate karein; `.env` ignore karein. |
| CR-2 | **Critical** | Koi authentication nahi | `app.py:7-8`, `90-294`; frontend mein koi login/token nahi (`index (1).html:828-1006`) | Jise bhi network access mile (public Render URL ya local network) woh saara data read/change/delete kar sakta hai. Fix: Supabase Auth/JWT ya Flask-Login + password hash; har `/api/*` route protect karein; 401 JSON return karein. |
| CR-3 | **Critical** | Saare users ka data ek hi first profile par share hota hai | `get_current_user()` first row uthata hai `app.py:30-35`; har route isi user ko use karta hai (`100-103`, `113-116`, `163-167`, `178-198`, `249-266`, `284-288`) | Do alag browsers/users ek hi profile aur expenses dekhte/edit/delete karte hain; privacy aur integrity dono khatam. Naya user doosra profile insert bhi nahi kar sakta; existing first row update ho jati hai. Fix: authenticated `user_id` har query mein lagayein; users table ko auth identity se link/unique karein. |
| CR-4 | **Critical** | Wildcard CORS | `CORS(app)` `app.py:8` | Koi bhi website browser se API call kar ke response read kar sakti hai; no-auth ke saath cross-origin data theft/modification possible. Fix: allowed origins ko env-based allowlist karein; same-origin hosting par CORS zaroorat na ho to off karein; local dev ke liye alag narrow config. |
| HI-1 | **High** | Deployment API URL hardcoded localhost | Active `http://127.0.0.1:5000/api` `index (1).html:660`; Render URL sirf comment `662`; README manual swap `README.md:105` | Render par hosted page visitor ke localhost ko call karega; API fail. Fix: relative `/api` base (same origin) ya runtime config; hardcoded machine-specific URL remove. |
| HI-2 | **High** | Server-side validation missing + uncaught DB errors | Raw `data.get(...)` `app.py:123-135`, `174-197`, `197`; DB CHECKs `database.sql:17-19`, `47-48`; `except psycopg2.Error: raise` `152-154`, `235-237`, `273-275`, `290-292`; GET routes mein `except` hi nahi (`95-118`, `159-169`); `request.json` bhi try ke bahar | Missing/wrong type/out-of-range/long values DB error dete hain aur 500 HTML aata hai; frontend `response.json()` fail hota hai aur "Error connecting to server" dikhata hai. `name`/`item` blank whitespace DB accept kar leta hai; `total_budget=0` DB allow karta hai jabke UI >0 maangta hai. Fix: JSON schema/type/length/range validation, proper 400/422 JSON errors, global error handlers, DB errors log karke safe JSON 500. |
| HI-3 | **High** | "Monthly" budget/report actually monthly nahi | UI labels `index (1).html:523`, `577`; ek `users.total_budget` `database.sql:19`; all-time sum `app.py:216-218`, `index (1).html:719-723`; `monthly_summary` unused `database.sql:92-109`; date fixed `database.sql:49` | Month change hone par bhi purane expenses total/remaining/status mein count hote hain; per-month budget history nahi; DBMS project ke liye major design gap. Fix: separate `budgets` table per user+year+month, expense date input, period-filtered queries, dashboard monthly summary use kare. |
| HI-4 | **High** | 5-second polling user ke form inputs overwrite karta hai | `setInterval(loadProfile, 5000)` `index (1).html:1020`; `loadProfile` inputs set karta hai `836-838`; poll `isProcessing`/focus check nahi karta | User profile form type kar raha ho to har 5 sec mein uska input purani DB value se replace ho sakta hai; save ke waqt race bhi possible. Fix: polling remove karein ya sirf list/dashboard refresh karein, dirty/focused inputs na chhuein; `isProcessing` aur request cancellation/versioning use karein. |
| HI-5 | **High** | Profile creation race se duplicate users | `get_current_user` check `app.py:127-128`, phir INSERT `129-137`; `users` par koi unique business key nahi (`database.sql:15-22`) | Do concurrent first-time `POST /api/profile` dono NULL dekh kar do rows insert kar sakte hain; baad mein hamesha pehli row use hogi, doosri orphan. Fix: auth user_id ko PK/UNIQUE banayein aur atomic `INSERT ... ON CONFLICT DO UPDATE` use karein. |
| HI-6 | **High** | Cloud deployment ke liye config/adarsh missing | `requirements.txt:1-3` mein gunicorn nahi; root mein Procfile/render.yaml nahi; `DB_CONFIG` localhost `app.py:14-20`; no `DATABASE_URL`/`sslmode`; `home()` cwd-relative `app.py:92`; schema manual `README.md:27-48` | Render/gunicorn par start command, DB connection, TLS, schema aur frontend path fail ho sakte hain. Fix: gunicorn add karein, start command `gunicorn app:app --bind 0.0.0.0:$PORT`, env-based `DATABASE_URL`/`PG_*` + SSL, absolute frontend path, migration script, health endpoint. |
| ME-1 | **Medium** | Delete-by-index race / fragile identity | UI index `index (1).html:793-807`, `956`; SQL `OFFSET %s LIMIT 1` `app.py:254-266` | Agar doosra tab/client beech mein add/delete kare to index shift ho jata hai aur galat expense delete ho sakta hai; API resource identity `expense_id` hai lekin delete position se hota hai. Fix: route `/api/expenses/<int:expense_id>` aur `DELETE ... WHERE expense_id=%s AND user_id=%s`. |
| ME-2 | **Medium** | Per-request DB connections, no pool/timeouts; GET routes mein rollback handling nahi | `get_db()` har request `app.py:97`, `110`, `124`, `161`, `176`, `247`, `283`; `conn = get_db()` try ke bahar; GET routes `95-118`, `159-169` mein `except` nahi | Zyada traffic par Postgres connection limit khatam ho sakti hai; DB slow/lock ho to request latak sakti hai; read error par transaction cleanup consistent nahi. Fix: connection pool (e.g. `psycopg2.pool`/SQLAlchemy), `connect_timeout`/`statement_timeout`, ek consistent error/rollback pattern. |
| ME-3 | **Medium** | DB constraints adhoori / semantics weak | `name`/`item` par sirf `NOT NULL` (`database.sql:17`, `47`), blank allowed; `total_budget >= 0` (`19`) vs UI >0 (`index (1).html:524`, `860`); date/no-period/no-currency constraints nahi | Empty strings, zero budget aur ambiguous monthly/lifetime budget jaisa invalid data DB mein aa sakta hai. Fix: `CHECK (btrim(name) <> '')`, `CHECK (btrim(item) <> '')`, positive budget, `budgets` period table; app validation ke saath. |
| ME-4 | **Medium** | Frontend error handling kamzor | Har fetch `response.json()` direct (`index (1).html:832`, `876`, `923`, `960`, `991`); `response.ok` check nahi; `saveProfile` error message ignore karta hai (`881`); `loadProfile` sirf `console.error` (`846-848`), UI toast nahi | 500/HTML ya network failure par user ko generic "Error connecting to server" milta hai ya kuch nahi; server ka validation message zaya hota hai. Fix: shared `apiFetch` jo `ok` check kare, safe JSON parse kare, 401 par login redirect kare, server `message` dikhaye. |
| LO-1 | **Low** | Budget zero par backend/frontend status mismatch | Backend `total_budget <= 0` => "ok" `app.py:80-81`; frontend `totalSpent > totalBudget` => danger `index (1).html:760-763`; DB allows 0 `database.sql:19` | Direct API se budget 0 set ho to add-expense response "ok" kehta hai jabke dashboard "Danger" dikhata hai. Fix: budget > 0 enforce karein ya dono jagah same edge rule rakhein. |
| LO-2 | **Low** | HTTP semantics inconsistent | `GET /api/profile` no profile par `200` with `success:false` `app.py:114-115`; `GET /api/profile` aur `/api/init` duplicate behaviour; DB errors 500 HTML | Clients status code par bharosa nahi kar sakte; API integration/error handling confusing. Fix: 404/204/401 jaise proper status codes aur consistent error envelope. |
| LO-3 | **Low** | XSS escaping adhoora + CDN scripts bina SRI | `innerHTML` use `index (1).html:783-813`; `escapeHtml` sirf `& < >` replace karta hai (`818-826`); `Month`/`Year` unescaped `801`; CDN `8-12` | Current Month/Year DB-derived hain aur Category seed-controlled hai, is liye practical risk low hai; lekin future mein user/admin-controlled category ya date formatting ke saath risk barh sakta hai. Fix: textContent/prefer DOM nodes, complete escaping, SRI ya self-host assets. |
| LO-4 | **Low** | Docs vs implementation mismatches | `generate_docs.js:418` "6 REST endpoints" vs `400-406` 7; docs item validation "application validation" `392` lekin backend validation nahi; EER monthly budget ko "realised today" jaisa describe karta hai `440` jabke schema mein budgets table nahi | Viva/report mein teacher cross-question kar sakta hai. Fix: report/docs ko actual code ke mutabiq update karein ya missing features implement karein. |
| LO-5 | **Low** | Legacy console script top-level side effects | Prompts aur infinite loop module level par `BudgetManager(2).py:59-154`; global `budget_info` functions mein use `35`, `46`, `50`; no validation/try | Import karne par interactive loop chal jayega; maintenance ke liye confusing. Web app se use nahi hota. Fix: archive karein ya `main()` + `if __name__ == "__main__"` ke andar le jayein. |

### 6.1 Important positive security observations

- **SQL injection ke liye queries parameterized hain:** har value `%s` placeholder se bind hoti hai, string concatenation nahi hai (e.g. `app.py:32-34`, `40-54`, `129-147`, `183-197`, `254-266`). `OFFSET %s` bhi parameterized hai. Is liye obvious SQL injection nahi mila.
- **Secrets environment se override ho sakte hain:** `PG_PASSWORD` env var use hota hai, lekin hardcoded fallback aur README ki source-edit instruction is acha practice ko weak karti hai (`app.py:14-20`, `README.md:57-65`).
- **Transactions write routes mein hain:** commit/rollback pattern maujood hai (`app.py:149-156`, `220-239`, `268-277`, `288-294`), lekin errors client ko JSON mein convert nahi hote.
- **XSS current data par mostly controlled hai:** `Item` aur `Category` escape hote hain (`index (1).html:800-801`), lekin future inputs ke liye escaping ko complete karna chahiye.

---

## 7. DBMS Gap Analysis

### 7.1 Entities aur attributes (jo actually implemented hain)

| Entity / Table | Attributes | Primary key / important notes |
|---|---|---|
| **USER** → `users` | `user_id`, `name`, `age`, `total_budget`, `created_at`, `updated_at` | PK: `user_id` (`database.sql:16`). App effectively ek hi user use karta hai (`app.py:30-35`). |
| **CATEGORY** → `categories` | `category_id`, `category_name` | PK: `category_id`; `category_name` NOT NULL UNIQUE (`database.sql:32-33`). Six fixed rows seed hoti hain (`77-84`). |
| **EXPENSE** → `expenses` | `expense_id`, `user_id`, `category_id`, `item`, `amount`, `expense_date`, `created_at` | PK: `expense_id`; `user_id` FK → `users`; `category_id` FK → `categories` (`database.sql:44-50`). |
| **MONTHLY_SUMMARY** → view (entity nahi) | `user_id`, `name`, `total_budget`, `year`, `month`, `expense_count`, `total_spent`, `remaining` | Derived reporting view, koi table/PK nahi; app isay use nahi karta (`database.sql:92-109`). |

**Derived / missing concepts:**

- `Month` aur `Year` API response mein derived attributes hain, stored columns nahi (`app.py:46-47`). `total_spent`, `remaining`, `budget_status` bhi derived hain (`app.py:216-234`, `index (1).html:719-740`).
- Docs ka EER **MONTHLY BUDGET** (weak entity, partial key `month_year`) aur **REPORT** dikhata hai, lekin schema mein `budgets` ya `reports` table nahi hai. Docs khud kehte hain ke yeh "designed-in extension point" hai / natural extension `total_budget` se hota hai (`generate_docs.js:440`, `generate_docs.js:571-575`). Is liye isay implemented entity nahi mana ja sakta.
- **Account/Auth** entity missing: users ke paas email/username/password/auth UUID jaisi identity nahi.
- **Recurring expense** specialisation docs mein future extension hai, DB mein nahi (`generate_docs.js:575`).

### 7.2 Relationships, PK/FK aur participation

| Relationship | Cardinality | Physical implementation | Evidence |
|---|---|---|---|
| `USER` **records** `EXPENSE` | 1 : N (one user, zero-to-many expenses; har expense ka exactly one user) | `expenses.user_id NOT NULL REFERENCES users(user_id) ON DELETE CASCADE` | `database.sql:45`; ERD docs `generate_docs.js:558` |
| `CATEGORY` **classifies** `EXPENSE` | 1 : N (one category, zero-to-many expenses; har expense ki exactly one category) | `expenses.category_id NOT NULL REFERENCES categories(category_id)` (delete default `NO ACTION`) | `database.sql:46`; docs `generate_docs.js:559` |

- **PKs:** `users.user_id`, `categories.category_id`, `expenses.expense_id` (`database.sql:16`, `32`, `44`).
- **FKs:** `expenses.user_id`, `expenses.category_id` (`database.sql:45-46`).
- **Weak/derived relationship:** Expense ko us ke month ke budget se physically link karne wala koi FK nahi; budget sirf `users.total_budget` hai. Yeh gap hai.
- **Uniqueness:** `categories.category_name` unique (`database.sql:33`), lekin `users` mein koi unique identity key nahi; is liye ek se zyada profile rows possible hain.

### 7.3 Constraints: present vs missing

| Constraint type | Present | Missing / gap |
|---|---|---|
| `NOT NULL` | `users.name`, `age`, `total_budget`; `categories.category_name`; `expenses.user_id`, `category_id`, `item`, `amount`, `expense_date` (`database.sql:17-19`, `33`, `45-49`) | Auth identity/email/password fields ka concept hi nahi. |
| `PRIMARY KEY` | Teeno tables par surrogate `SERIAL` PK (`database.sql:16`, `32`, `44`) | Users ke liye singleton/unique profile constraint nahi; race se duplicate rows possible (`app.py:127-137`). |
| `FOREIGN KEY` | `expenses.user_id` → `users` cascade; `expenses.category_id` → `categories` (`database.sql:45-46`) | Expenses aur per-month budget ke darmiyan FK/logical period link nahi. |
| `UNIQUE` | `categories.category_name` (`database.sql:33`) | `users` mein email/auth ID unique nahi; `budgets` table hi nahi. |
| `CHECK` | `age BETWEEN 1 AND 120`; `total_budget >= 0`; `amount > 0` (`database.sql:18-19`, `48`) | `name`/`item` blank whitespace allowed; `total_budget > 0` nahi (0 allowed); date range/period validity nahi; currency nahi. |
| `DEFAULT` | `created_at`, `updated_at` = `NOW()`, `expense_date` = `CURRENT_DATE` (`database.sql:20-21`, `49-50`) | Expense date user-controlled nahi; month/year stored nahi (derived, jo design ke liye theek hai). |
| Trigger | `users.updated_at` refresh (`database.sql:60-71`) | `budgets`/`expenses` update trigger nahi; expenses ka edit feature hi nahi. |
| Indexes | `expenses(user_id)`, `expenses(expense_date)` (`database.sql:54-55`) | Common filter/order `(user_id, expense_date)` composite index nahi; monthly budget table na hone se us par index nahi. |
| Auth/RLS | Kuch nahi | Koi authentication, authorization, row-level security ya ownership policy nahi. |

### 7.4 Normalization up to 3NF

**Functional dependencies (implemented base tables):**

- `users`: `user_id → name, age, total_budget, created_at, updated_at`
- `categories`: `category_id → category_name` aur `category_name → category_id` (dono candidate keys)
- `expenses`: `expense_id → user_id, category_id, item, amount, expense_date, created_at`

| Normal form | Analysis | Result |
|---|---|---|
| **1NF** | Har column atomic hai; koi repeating group ya multi-valued column nahi. Har expense alag row hai; category sirf `category_id` FK ke through aati hai, category name expenses mein duplicate nahi hoti. `Month`/`Year` derived hain, stored nahi. | **Satisfies 1NF** |
| **2NF** | Teeno base tables ke paas single-column surrogate primary keys (`user_id`, `category_id`, `expense_id`) hain. Non-key attributes poori primary key par depend karte hain; partial dependency ka sawal hi nahi. | **Satisfies 2NF** |
| **3NF** | Non-key attributes ke darmiyan transitive dependency nahi: `expenses` mein category name store nahi, sirf FK; users mein budget status/total spent store nahi; categories mein sirf name. Har non-key attribute candidate key par direct depend karta hai. | **Satisfies 3NF** (base tables), BCNF bhi in columns par hold karta hai |

**Caveat:** Schema normalization ke hisaab se theek hai, lekin **requirement modeling** adhoori hai. "Monthly budget" ka concept `users.total_budget` mein force kiya gaya hai, jo ek non-periodic attribute hai; is liye monthly budget ko normalize karna hi nahi ho sakta jab tak `budgets(user_id, budget_year, budget_month, limit_amount)` jaisa table na bane. Agar `monthly_summary` ko base table bana kar `total_spent`/`remaining` store karne lagte to redundancy/3NF violation hota; abhi woh view mein calculate hote hain, jo acha hai — bas formula galat hai (`database.sql:97-101`).

### 7.5 ER Diagram (current implemented schema)

```mermaid
erDiagram
    USERS ||--o{ EXPENSES : "records"
    CATEGORIES ||--o{ EXPENSES : "classifies"

    USERS {
        int user_id PK
        varchar name
        int age
        numeric total_budget
        timestamptz created_at
        timestamptz updated_at
    }

    CATEGORIES {
        int category_id PK
        varchar category_name UK
    }

    EXPENSES {
        int expense_id PK
        int user_id FK
        int category_id FK
        varchar item
        numeric amount
        date expense_date
        timestamptz created_at
    }
```

### 7.6 Recommended target ER Diagram (monthly budgets + auth)

Yeh target ERD hai jo Section 8 ke proposed schema se match karta hai. `USERS` ka `user_id` Supabase Auth user ID (UUID) hoga. `BUDGETS` aur `EXPENSES` ke darmiyan relation period (`budget_year`, `budget_month` vs `expense_date`) se **logical** hai; is liye dashed non-identifying line use ki gayi hai, physical FK nahi.

```mermaid
erDiagram
    USERS ||--o{ BUDGETS : "sets"
    USERS ||--o{ EXPENSES : "records"
    CATEGORIES ||--o{ EXPENSES : "classifies"
    BUDGETS ||..o{ EXPENSES : "covers via month/year (logical)"

    USERS {
        uuid user_id PK
        varchar name
        int age
        timestamptz created_at
        timestamptz updated_at
    }

    CATEGORIES {
        smallint category_id PK
        varchar category_name UK
    }

    BUDGETS {
        bigint budget_id PK
        uuid user_id FK
        smallint budget_year
        smallint budget_month
        numeric limit_amount
        timestamptz created_at
        timestamptz updated_at
    }

    EXPENSES {
        bigint expense_id PK
        uuid user_id FK
        smallint category_id FK
        varchar item
        numeric amount
        date expense_date
        timestamptz created_at
    }
```

### 7.7 DBMS gaps summary

1. **Entity gap:** `BUDGET` per month/year missing; `ACCOUNT/AUTH` missing; docs ke REPORT/recurring constructs implemented nahi.
2. **Relationship gap:** Expenses ko monthly budget se link karne wala period-based relationship nahi; users aur auth identity ka relationship nahi.
3. **Attribute gap:** `total_budget` period ke baghair; expense date input nahi; currency nahi; user email/auth ID nahi.
4. **Constraint gap:** blank name/item allow; zero budget allow; singleton profile unique nahi; date/period checks nahi; RLS/auth policies nahi.
5. **Application gap:** App-level validation aur JSON error handling nahi; `monthly_summary` unused; all-time aggregation monthly UI ke neeche.
6. **Documentation gap:** Docs mein kuch claims code se match nahi karte (6 vs 7 endpoints, app validation, monthly budget realization).

---

## 8. Database Recommendation: Supabase (PostgreSQL) vs SQLite

### 8.1 Comparison

| Criterion | Supabase (managed PostgreSQL) | SQLite |
|---|---|---|
| Type | Hosted relational DB (PostgreSQL engine) + dashboard, Auth, Row Level Security, APIs | Embedded single-file relational DB; app ke process ke andar chalti hai |
| Current code compatibility | **High:** project already PostgreSQL + psycopg2 use karta hai (`app.py:4-5`, `14-27`); wahi SQL mostly chalta hai; connection string/env change karna hota hai | **Low:** `database.sql` PostgreSQL-specific hai (`SERIAL`, `TO_CHAR`, `EXTRACT`, `TIMESTAMPTZ`, PL/pgSQL trigger, `ON CONFLICT`, view); driver/connection/queries rewrite karni padengi |
| Render persistence | Managed DB web service se bahar rehti hai; restart/redeploy par data safe (provider/plan terms ke mutabiq) | File Render ke ephemeral disk par hogi; restart/redeploy/instance replace par data **delete** ho sakta hai. Persistent disk Render par alag configuration/cost hai; multi-instance share nahi hota |
| Multi-user/concurrency | Multi-user, concurrent connections, roles, transactions, RLS; production ke liye suitable | Single-writer locking; concurrent writes serialize hoti hain; multi-user web app ke liye weak; no built-in network/auth/RLS |
| Auth | Supabase Auth built-in (email/password, OAuth, JWT); Flask backend JWT verify kar sakta hai ya Supabase client use kar sakta hai | Koi built-in auth nahi; password hashing, sessions, tokens sab khud banana padega |
| Security / isolation | RLS policies + Auth se per-user rows isolate ho sakte hain; server secret ko Flask env mein rakhna hoga (service_role key frontend mein kabhi nahi) | File permissions par depend; app-level auth khud implement karna hoga; client-side app mein DB file expose karna khatarnak |
| Ops/backups | Managed service; backups, monitoring, scaling provider plan par depend karte hain | Khud backup/copy handle karni hogi; corruption/locking issues khud debug karne honge |
| Offline/local demo | Internet chahiye (local PostgreSQL alag option hai; project already local PG support karta hai) | Offline, zero-config, single-user local demo ke liye simple/lightweight |
| Cost | Free tier/paid plans provider pricing par depend; limits check karein | Software free; Render persistent disk/ops cost alag |
| Fit for this project | **Best fit** for web + Render + multi-user + DBMS course demo | Achha hai sirf offline single-user desktop/demo ke liye; is project ko downgrade karna nuqsan deh hoga |

### 8.2 Recommendation

**Recommendation: PostgreSQL par hi rahein; online deployment ke liye Supabase (PostgreSQL) use karein, SQLite par migrate na karein.**

Wajah:

1. **Project pehle se PostgreSQL use kar raha hai** (`app.py:4-5`, `database.sql`). Teacher ka "real database" requirement already code mein PostgreSQL se satisfy hai; SQLite migrate karne se kaam dobara karna padega.
2. **Render restart/redeploy persistence:** SQLite file Render ke ephemeral filesystem par save hogi to restart/redeploy par data ja sakta hai; Supabase/managed Postgres web service se independent rehti hai.
3. **Multi-user aur security:** Current biggest security gaps no-auth, first-user sharing aur open CORS hain. Supabase Auth + RLS inko properly solve karta hai; SQLite in cheezon ko khud implement karne par majboor karta hai.
4. **Local se cloud same engine:** Local PostgreSQL par test kiya hua SQL Supabase PostgreSQL par bhi chalta hai (minor connection/SSL differences ke saath), is liye code base consistent rehta hai.
5. **SQLite kab acceptable hai?** Agar requirement sirf "offline single-user demo, data loss acceptable" ho to SQLite simple hai; lekin Render persistence aur real multi-user budget app ke liye recommended nahi.

**Supabase use karte waqt dhyan:**

- Supabase connection string / pooler details aur password sirf server-side env vars mein rakhein; repo/JS mein kabhi na rakhein. Report mein koi actual key/password nahi likhi gayi.
- Agar Flask server direct DB connect karta hai to wo privileged role ho sakta hai jo RLS bypass karta hai; is liye **backend khud har query mein authenticated `user_id` scope kare**. RLS tab extra safety deta hai jab client directly Supabase API use kare (anon key + user JWT). `service_role` key frontend mein bilkul use na karein.
- Remote Postgres ke liye SSL/TLS (`sslmode=require`) aur connection limits/pooler plan karein; current `DB_CONFIG` mein `sslmode` aur `DATABASE_URL` support nahi hai (`app.py:14-20`).
- Free plan limits, project pause/inactivity, backups aur pricing Supabase dashboard par current terms se confirm karein (yeh report code analysis hai, provider plan verification nahi).

### 8.3 Proposed SQL schema (PostgreSQL / Supabase target)

Yeh **proposed** schema hai; current `database.sql` ko is report mein change nahi kiya gaya. Design goals: per-user isolation, per-month budget, monthly summary, stronger constraints, auth-friendly UUID `user_id`.

```sql
-- PostgreSQL 13+ / Supabase SQL Editor
-- user_id = Supabase Auth user ka UUID. Local-only test ke liye default UUID use hota hai.
CREATE TABLE IF NOT EXISTS users (
    user_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL
                CHECK (char_length(btrim(name)) BETWEEN 1 AND 100),
    age         SMALLINT NOT NULL CHECK (age BETWEEN 1 AND 120),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Supabase-only (optional, recommended): auth.users se link
-- ALTER TABLE users
--   ADD CONSTRAINT users_auth_fk
--   FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

CREATE TABLE IF NOT EXISTS categories (
    category_id   SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE
                  CHECK (char_length(btrim(category_name)) BETWEEN 1 AND 50)
);

CREATE TABLE IF NOT EXISTS budgets (
    budget_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    budget_year   SMALLINT NOT NULL CHECK (budget_year BETWEEN 2000 AND 2100),
    budget_month  SMALLINT NOT NULL CHECK (budget_month BETWEEN 1 AND 12),
    limit_amount  NUMERIC(12,2) NOT NULL CHECK (limit_amount > 0),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_budgets_user_period
        UNIQUE (user_id, budget_year, budget_month)
);

CREATE TABLE IF NOT EXISTS expenses (
    expense_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    category_id   SMALLINT NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
    item          VARCHAR(150) NOT NULL
                  CHECK (char_length(btrim(item)) BETWEEN 1 AND 150),
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    expense_date  DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_date
    ON expenses(user_id, expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_category
    ON expenses(category_id);

-- updated_at trigger (users + budgets)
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

-- Fixed categories
INSERT INTO categories (category_name) VALUES
    ('Food'), ('Transport'), ('Shopping'),
    ('Bills'), ('Entertainment'), ('Other')
ON CONFLICT (category_name) DO NOTHING;

-- Correct per-month summary: har budget row ke apne month ke expenses
CREATE OR REPLACE VIEW monthly_summary AS
SELECT
    b.user_id,
    u.name,
    b.budget_year,
    b.budget_month,
    b.limit_amount,
    COUNT(e.expense_id) AS expense_count,
    COALESCE(SUM(e.amount), 0)::NUMERIC(12,2) AS total_spent,
    (b.limit_amount - COALESCE(SUM(e.amount), 0))::NUMERIC(12,2) AS remaining
FROM budgets b
JOIN users u ON u.user_id = b.user_id
LEFT JOIN expenses e
    ON e.user_id = b.user_id
   AND e.expense_date >= make_date(b.budget_year, b.budget_month, 1)
   AND e.expense_date <  (make_date(b.budget_year, b.budget_month, 1) + INTERVAL '1 month')::DATE
GROUP BY b.budget_id, b.user_id, u.name, b.budget_year, b.budget_month, b.limit_amount;
```

**Supabase RLS optional hardening:**

```sql
-- Client seedha Supabase API use kare to RLS zaroori hai.
ALTER TABLE users      ENABLE ROW LEVEL SECURITY;
ALTER TABLE budgets    ENABLE ROW LEVEL SECURITY;
ALTER TABLE expenses   ENABLE ROW LEVEL SECURITY;
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;

CREATE POLICY users_own_row ON users
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE POLICY budgets_own_rows ON budgets
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE POLICY expenses_own_rows ON expenses
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE POLICY categories_read ON categories
    FOR SELECT USING (true);
```

> Note: Flask agar DB owner/privileged role se connect karta hai to RLS automatically bypass ho sakti hai. Is liye backend mein bhi har query `WHERE user_id = %s` (verified token se) zaroori hai; RLS ko sirf defense-in-depth samjhein, akela solution nahi.

### 8.4 Example queries (CRUD, JOIN, GROUP BY, aggregates)

Yeh queries proposed schema ke liye hain. `%s` placeholders **psycopg2** ke liye hain; values hamesha bind karein, SQL string mein f-string se na lagayein. `user_id` hamesha verified auth token se aana chahiye, request body se nahi.

```sql
-- ============================================================
-- CRUD
-- ============================================================

-- 1) Profile create/update (upsert) — current authenticated user
INSERT INTO users (user_id, name, age)
VALUES (%s, %s, %s)
ON CONFLICT (user_id) DO UPDATE
SET name = EXCLUDED.name,
    age  = EXCLUDED.age
RETURNING user_id, name, age, created_at, updated_at;

-- 2) Monthly budget create/update
INSERT INTO budgets (user_id, budget_year, budget_month, limit_amount)
VALUES (%s, %s, %s, %s)
ON CONFLICT (user_id, budget_year, budget_month)
DO UPDATE SET limit_amount = EXCLUDED.limit_amount
RETURNING budget_id, budget_year, budget_month, limit_amount;

-- 3) Expense insert (category name ko category_id mein resolve karta hai)
INSERT INTO expenses (user_id, category_id, item, amount, expense_date)
SELECT %s, c.category_id, %s, %s, %s
FROM categories c
WHERE c.category_name = %s
RETURNING expense_id, user_id, category_id, item, amount, expense_date;

-- 4) Expense update — sirf apna expense
UPDATE expenses
SET category_id  = (SELECT category_id FROM categories WHERE category_name = %s),
    item         = %s,
    amount       = %s,
    expense_date = %s
WHERE expense_id = %s
  AND user_id = %s
RETURNING expense_id, category_id, item, amount, expense_date;

-- 5) Expense delete by ID (NOT by list index)
DELETE FROM expenses
WHERE expense_id = %s
  AND user_id = %s
RETURNING expense_id;

-- 6) Clear all expenses of current user
DELETE FROM expenses
WHERE user_id = %s;

-- 7) List current user's expenses for a date range
SELECT e.expense_id, c.category_name, e.item, e.amount, e.expense_date
FROM expenses e
JOIN categories c ON c.category_id = e.category_id
WHERE e.user_id = %s
  AND e.expense_date >= %s   -- period_start (e.g. 2026-12-01)
  AND e.expense_date <  %s   -- period_end   (e.g. 2027-01-01)
ORDER BY e.expense_date DESC, e.expense_id DESC;

-- ============================================================
-- JOIN + GROUP BY + aggregates: monthly budget vs spending
-- ============================================================
SELECT
    b.budget_year,
    b.budget_month,
    b.limit_amount,
    COUNT(e.expense_id) AS expense_count,
    COALESCE(SUM(e.amount), 0) AS total_spent,
    b.limit_amount - COALESCE(SUM(e.amount), 0) AS remaining,
    ROUND(
        COALESCE(SUM(e.amount), 0) / b.limit_amount * 100,
        2
    ) AS used_percent
FROM budgets b
LEFT JOIN expenses e
    ON e.user_id = b.user_id
   AND e.expense_date >= make_date(b.budget_year, b.budget_month, 1)
   AND e.expense_date <  (make_date(b.budget_year, b.budget_month, 1) + INTERVAL '1 month')::DATE
WHERE b.user_id = %s
GROUP BY b.budget_year, b.budget_month, b.limit_amount
ORDER BY b.budget_year DESC, b.budget_month DESC;

-- ============================================================
-- GROUP BY: top categories in a period
-- ============================================================
SELECT
    c.category_name,
    COUNT(*) AS expense_count,
    SUM(e.amount) AS total_spent,
    ROUND(AVG(e.amount), 2) AS avg_expense
FROM expenses e
JOIN categories c ON c.category_id = e.category_id
WHERE e.user_id = %s
  AND e.expense_date >= %s
  AND e.expense_date <  %s
GROUP BY c.category_id, c.category_name
ORDER BY total_spent DESC;

-- ============================================================
-- Aggregates: overall stats for one month
-- ============================================================
SELECT
    COUNT(*) AS expense_count,
    COALESCE(SUM(amount), 0) AS total_spent,
    COALESCE(AVG(amount), 0) AS avg_expense,
    COALESCE(MAX(amount), 0) AS largest_expense,
    COALESCE(MIN(amount), 0) AS smallest_expense
FROM expenses
WHERE user_id = %s
  AND expense_date >= %s
  AND expense_date <  %s;
```

**Budget status query (optional, DB se directly):**

```sql
SELECT
    b.limit_amount,
    COALESCE(SUM(e.amount), 0) AS total_spent,
    CASE
        WHEN COALESCE(SUM(e.amount), 0) > b.limit_amount THEN 'danger'
        WHEN COALESCE(SUM(e.amount), 0) >= b.limit_amount * 0.80 THEN 'warning'
        ELSE 'ok'
    END AS budget_status
FROM budgets b
LEFT JOIN expenses e
    ON e.user_id = b.user_id
   AND e.expense_date >= make_date(b.budget_year, b.budget_month, 1)
   AND e.expense_date <  (make_date(b.budget_year, b.budget_month, 1) + INTERVAL '1 month')::DATE
WHERE b.user_id = %s
  AND b.budget_year = %s
  AND b.budget_month = %s
GROUP BY b.budget_id, b.limit_amount;
```

---

## 9. Migration Plan (Files aur Functions)

> **Context:** Project pehle se PostgreSQL par hai, is liye "migration" ka matlab SQLite se PostgreSQL nahi hai. Target migration hai: **current single-user local PostgreSQL → secure multi-user Supabase PostgreSQL + per-month budgets + Render-ready deployment**. Agar sirf minimum cloud demo chahiye to Phase 1 (DB), Phase 2 ke config/security items, Phase 4 aur Phase 5 zaroori hain; auth/monthly budget wale changes Phase 2–3 mein hain.

### Phase 0 — Backup aur scope lock

| Step | File / area | Kaam |
|---|---|---|
| 0.1 | Existing PostgreSQL `budget_db` | `pg_dump` se backup lein; existing `users`/`expenses` rows export/inspect karein. Kisi bhi row ko delete/update na karein jab tak migration test na ho jaye. |
| 0.2 | Product decision | Confirm karein: budget monthly hoga ya lifetime? Multi-user login chahiye ya single-user demo? Existing data kis user/month mein map hoga? (Questions section dekhein.) |

### Phase 1 — Target database (Supabase PostgreSQL)

| Step | File / area | Kaam |
|---|---|---|
| 1.1 | Supabase project / DB | Naya Supabase project banayein; connection details (host/port/db/user/password ya connection URL) aur pooler/SSL requirements note karein. Keys/passwords kabhi code ya frontend mein na rakhein. |
| 1.2 | `database.sql` (ya naya `migrations/001_schema.sql`) | Proposed schema apply karein: `users` (UUID), `categories`, `budgets`, `expenses`, constraints, composite index, `updated_at` trigger, seed categories, corrected `monthly_summary` view, optional RLS policies. Purana `database.sql` backup ke baad hi replace/update karein. |
| 1.3 | One-off migration script (e.g. `migrate_data.py` — future file) | Purane `users`/`expenses` ko naye schema mein map karein: pehle Supabase Auth user banayein, uska UUID `users.user_id` rakhein; purana `total_budget` kis month ka budget tha woh decide kar ke `budgets` row banayein; expenses ki `category_id` name se resolve karein aur dates preserve karein. Mapping report print karein. |
| 1.4 | View/trigger verify | Supabase SQL Editor mein `SELECT * FROM monthly_summary;` aur constraints test karein. |

### Phase 2 — Backend (`app.py` + config)

| Step | File / Function | Kya change chahiye |
|---|---|---|
| 2.1 | `app.py` → `DB_CONFIG`, `get_db()` (`14-27`) | Hardcoded password fallback **remove** karein. `DATABASE_URL` ya `PG_*` env vars read karein; missing vars par clear startup error dein. Remote DB ke liye SSL (`sslmode=require`) support karein. Connection pool/timeouts add karein. |
| 2.2 | `requirements.txt` (`1-3`) | `gunicorn` add karein (Render Linux); optional: `python-dotenv`, JWT verify ke liye `PyJWT[crypto]` ya Supabase SDK. Versions pin karein. |
| 2.3 | `.gitignore`, `.env.example` (naye) | `.env`, secrets, `__pycache__`, virtual env ignore karein; `.env.example` mein sirf variable names rakhein, values nahi. |
| 2.4 | `app.py` → naya auth helper/decorator | Har `/api/*` route se pehle Supabase JWT verify karein (`Authorization: Bearer ...`), `auth_user_id` nikalein; invalid/missing token par `401 {"success": false, "message": "Unauthorized"}`. Auth ke bina koi data route na chale. |
| 2.5 | `app.py` → `get_current_user(cur)` (`30-35`) | Signature badlein: `get_current_user(cur, auth_user_id)`, query `WHERE user_id = %s` (first row wala `ORDER BY ... LIMIT 1` hata dein). Agar profile row nahi hai to clear "profile not created" response/auto-upsert policy define karein. |
| 2.6 | `app.py` → `save_profile()` (`121-156`) | Input validate karein (`name` nonblank ≤100, `age` int 1–120; budget alag endpoint/table mein). `INSERT ... ON CONFLICT (user_id) DO UPDATE` use karein. `total_budget` ko users se hata kar `budgets` upsert karein (current month ya request ka month). Errors ko 400 JSON banayein. |
| 2.7 | `app.py` → `get_expenses(cur, user_id)` (`38-66`) | Auth user_id ke saath scope; optional date range/month filter add karein; `expense_date` bhi response mein bhejein (UI date dikhane ke liye). |
| 2.8 | `app.py` → `add_expense()` (`172-239`) | `expense_date` input accept/validate karein (default aaj); category lookup; `INSERT`; us expense ke month ka `budgets` row dhoond kar `budget_status` calculate karein (all-time sum nahi). DB errors ko 400/422 JSON mein map karein. |
| 2.9 | `app.py` → `delete_expense()` (`242-277`) | Route `/api/expenses/<int:index>` ko `/api/expenses/<int:expense_id>` (ya UUID) banayein; `OFFSET` hata kar `DELETE ... WHERE expense_id = %s AND user_id = %s`. Frontend ko `exp.Id` bhejna hoga. |
| 2.10 | `app.py` → `clear_expenses()` (`280-294`) | Auth user_id se scope (already `user_id` use hota hai, bas source auth se aaye); errors JSON mein. |
| 2.11 | `app.py` → `init()`, `get_profile()`, `get_expenses_route()` (`95-118`, `159-169`) | Auth apply karein; duplicate `/api/init` ko remove karein ya documented rakhein; no-profile par proper status/empty shape; JSON error handlers add karein. |
| 2.12 | `app.py` → budgets endpoints (naye) | `GET /api/budgets?year=&month=` aur `PUT /api/budgets` (ya `/api/profile` ke saath nested) add karein; `GET /api/summary?year=&month=` se dashboard ka monthly summary laayein. |
| 2.13 | `app.py` → `budget_status()` (`78-86`) | Monthly budget aur monthly spend use karein; zero/negative budget case UI ke saath align karein; better: status SQL/one query se aaye. |
| 2.14 | `app.py` → `home()` (`90-92`) | `send_from_directory(".", ...)` ko `send_from_directory(os.path.dirname(os.path.abspath(__file__)), FRONTEND_FILE)` banayein, taake gunicorn kisi bhi cwd se chale. |
| 2.15 | `app.py` → error handlers / `main` (`297-315`) | `@app.errorhandler(psycopg2.Error)`, `BadRequest`, `Exception` add karein: rollback + JSON 500 (stack trace client ko nahi). `main` block sirf local dev ke liye rakhein; startup DB check optional `/healthz` endpoint. |

### Phase 3 — Frontend (`index (1).html`)

| Step | Function / area | Kya change chahiye |
|---|---|---|
| 3.1 | `API_BASE_URL` (`660-662`) | Hardcoded localhost hata kar same-origin `${window.location.origin}/api` (ya runtime config) use karein. Render comment wala manual swap khatam karein. |
| 3.2 | Auth UI + `fetch` wrapper (naya) | Supabase Auth se login/signup/logout add karein (ya backend session). Har request mein `Authorization: Bearer <access_token>` bhejein. `apiFetch()` banayein jo `response.ok` check kare, 401 par login dikhaye, safe JSON parse kare, server `message` dikhaye. Service-role key kabhi frontend mein na rakhein. |
| 3.3 | `loadProfile()` (`829-849`), `setInterval` (`1020`) | Auto-refresh hata dein ya sirf dashboard/list refresh karein; form inputs ko poll par overwrite na karein (focus/dirty check). `isProcessing` ke waqt poll skip karein; AbortController/request version se stale response ignore karein. Load error par toast dikhayein. |
| 3.4 | `saveProfile()` (`852-891`) | `Authorization` header + `apiFetch`; profile fields (name, age) aur budget fields alag karein; budget month/year bhejein; `data.message` dikhayein; `response.ok` check karein. |
| 3.5 | Profile/budget form UI (`499-528`) | "Total Monthly Budget" ke saath month/year selector ya current month ka budget dikhayein; saved budget month ke hisaab se load karein. Currency label configurable karein (`formatMoney`, `705-712`). |
| 3.6 | `addExpense()` (`894-946`), expense form (`542-564`) | Expense date input add karein aur `expense_date` bhejein; headers update karein; response ke `budget_status` ko us month ke hisaab se dikhayein; error message server se lein. |
| 3.7 | `calculateStats()` (`719-741`), `updateDashboard()` (`744-776`) | All-time `expenses.reduce` ki jagah selected/current month ka data use karein (server summary ya client filter by `Year`/`Month`/`expense_date`). Month card selected month dikhaye, current month sirf fallback ho. Budget zero edge handle karein. Remaining/percent monthly budget par base karein. |
| 3.8 | `renderExpensesList()` (`779-816`), `deleteExpenseByIndex()` (`949-973`) | Delete button `onclick` mein index ki jagah `exp.Id` bhejein; function ka naam/route `/api/expenses/${id}` karein; successful delete ke baad list/summary refresh karein. Expense date bhi row mein dikhayein (optional). `escapeHtml` (`818-826`) ko quotes ke saath complete karein ya DOM `textContent` use karein. |
| 3.9 | `clearAllExpenses()` (`976-1006`) | Auth header + `apiFetch`; existing confirm flow theek hai; errors server message se dikhayein. |
| 3.10 | State (`663-666`) | Auth user/session state add karein; `currentUser["Total Budget"]` ki jagah selected month ka `budget` object use karein. |

### Phase 4 — Deployment (Render)

| Step | File / area | Kaam |
|---|---|---|
| 4.1 | `Procfile` ya Render Start Command | `web: gunicorn app:app --bind 0.0.0.0:$PORT` (ya platform ke start command field mein yeh). Gunicorn `requirements.txt` mein ho. |
| 4.2 | Render env vars | `DATABASE_URL` ya `PG_HOST/PG_PORT/PG_DB/PG_USER/PG_PASSWORD`, SSL mode, Supabase URL/keys (server-side), `CORS_ORIGINS` set karein. Localhost defaults production par use na hon. |
| 4.3 | CORS config (`app.py:8`) | `CORS(app, resources={r"/api/*": {"origins": allowed_origins}})` env-based allowlist; same-origin Render deployment par CORS ki zaroorat na ho to off. `CORS_ORIGINS` default safe rakhein. |
| 4.4 | `README.md` | Setup steps update karein: Supabase project, schema run, env vars, local vs Render, gunicorn command, auth setup, no source-file password editing (`57-65` remove/update). Manual URL swap instruction (`105`) remove karein. |
| 4.5 | Schema deployment | Cloud DB par schema/migration run karein; Render start par auto-seed par bharosa na karein. Migration script ka record rakhein. |

### Phase 5 — Testing aur acceptance

| Step | Test | Expected |
|---|---|---|
| 5.1 | Unauthenticated `GET /api/profile` | `401` JSON, data nahi |
| 5.2 | Do alag Supabase users login | Har user sirf apna profile/budget/expenses dekhe; doosre ka data nahi |
| 5.3 | Invalid inputs (blank name/item, age 0/121, negative amount, invalid category, malformed JSON) | `400/422` JSON, clear message, DB unchanged |
| 5.4 | Expense date pichli month | Us month ke budget/summary mein count ho, current month mein nahi |
| 5.5 | Delete by ID | Sirf selected expense delete ho; doosre tab ke add/delete se wrong row na hate |
| 5.6 | Render restart/redeploy | Data Supabase DB se wapas load ho; gunicorn logs clean; login token flow theek |
| 5.7 | Form edit + 5s wait | User ka typed input overwrite na ho |
| 5.8 | RLS/security check | Anon key se direct unauthorized row access na ho; service key frontend/network response mein leak na ho |

---

## 10. Short Summary

Smart Budget Manager pehle se hi ek **real PostgreSQL database** use karta hai: `app.py` psycopg2 se `users`, `categories`, `expenses` tables par kaam karta hai, `database.sql` constraints/trigger/view deta hai, aur `index (1).html` Flask API se baat karta hai. Is liye "real database" wala course requirement code ke hisaab se already poora hai; SQLite par migrate karna zaroori nahi, balke current PostgreSQL setup ko hi aage barhana chahiye.

Lekin project abhi **single-user local demo** hai, production-ready nahi. Sab se bari problems:

1. **Security:** source mein hardcoded default DB password, zero authentication, first-user data sharing, open CORS.
2. **Correctness:** "Monthly Overview" aur "Total Monthly Budget" ke bawajood budget ek hi lifetime value hai aur totals all-time calculate hote hain; `monthly_summary` view unused hai; expense date change nahi ho sakti.
3. **Reliability/deployment:** server-side validation aur JSON error handling nahi; 5-second polling form inputs overwrite karta hai; delete index-based hai; gunicorn/Procfile/cloud DB config missing aur frontend API URL localhost par hardcoded hai.
4. **DBMS design:** current 3 tables 3NF satisfy karte hain, lekin per-month `budgets` entity, auth identity aur kuch constraints missing hain.

**Recommendation:** PostgreSQL par rahein aur cloud ke liye **Supabase (PostgreSQL + Auth + RLS)** use karein; Flask backend ko gunicorn + env-based DB config ke saath Render par deploy karein. Pehle security + deployment fix karein, phir monthly budget/date feature aur server-side validation add karein.

---

## 11. Questions for You

1. **Budget ka matlab monthly hai ya lifetime?** UI "Total Monthly Budget" kehti hai (`index (1).html:523`) lekin DB mein ek hi `total_budget` hai (`database.sql:19`). Kya har month ka alag budget chahiye, ya sirf ek overall budget chalega?
2. **Multi-user login chahiye ya single-user demo?** Teacher sirf real database dekhna chahte hain ya alag-alag users ka login aur data isolation bhi expect karte hain? Is par decide hoga ke Supabase Auth + RLS zaroori hai ya nahi.
3. **Deployment target kya hai?** App sirf aap ke PC par chalega, ya Render par public URL chahiye? Kya aap ke paas Supabase/Render account hai, aur kya main aage implementation mein `gunicorn`, `Procfile` aur naya schema add kar sakta hoon?
4. **Existing data preserve karna hai?** Aap ke local PostgreSQL `budget_db` mein abhi kitne users/expenses hain, aur unhe naye per-month budget schema mein migrate karna hai ya fresh start theek hai?
5. **Expense date aur monthly report chahiye?** Kya user ko purani date ka expense add/edit karna hoga aur selected month ka dashboard/summary chahiye? Abhi date hamesha aaj ki set hoti hai (`database.sql:49`).
6. **Currency kya hogi?** Abhi `$` / USD hardcoded hai (`index (1).html:705-712`). Kya PKR ya koi aur currency chahiye?

---

*Report only analysis ke liye hai; koi bhi existing project file modify, delete ya refactor nahi ki gayi. Sirf yeh `PROJECT_REPORT.md` create ki gayi hai.*









