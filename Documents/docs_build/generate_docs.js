/* Smart Budget Manager — assignment document generator (SRS, SDS, DFD, ERD, EER, Semantic Net) */
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  ImageRun, PageBreak, Header, Footer, PageNumber, NumberFormat,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType,
  TableOfContents, SectionType, TableLayoutType,
} = require("docx");
const fs = require("fs");
const path = require("path");
let sizeOfMod = require("image-size");
const sizeOf = sizeOfMod.imageSize || sizeOfMod.default || sizeOfMod;

const DIAG = path.join(__dirname, "diagrams");
const OUTDIR = path.dirname(__dirname); // Documents folder

const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

const EN = { ascii: "Times New Roman", eastAsia: "SimSun" };
const ENH = { ascii: "Times New Roman", eastAsia: "SimHei" };

/* ---------------- helpers ---------------- */
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    children: [new TextRun({ text, bold: true, size: 32, color: "000000", font: ENH })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    children: [new TextRun({ text, bold: true, size: 28, color: "000000", font: ENH })],
  });
}
function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    children: [new TextRun({ text, bold: true, size: 26, color: "000000", font: ENH })],
  });
}
function body(text, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 360, after: opts.after !== undefined ? opts.after : 120 },
    children: [new TextRun({ text, size: 24, color: "000000", font: EN, ...opts.run })],
  });
}
function bodyRuns(runs, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 360, after: opts.after !== undefined ? opts.after : 120 },
    children: runs.map(r => new TextRun({ size: 24, color: "000000", font: EN, ...r })),
  });
}
function bullet(text, bold0) {
  const parts = bold0 ? [new TextRun({ text: bold0, bold: true, size: 24, color: "000000", font: EN }),
                       new TextRun({ text, size: 24, color: "000000", font: EN })]
                      : [new TextRun({ text, size: 24, color: "000000", font: EN })];
  return new Paragraph({ bullet: { level: 0 }, spacing: { line: 360, after: 60 }, children: parts });
}
function caption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240, line: 300 },
    children: [new TextRun({ text, size: 21, color: "000000", font: EN })],
  });
}
function figure(file, displayWidth, capText) {
  const buf = fs.readFileSync(path.join(DIAG, file));
  const dims = sizeOf(buf);
  const w = displayWidth, h = Math.round(w * dims.height / dims.width);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 120 },
      children: [new ImageRun({ data: buf, transformation: { width: w, height: h }, type: "png" })],
    }),
    capText ? caption(capText) : null,
  ].filter(Boolean);
}
/* three-line table */
function tlt(headers, rows, widths) {
  const mk = (text, isHead, i) => new TableCell({
    width: widths ? { size: widths[i], type: WidthType.PERCENTAGE } : undefined,
    borders: isHead
      ? { bottom: { style: BorderStyle.SINGLE, size: 2, color: "000000" }, top: NB, left: NB, right: NB }
      : noBorders,
    margins: { top: 50, bottom: 50, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: AlignmentType.LEFT, spacing: { line: 300 },
      children: [new TextRun({ text, bold: !!isHead, size: 21, color: "000000", font: EN })],
    })],
  });
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "000000" },
      left: NB, right: NB, insideHorizontal: NB, insideVertical: NB,
    },
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: headers.map((t, i) => mk(t, true, i)) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((t, i) => mk(t, false, i)) })),
    ],
  });
}
function tableTitle(text) {
  return new Paragraph({
    keepNext: true, alignment: AlignmentType.CENTER, spacing: { before: 160, after: 80, line: 300 },
    children: [new TextRun({ text, size: 21, bold: true, color: "000000", font: EN })],
  });
}
function spacer(after) { return new Paragraph({ spacing: { after: after || 120 }, children: [] }); }

function pageFooter() {
  return new Footer({
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [
        new TextRun({ text: "- ", size: 21, font: EN }),
        new TextRun({ children: [PageNumber.CURRENT], size: 21, font: EN }),
        new TextRun({ text: " -", size: 21, font: EN }),
      ],
    })],
  });
}
function pageHeader(title) {
  return new Header({
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      border: { bottom: { style: BorderStyle.SINGLE, size: 1, color: "000000" } },
      children: [new TextRun({ text: title, size: 18, color: "333333", font: EN })],
    })],
  });
}

/* academic cover (R5-based, single 16838 wrapper) */
function buildCover(cfg) {
  const simMarginLR = 1701;
  const children = [];
  children.push(new Paragraph({ spacing: { before: 2600 } }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 300, line: Math.ceil(22 * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: cfg.school, size: 44, bold: true, font: ENH })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 900, line: Math.ceil(14 * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: cfg.docType, size: 28, font: EN, color: "404040" })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 240, line: Math.ceil(18 * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: cfg.title, size: 36, bold: true, font: ENH })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 1400, line: Math.ceil(12 * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: cfg.subtitle, size: 26, font: EN, color: "404040" })],
  }));

  const rows = cfg.meta.map(([label, value]) => new TableRow({
    cantSplit: true,
    children: [
      new TableCell({
        width: { size: 35, type: WidthType.PERCENTAGE }, borders: noBorders,
        margins: { top: 60, bottom: 60, left: 120, right: 120 },
        children: [new Paragraph({
          alignment: AlignmentType.LEFT, spacing: { line: 400 },
          children: [new TextRun({ text: label + ":", size: 26, bold: true, font: ENH })],
        })],
      }),
      new TableCell({
        width: { size: 65, type: WidthType.PERCENTAGE },
        borders: { bottom: { style: BorderStyle.SINGLE, size: 2, color: "000000" }, top: NB, left: NB, right: NB },
        margins: { top: 60, bottom: 60, left: 120, right: 120 },
        children: [new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { line: 400 },
          children: [new TextRun({ text: value, size: 26, font: EN })],
        })],
      }),
    ],
  }));
  children.push(new Table({
    width: { size: 62, type: WidthType.PERCENTAGE },
    alignment: AlignmentType.CENTER,
    borders: allNoBorders,
    rows,
  }));
  children.push(new Paragraph({ spacing: { before: 1600 } }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { line: Math.ceil(14 * 23), lineRule: "atLeast" },
    children: [new TextRun({ text: cfg.date, size: 28, font: EN, color: "404040" })],
  }));

  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: "FFFFFF" },
        borders: noBorders, verticalAlign: "top",
        margins: { left: simMarginLR, right: simMarginLR },
        children,
      })],
    })],
  })];
}

function tocBlock() {
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 480, after: 360 },
      children: [new TextRun({ text: "Table of Contents", bold: true, size: 32, font: ENH })],
    }),
    new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-3" }),
    new Paragraph({
      spacing: { before: 200 },
      children: [new TextRun({
        text: "Note: This Table of Contents is generated via field codes. To ensure page number accuracy after editing, please right-click the TOC and select \"Update Field.\"",
        italics: true, size: 18, color: "888888", font: EN,
      })],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

const baseStyles = {
  default: {
    document: {
      run: { font: EN, size: 24, color: "000000" },
      paragraph: { spacing: { line: 360 } },
    },
    heading1: {
      run: { font: ENH, size: 32, bold: true, color: "000000" },
      paragraph: { spacing: { before: 480, after: 300, line: 360 } },
    },
    heading2: {
      run: { font: ENH, size: 28, bold: true, color: "000000" },
      paragraph: { spacing: { before: 360, after: 200, line: 360 } },
    },
    heading3: {
      run: { font: ENH, size: 26, bold: true, color: "000000" },
      paragraph: { spacing: { before: 240, after: 120, line: 360 } },
    },
  },
};

function buildDoc({ headerTitle, coverCfg, frontMatter, bodyChildren }) {
  const sections = [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 0, bottom: 0, left: 0, right: 0 } } }, children: buildCover(coverCfg) },
  ];
  if (frontMatter) {
    sections.push({
      properties: {
        type: SectionType.NEXT_PAGE,
        page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1701, right: 1417, header: 850, footer: 992 } },
      },
      children: frontMatter,
    });
  }
  sections.push({
    properties: {
      type: SectionType.NEXT_PAGE,
      page: {
        size: { width: 11906, height: 16838 },
        margin: { top: 1440, bottom: 1440, left: 1701, right: 1417, header: 850, footer: 992 },
        pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
      },
    },
    headers: { default: pageHeader(headerTitle) },
    footers: { default: pageFooter() },
    children: bodyChildren,
  });
  return new Document({ styles: baseStyles, sections });
}

/* ============ shared content ============ */
const coverMeta = [
  ["Student Name", "\u3010Student Name\u3011"],
  ["Roll Number", "\u3010Roll Number\u3011"],
  ["Course", "Database Systems"],
  ["Instructor", "\u3010Instructor Name\u3011"],
  ["Submission Date", "December 2026"],
];

/* ============ SRS ============ */
const srsBody = [
  h1("1. Introduction"),
  h2("1.1 Purpose"),
  body("This Software Requirements Specification (SRS) documents the complete functional and non-functional requirements of the Smart Budget Manager, a web-based personal finance application with a PostgreSQL database backend. The document is intended for the course instructor, the developer, and any maintainer who later extends the system. It defines what the system must do, the constraints under which it operates, and the interface it exposes, so that design, implementation, and testing can be verified against an agreed baseline."),
  h2("1.2 Scope"),
  body("Smart Budget Manager is a single-user monthly expense tracking system. The user creates a profile (name and age), sets a monthly budget for the selected month, records expenses under six fixed categories (Food, Transport, Shopping, Bills, Entertainment, Other) with a user-entered expense date, and monitors spending for the selected month through a dashboard. The application is organised as a three-tier system: a browser-based presentation tier, a Python Flask application tier exposing a JSON REST API, and a PostgreSQL 18 data tier named budget_db. All records are stored persistently in relational tables."),
  body("The product covers the following capabilities: profile management, per-month budget management, expense recording with an entered date, expense deletion by expense ID, clearing one month or all expenses, monthly budget-status evaluation (none / ok / warning / danger), and dashboard reporting including a monthly summary view provided by the database."),
  h2("1.3 Definitions, Acronyms and Abbreviations"),
  tableTitle("Table 1-1  Definitions and abbreviations"),
  tlt(["Term", "Meaning"], [
    ["SRS", "Software Requirements Specification"],
    ["SDS", "Software Design Specification"],
    ["DFD", "Data Flow Diagram"],
    ["ERD / EER", "(Enhanced) Entity Relationship Diagram"],
    ["REST API", "HTTP interface using JSON requests and responses"],
    ["Flask", "Lightweight Python web application framework"],
    ["psycopg2", "PostgreSQL database adapter for Python"],
    ["Budget month", "The calendar month (year, month) selected on the dashboard; budgets and deductions are tracked per month"],
    ["Budget status", "Evaluation of monthly spending against that month\u2019s budget (none / ok / warning / danger)"],
    ["Monthly spending", "SUM of expense amounts recorded in the selected month"],
  ], [22, 78]),
  spacer(),
  h2("1.4 References"),
  bullet("IEEE Std 830-1998, Recommended Practice for Software Requirements Specifications."),
  bullet("PostgreSQL 18 Documentation, PostgreSQL Global Development Group."),
  bullet("Flask Documentation, Pallets Projects (flask.palletsprojects.com)."),
  bullet("Project source code: app.py, index (1).html, database.sql, migrations/001_monthly_budgets.sql (Smart Budget Manager repository)."),
  h2("1.5 Overview"),
  body("Section 2 gives the overall description of the product: its perspective within the three-tier architecture, its main functions, the intended users, and the constraints and assumptions. Section 3 specifies the detailed functional and non-functional requirements, the external interface requirements, and the database requirements. Section 4 lists the validation rules applied to every input, and Section 5 summarises the REST interface as an appendix."),

  h1("2. Overall Description"),
  h2("2.1 Product Perspective"),
  body("Smart Budget Manager is a self-contained, newly developed web application. It supersedes a console prototype (BudgetManager(2).py, kept as an archived reference) and a file-based JSON prototype developed earlier for the same course. The system follows a classical three-tier architecture, shown in Figure 2-1: the presentation tier (HTML5, Tailwind CSS and JavaScript running in the browser), the application tier (Flask server exposing REST endpoints), and the data tier (PostgreSQL server holding the budget_db database)."),
  ...figure("architecture.png", 560, "Figure 2-1  Three-tier architecture of Smart Budget Manager"),
  body("The browser loads the page from the Flask server and calls the same-origin API through the relative path /api. The Flask server communicates with PostgreSQL through the psycopg2 driver. Because each tier is independent, the database can be administered (backup, restore, inspection with SQL) without touching the application, and the frontend can be redesigned without changing the API."),
  h2("2.2 Product Functions"),
  bullet("Create and update a budget profile: name and age, together with a monthly budget for the selected month.", "FR-A Profile Management: "),
  bullet("Record expenses with category, item, amount and a user-entered expense date (not in the future).", "FR-B Expense Recording: "),
  bullet("Delete a single expense by its database ID, or clear the expenses of the selected month (or all months) at once.", "FR-C Expense Removal: "),
  bullet("Compute monthly total spending, remaining budget and usage percentage after every change.", "FR-D Budget Evaluation: "),
  bullet("Classify the monthly budget status as \u201cok\u201d (below 80% usage), \u201cwarning\u201d (80\u2013100%) or \u201cdanger\u201d (above 100%), and \u201cnone\u201d when no budget is set for the month.", "FR-E Status Alerts: "),
  bullet("Show budget, spent, remaining, expense count, selected month and top spending category on a dashboard.", "FR-F Dashboard Reporting: "),
  bullet("Provide the monthly_summary view in the database for per-month reporting.", "FR-G Monthly Reporting: "),
  h2("2.3 User Characteristics"),
  body("The system is designed for a single budget owner using one machine. No technical background is required: the only skills needed are operating a web browser and filling simple forms. The administrator role (installing Python packages, creating the database, configuring the .env file, starting the server) is performed by the same user during setup and requires basic command-line familiarity as documented in the project README."),
  h2("2.4 Constraints"),
  bullet("The backend must be implemented in Python using Flask; the database must be PostgreSQL."),
  bullet("The system runs locally on Windows (http://127.0.0.1:5000) without internet access; CDN assets (Tailwind, Lucide icons) are the only external dependencies of the frontend."),
  bullet("The category list is fixed to the six categories seeded in the database; free-text or unknown categories are rejected."),
  bullet("Amounts use two decimal places (NUMERIC(12,2)); negative or zero amounts are rejected."),
  bullet("The application is single-user: the users table enforces one profile row with user_id = 1, and no login or authentication is implemented."),
  h2("2.5 Assumptions and Dependencies"),
  bullet("PostgreSQL 18 is installed, running on port 5432, and the budget_db database exists with the schema from database.sql (or has been upgraded with migrations/001_monthly_budgets.sql)."),
  bullet("Database connection settings are read from the local .env file (PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD); credentials are never stored in source code."),
  bullet("Only one user profile is maintained at a time; concurrent multi-user access is out of scope for this version."),
  bullet("The system clock of the host machine is correct, because \u201ccurrent month\u201d defaults and the \u201cnot in the future\u201d date check depend on it."),

  h1("3. Specific Requirements"),
  h2("3.1 Functional Requirements"),
  tableTitle("Table 3-1  Functional requirements"),
  tlt(["ID", "Requirement", "Priority"], [
    ["FR-01", "The system shall let the user create a profile with name (1\u2013100 chars), age (integer 1\u2013120) and a monthly budget for the selected month (numeric > 0, 2 decimals).", "High"],
    ["FR-02", "The system shall update the existing profile and upsert the budget for the selected month, keeping other months\u2019 budgets and all stored expenses unchanged.", "High"],
    ["FR-03", "The system shall reject expense creation when no profile exists.", "High"],
    ["FR-04", "The system shall record an expense with category (from the six seeded categories), item (1\u2013150 chars) and amount (numeric > 0, 2 decimals).", "High"],
    ["FR-05", "The system shall require an expense date (YYYY-MM-DD, not before 2000-01-01 and not in the future) and derive the month and year from it.", "High"],
    ["FR-06", "The system shall list expenses of the selected month, ordered from oldest to newest, showing category, item, amount and date.", "High"],
    ["FR-07", "The system shall delete a single expense identified by its database expense ID.", "Medium"],
    ["FR-08", "The system shall clear the expenses of the selected month, or all expenses when no month is supplied, after an explicit confirmation.", "Medium"],
    ["FR-09", "The system shall compute monthly total spending, remaining budget and usage percentage for the selected month after every profile or expense change.", "High"],
    ["FR-10", "The system shall show the budget status (none / ok / warning / danger) on the dashboard and as a toast alert.", "High"],
    ["FR-11", "The system shall highlight the top spending category of the selected month by summing amounts per category.", "Medium"],
    ["FR-12", "The database shall provide the monthly_summary view reporting budget amount, expense count, total spent, remaining and used percent per user, year and month.", "Medium"],
  ], [10, 76, 14]),
  spacer(),
  h2("3.2 Non-Functional Requirements"),
  tableTitle("Table 3-2  Non-functional requirements"),
  tlt(["ID", "Category", "Requirement"], [
    ["NFR-01", "Performance", "Every API call shall respond in less than 1 second for the data volumes of a personal budget (hundreds of records)."],
    ["NFR-02", "Usability", "All forms shall give immediate validation feedback; dashboard values shall update after every successful operation without a page reload."],
    ["NFR-03", "Reliability", "All committed data shall survive server restarts (persistent storage in PostgreSQL); failed operations shall leave the database unchanged (transactions with rollback)."],
    ["NFR-04", "Security", "Database credentials shall be stored outside the source code (.env, excluded by .gitignore); all SQL statements shall use parameterised queries to prevent SQL injection."],
    ["NFR-05", "Maintainability", "The three tiers shall be independently modifiable; the schema shall be reproducible from database.sql alone."],
    ["NFR-06", "Portability", "The system shall run on any Windows PC with Python 3.10+ and PostgreSQL 12+; the frontend shall work in current Chrome, Edge and Firefox."],
    ["NFR-07", "Integrity", "Foreign keys and CHECK constraints shall prevent orphan expenses, unknown categories, non-positive amounts, impossible ages and more than one user."],
    ["NFR-08", "Robustness", "Database calls shall use connect and statement timeouts; errors shall be returned as JSON with generic messages, never stack traces."],
  ], [12, 20, 68]),
  spacer(),
  h2("3.3 External Interface Requirements"),
  h3("3.3.1 User Interfaces"),
  body("The single-page UI provides four areas: (1) the Budget Profile form with Name, Age, Monthly Budget and Save Profile button, where the budget belongs to the month selected in the dashboard; (2) the Add Expense form with a category drop-down (six options with icons), Item, Amount and Expense Date fields; (3) the Monthly Overview dashboard with a month picker, Budget, Spent and Remaining cards, a colour-coded progress bar (teal < 80%, amber \u2265 80%, red > 100%) and the Expenses / Month / Top Category stat cards; (4) the Expenses list for the selected month with per-row Delete buttons (by expense ID) and a Clear Month button protected by a confirmation dialog. Toast notifications confirm every successful or failed action."),
  h3("3.3.2 Software and Hardware Interfaces"),
  body("The application tier uses the psycopg2 driver to talk to PostgreSQL over TCP on the host and port given by PG_HOST and PG_PORT (default port 5432). Connection credentials and database name are read from the .env file by python-dotenv. The Flask server binds to 127.0.0.1 on the port given by the PORT environment variable (default 5000). No special hardware is required; any machine capable of running Python 3 and a modern browser is sufficient."),
  h3("3.3.3 Communication Interfaces"),
  body("All client\u2013server communication uses HTTP/1.1 with JSON bodies (Content-Type: application/json) over the same origin through the relative base path /api. Cross-origin CORS headers are not enabled; the page is served by Flask itself. Errors are returned as JSON objects with success:false and a message for HTTP 400, 404, 405, 413 and 500 responses. The endpoints are listed in Appendix A."),
  h2("3.4 Database Requirements"),
  body("The PostgreSQL database budget_db contains four tables. users(user_id PK with CHECK user_id = 1 and DEFAULT 1, name, age, created_at, updated_at) stores the single profile; budgets(budget_id PK, user_id FK \u2192 users ON DELETE CASCADE, budget_year, budget_month, amount CHECK amount > 0, created_at, updated_at, UNIQUE(user_id, budget_year, budget_month)) stores one budget per month; categories(category_id PK, category_name UNIQUE) stores the six fixed categories; expenses(expense_id PK, user_id FK \u2192 users ON DELETE CASCADE, category_id FK \u2192 categories, item, amount CHECK amount > 0, expense_date, created_at) stores the records. Triggers keep users.updated_at and budgets.updated_at current, four indexes support lookups by user, date and category, and the monthly_summary view reports budget, expense count, total spent, remaining and used percent per user and month. The full design is documented in the SDS."),
  h2("3.5 Design Constraints"),
  body("The architecture is fixed to the three-tier model described in 2.1, and the storage design is fixed to relational PostgreSQL with a normalised schema (no duplicated month/year text columns; month and year are derived from expense_date). The API response format is kept compatible with the existing frontend: a user object with Name, Age, Total Budget, Expenses[] and the additional monthly fields Period, Summary and Budget Status."),

  h1("4. Validation Rules"),
  body("The following rules are enforced at the database level and repeated at the application level to give friendly error messages. All rules are tested in tests/test_app.py:"),
  tableTitle("Table 4-1  Validation rules"),
  tlt(["Field", "Rule", "Enforced by"], [
    ["name", "trimmed text, 1\u2013100 characters", "application + CHECK (length(trim(name)) > 0)"],
    ["age", "integer between 1 and 120", "application + CHECK (age BETWEEN 1 AND 120)"],
    ["monthly_budget", "number > 0, at most 2 decimals, not boolean/text", "application + CHECK (amount > 0)"],
    ["year / month", "year 2000\u20132100, month 1\u201312; both or neither", "application"],
    ["amount", "number > 0, at most 2 decimals, not boolean/text", "application + CHECK (amount > 0)"],
    ["category", "trimmed text 1\u201350 chars, must exist in categories", "application lookup + FOREIGN KEY"],
    ["item", "trimmed text, 1\u2013150 characters", "application + CHECK (length(trim(item)) > 0)"],
    ["expense_date", "required YYYY-MM-DD, 2000-01-01 to today (not future)", "application + CHECK (expense_date >= DATE '2000-01-01')"],
    ["user of expense", "profile must exist; single user with user_id = 1", "application + FOREIGN KEY + CHECK (user_id = 1)"],
    ["request body", "must be a JSON object; malformed or non-JSON rejected", "application (HTTP 400 JSON)"],
  ], [18, 42, 40]),
  spacer(),
  body("Budget status rules for the selected month: if no budget row exists (or budget \u2264 0) \u2192 none; else if total_spent > budget \u2192 danger; else if total_spent \u2265 0.8 \u00d7 budget \u2192 warning; otherwise \u2192 ok. The frontend renders the same status returned by the backend."),

  h1("5. Appendix A \u2014 REST Interface Summary"),
  tableTitle("Table 5-1  REST endpoints"),
  tlt(["Method & Path", "Purpose"], [
    ["GET /", "Serve the single-page frontend (index (1).html)"],
    ["GET /api/profile?year=&month=", "Read profile, selected month\u2019s budget, expenses, summary and status (year/month optional, default current month)"],
    ["POST /api/profile", "Create or update profile and upsert the monthly budget for the given year/month"],
    ["GET /api/expenses?year=&month=", "List expenses (optional year/month filter)"],
    ["POST /api/expenses", "Add an expense with category, item, amount and expense_date; returns it plus budget_status"],
    ["DELETE /api/expenses/<expense_id>", "Delete the expense with the given database ID"],
    ["DELETE /api/expenses/clear?year=&month=", "Delete expenses of the given month, or all expenses when no period is supplied"],
  ], [38, 62]),
];

/* ============ SDS ============ */
const sdsBody = [
  h1("1. Introduction"),
  h2("1.1 Purpose"),
  body("This Software Design Specification (SDS) translates the requirements of the SRS into a concrete technical design for the Smart Budget Manager. It describes the system architecture, the database design (including the ERD, EER and semantic-net models), the module and API design, and the data-flow design of the implemented system. It is the reference document for understanding how each requirement is realised in code and in the PostgreSQL schema."),
  h2("1.2 Scope and Design Goals"),
  body("The design covers the complete system: browser frontend, Flask REST backend and PostgreSQL database. The guiding design goals are: (1) separation of concerns through a strict three-tier architecture; (2) a normalised relational schema with integrity enforced by constraints rather than application code; (3) a same-origin JSON API with consistent validation and error handling; (4) correctness of monthly calculations through a dedicated budgets table and a monthly_summary view; (5) simplicity appropriate to a single-user course project, while keeping the door open for multi-user extension (every budget and expense row already carries a user_id foreign key)."),
  h2("1.3 Design Overview"),
  body("The system consists of 7 API endpoints (6 JSON endpoints plus the page route), 4 database tables (users, budgets, categories, expenses), 1 view (monthly_summary), 2 triggers and 4 indexes, and a single-page frontend with 4 functional areas. The following sections describe each layer top-down: architecture (Section 2), data design (Section 3), module design (Section 4), interface design (Section 5), data-flow design (Section 6) and requirement traceability (Section 7)."),

  h1("2. Architecture Design"),
  h2("2.1 Three-Tier Structure"),
  body("The application follows the three-tier architecture shown in Figure 2-1. The presentation tier runs entirely in the browser and owns no persistent state: after every mutation it re-fetches the selected month from the API. The application tier is stateless as well \u2014 each request opens its own database connection through the db_session() context manager, executes its SQL inside a transaction, commits on success, rolls back on error and always closes the connection \u2014 so the server can be restarted at any time without data loss. The data tier owns all persistent state and all integrity rules."),
  ...figure("architecture.png", 545, "Figure 2-1  Deployment architecture (three tiers)"),
  h2("2.2 Component Responsibilities"),
  tableTitle("Table 2-1  Components and responsibilities"),
  tlt(["Component", "Technology", "Responsibility"], [
    ["Presentation", "HTML5, Tailwind CSS, JS", "Forms, dashboard rendering, toasts, same-origin fetch calls to /api"],
    ["REST layer", "Flask + python-dotenv", "Routing, JSON serialisation, input validation, budget-status logic, JSON error handlers"],
    ["Data access", "psycopg2", "Parameterised SQL, transactions, commit/rollback, connect and statement timeouts"],
    ["Database", "PostgreSQL 18 (budget_db)", "Tables, constraints, triggers, view, indexes"],
  ], [22, 26, 52]),
  spacer(),
  body("Communication between tiers is synchronous: the browser issues HTTP requests (JSON), and Flask issues SQL through psycopg2. Nothing is cached between requests, which keeps the behaviour predictable and easy to demonstrate. The frontend does not poll the API on a timer, so values typed into forms are never overwritten while the user is editing."),

  h1("3. Data Design"),
  h2("3.1 Entity-Relationship Model"),
  body("The conceptual model contains four entities. USER records the profile owner; BUDGET records the monthly spending limit for one calendar month; EXPENSE records a single spending event; CATEGORY classifies expenses. A user sets many budgets (1:N, unique per year and month), a user records many expenses (1:N), every expense is classified under exactly one category (N:1), and a budget conceptually covers the expenses of its month (1:N). Monthly spending is derived from expenses and therefore not stored. The full Chen-notation diagram is shown in Figure 3-1."),
  ...figure("erd.png", 545, "Figure 3-1  ERD (Chen notation) of budget_db"),
  h2("3.2 Enhanced Model (EER)"),
  body("The EER model (Figure 3-2) extends the ERD with three concepts that document both the implemented system and its extension points: an AGGREGATION treats the user\u2013expense relationship as a unit that generates monthly REPORTs (realised today by the monthly_summary view); MONTHLY BUDGET is a weak entity identified by budget_year and budget_month and owned by USER through the identifying relationship allocates (now materialised as the budgets table, with amount as its descriptive attribute); and EXPENSE is specialised disjointly into RECURRING and ONE-TIME expenses \u2014 a designed-in extension point, not yet materialised in tables."),
  ...figure("eer.png", 545, "Figure 3-2  EER diagram: aggregation, weak entity and specialisation"),
  h2("3.3 Semantic Network"),
  body("Figure 3-3 presents the same domain as a semantic network: concepts (Profile, Budget, Expense, Category, TotalSpending, Status, Dashboard) connected by labelled relations, with the six categories shown as instances of the Category concept. The network makes explicit the chain expense \u2192 aggregates into \u2192 TotalSpending \u2192 evaluated in \u2192 Status \u2192 displayed on \u2192 Dashboard, which is exactly the computation the backend performs for the selected month."),
  ...figure("semantic_net.png", 545, "Figure 3-3  Semantic network of the budget domain"),
  h2("3.4 Relational Schema"),
  tableTitle("Table 3-1  Tables of budget_db"),
  tlt(["Table", "Columns", "Constraints"], [
    ["users", "user_id SERIAL PK DEFAULT 1; name VARCHAR(100); age INT; created_at; updated_at", "CHECK user_id = 1 (single user); name non-blank; age 1\u2013120; updated_at trigger"],
    ["budgets", "budget_id SERIAL PK; user_id FK; budget_year INT; budget_month INT; amount NUMERIC(12,2); created_at; updated_at", "UNIQUE(user_id, budget_year, budget_month); year 2000\u20132100; month 1\u201312; amount > 0; updated_at trigger"],
    ["categories", "category_id SERIAL PK; category_name VARCHAR(50)", "category_name UNIQUE; 6 seeded rows"],
    ["expenses", "expense_id SERIAL PK; user_id FK; category_id FK; item VARCHAR(150); amount NUMERIC(12,2); expense_date DATE; created_at", "item non-blank; amount > 0; expense_date \u2265 2000-01-01; ON DELETE CASCADE; indexes"],
  ], [14, 48, 38]),
  spacer(),
  body("The view monthly_summary starts from budgets, left-joins the user profile and the expenses that fall inside each budget month, and returns budget_amount, expense_count, total_spent, remaining and used_percent; a budget month with no expenses shows zero totals. Triggers trg_users_updated_at and trg_budgets_updated_at set updated_at = NOW() before every UPDATE. Four explicit indexes on expenses (user, date, composite user+date, category) plus the unique index behind the one-budget-per-month constraint support the frequent lookups. The schema is fully reproducible by executing database.sql against a fresh database; migrations/001_monthly_budgets.sql upgrades an existing database without deleting rows."),

  h1("4. Module Design"),
  h2("4.1 Backend Modules"),
  body("app.py is organised into small functions rather than one monolith: load_dotenv() plus DB_CONFIG from environment variables (PG_HOST, PG_PORT, PG_DB, PG_USER and the required PG_PASSWORD, with no hard-coded fallback), db_session() (context manager yielding a cursor, committing on success, rolling back and closing on error, with connect_timeout=5 and statement_timeout=5000), ApiError and JSON error handlers (400/404/405/413/500), validation helpers (text, age, money, period, date), fetch_profile() (profile, month budget, filtered expenses, summary and status), budget_status() (threshold logic including the none state), and one route function per endpoint. POST /api/profile updates the users row and upserts the budgets row in one transaction; POST /api/expenses validates the category against the database before inserting."),
  h2("4.2 API Design"),
  tableTitle("Table 4-1  Endpoint design"),
  tlt(["Endpoint", "Input", "Output / effect"], [
    ["GET /api/profile?year=&month=", "optional period", "user object {Name, Age, Total Budget, Period, Expenses[], Summary, Budget Status} or user:null; never exposes environment secrets"],
    ["POST /api/profile", "{name, age, monthly_budget, year?, month?}", "atomic upsert of users (user_id = 1) and budgets (user, year, month); returns updated monthly user object"],
    ["GET /api/expenses?year=&month=", "optional period", "expenses list, optionally filtered to one month"],
    ["POST /api/expenses", "{category, item, amount, expense_date}", "INSERT expense (category resolved via categories); returns expense + budget_status for that expense\u2019s month"],
    ["DELETE /api/expenses/<expense_id>", "integer expense ID", "DELETE the expense row by primary key; 404 when not found"],
    ["DELETE /api/expenses/clear?year=&month=", "optional period", "DELETE expenses of that month, or all expenses when no period is given"],
  ], [28, 24, 48]),
  spacer(),
  h2("4.3 Budget Status Algorithm"),
  body("For the month being viewed (or the month of a newly inserted expense) the backend computes total_spent = SUM(amount) from expenses in that month and reads the budgets row for the same user, year and month. The thresholds are: no budget row \u2192 {status: none}; total_spent > budget \u2192 {status: danger}; total_spent \u2265 0.8 \u00d7 budget \u2192 {status: warning}; otherwise {status: ok}. Summary values (expense count, total spent, remaining, used percent) are returned alongside the status. The response travels to the frontend, which colours the progress bar (teal / amber / red) and raises the matching toast."),
  h2("4.4 Delete-by-ID and Clear Design"),
  body("Each expense returned by the API carries its database primary key as Id. The frontend passes this Id to DELETE /api/expenses/<expense_id>, and the backend deletes exactly that row with a parameterised query, returning 404 JSON when the ID does not exist. This removes the old index-based deletion, which could delete the wrong row when the list order changed. Clearing is scoped: DELETE /api/expenses/clear?year=&month= removes only the selected month, while DELETE /api/expenses/clear without a period removes all expenses. The frontend button is labelled Clear Month and asks for confirmation naming the selected month."),

  h1("5. Interface Design"),
  body("The frontend is a single page with four areas. The Budget Profile form collects name, age (number 1\u2013120) and the monthly budget (number > 0, 2 decimals) for the month selected in the dashboard month picker; a hint next to the label shows that month. The Add Expense form offers the six categories in a styled drop-down plus item, amount and expense date (default today, future dates blocked) fields; it requires a saved profile. The Monthly Overview dashboard shows the selected month label, Budget, Spent and Remaining cards, a progress bar with colour-coded fill, percentage, expense count and top category. The Expenses list renders one row per expense of the selected month (icon, item, category \u00b7 date, amount, Delete) and a Clear Month button guarded by a browser confirmation. All dynamic text is escaped before insertion into HTML. Every action ends in a toast; failures show the server-provided message when available, and the initial load shows an empty state instead of fabricated default values."),

  h1("6. Data Flow Design"),
  body("Figure 6-1 shows the context diagram (Level 0): the user exchanges profile data, monthly budgets, expense records (including the expense date) and removal commands with the system and receives the dashboard and status information back. Figure 6-2 decomposes the system into four processes: Manage Profile & Budget, Add Expense, Delete/Clear Expenses and Dashboard & Monthly Summary, served by the four data stores D1 Users, D4 Budgets, D2 Categories and D3 Expenses. Figure 6-3 explodes process 2.0 into its four sub-processes (validate input, resolve category, store record, compute status), which is the finest level of detail needed to understand the code."),
  ...figure("dfd_level0.png", 480, "Figure 6-1  DFD Level 0 (context diagram)"),
  ...figure("dfd_level1.png", 545, "Figure 6-2  DFD Level 1"),
  ...figure("dfd_level2.png", 545, "Figure 6-3  DFD Level 2 \u2014 explosion of process 2.0 Add Expense"),

  h1("7. Requirement Traceability"),
  tableTitle("Table 7-1  SRS requirements mapped to design elements"),
  tlt(["SRS", "Design realisation"], [
    ["FR-01, FR-02", "POST /api/profile \u2192 atomic upsert of users (user_id = 1) and budgets (user, year, month); CHECK constraints"],
    ["FR-03", "profile existence guard in POST /api/expenses (HTTP 400)"],
    ["FR-04, FR-05", "POST /api/expenses \u2192 expenses table, category_id FK lookup, validated expense_date column"],
    ["FR-06", "fetch_profile() / GET /api/expenses with year-month filter ORDER BY expense_id"],
    ["FR-07, FR-08", "DELETE /api/expenses/<expense_id> by primary key; DELETE /api/expenses/clear with optional month scope"],
    ["FR-09, FR-10", "budget_status() and monthly summary thresholds; frontend progress bar and toast"],
    ["FR-11", "frontend calculateStats() per-category sums of the selected month"],
    ["FR-12", "monthly_summary view (left join budgets to monthly expense totals)"],
    ["NFR-04", "psycopg2 parameterised queries; DB_CONFIG from .env via python-dotenv; no CORS"],
    ["NFR-07", "PK/FK/CHECK/UNIQUE constraint set of the schema, singleton users check"],
    ["NFR-08", "db_session() context manager, timeouts, ApiError JSON handlers"],
  ], [22, 78]),
];

/* ============ diagram documents ============ */
function diagramDoc(titleText, blocks) {
  return new Document({
    styles: baseStyles,
    sections: [{
      properties: {
        page: {
          size: { width: 11906, height: 16838 },
          margin: { top: 1440, bottom: 1440, left: 1701, right: 1417, header: 850, footer: 992 },
          pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
        },
      },
      headers: { default: pageHeader("Smart Budget Manager \u2014 " + titleText) },
      footers: { default: pageFooter() },
      children: [
        new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { before: 200, after: 120, line: Math.ceil(18 * 23), lineRule: "atLeast" },
          children: [new TextRun({ text: titleText, bold: true, size: 36, font: ENH })],
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { after: 300 },
          children: [new TextRun({ text: "Smart Budget Manager \u2014 Database Systems Assignment", size: 22, color: "404040", font: EN })],
        }),
        ...blocks,
      ],
    }],
  });
}

const dfdDoc = diagramDoc("Data Flow Diagrams (DFD)", [
  h2("1. Notation"),
  body("The DFDs use the Yourdon/DeMarco notation: rectangles are external entities, circles are processes, open rectangles divided by a vertical line are data stores (D1 Users, D4 Budgets, D2 Categories, D3 Expenses), and arrows are data flows labelled with the data moving along them."),
  h2("2. Level 0 \u2014 Context Diagram"),
  body("The context diagram treats the whole software as process 0 and shows only the boundary: the single external entity USER sends profile data, monthly budgets, expense records (with the entered date) and delete/clear commands into the system, and receives the budget status, alerts, the expense list and the monthly summary back."),
  ...figure("dfd_level0.png", 470, "Figure 1  DFD Level 0 (context diagram)"),
  h2("3. Level 1 \u2014 Major Processes"),
  body("Level 1 decomposes process 0 into four processes: 1.0 Manage Profile & Budget (writes D1 Users and upserts D4 Budgets), 2.0 Add Expense (validates input, reads D2 Categories, writes D3 Expenses), 3.0 Delete / Clear Expenses (deletes from D3 by ID or by month), and 4.0 Dashboard & Monthly Summary (reads the profile from D1, the monthly budget from D4 and monthly expense totals from D3, and returns the computed information to the user)."),
  ...figure("dfd_level1.png", 545, "Figure 2  DFD Level 1"),
  h2("4. Level 2 \u2014 Explosion of Process 2.0"),
  body("Process 2.0 Add Expense is the richest process, so it is exploded once more: 2.1 Validate Expense Input checks category, item, amount and expense date and returns a rejection to the user on invalid data; 2.2 Resolve Category translates the category name into category_id using D2; 2.3 Store Expense Record inserts the row into D3; 2.4 Compute Budget Status reads the expense month total from D3 and the monthly budget (year, month) from D4 and sends the confirmation with status none / ok / warning / danger back to the user."),
  ...figure("dfd_level2.png", 545, "Figure 3  DFD Level 2 \u2014 process 2.0 Add Expense"),
  h2("5. Balancing"),
  body("The diagrams are balanced: every flow entering or leaving process 0 in the context diagram appears at Level 1, and the input/output of process 2.0 at Level 1 matches the combined flows of 2.1\u20132.4 at Level 2. The stores correspond one-to-one to the PostgreSQL tables of budget_db (users, budgets, categories, expenses)."),
]);

const erdDoc = diagramDoc("Entity Relationship Diagram (ERD)", [
  h2("1. Purpose"),
  body("The ERD models the persistent data of Smart Budget Manager in Chen notation. It is the direct source of the relational schema: every entity became a table, every relationship a foreign key, and every attribute a column."),
  ...figure("erd.png", 545, "Figure 1  ERD of budget_db (Chen notation)"),
  h2("2. Entities and Attributes"),
  tableTitle("Table 1  Entities"),
  tlt(["Entity", "Attributes (key underlined)", "Description"], [
    ["USER", "user_id, name, age, created_at, updated_at", "The single budget owner (user_id = 1 enforced); one profile at a time"],
    ["BUDGET", "budget_id, budget_year, budget_month, amount, created_at, updated_at", "Monthly spending limit, unique per user and calendar month"],
    ["EXPENSE", "expense_id, item, amount, expense_date, created_at", "One spending event; monthly totals are derived and not stored"],
    ["CATEGORY", "category_id, category_name", "Fixed list of six categories seeded in the database"],
  ], [16, 44, 40]),
  spacer(),
  h2("3. Relationships and Cardinality"),
  tableTitle("Table 2  Relationships"),
  tlt(["Relationship", "Entities", "Cardinality", "Realised by"], [
    ["sets", "USER \u2013 BUDGET", "1 : N", "budgets.user_id FK; UNIQUE(user_id, budget_year, budget_month)"],
    ["covers", "BUDGET \u2013 EXPENSE", "1 : N (conceptual)", "budget and expense matched on the same year and month"],
    ["records", "USER \u2013 EXPENSE", "1 : N", "expenses.user_id FK ON DELETE CASCADE"],
    ["classified under", "EXPENSE \u2013 CATEGORY", "N : 1", "expenses.category_id FK"],
  ], [22, 26, 16, 36]),
  spacer(),
  h2("4. Mapping to the Relational Schema"),
  body("Each strong entity maps to one table with its key as PRIMARY KEY (SERIAL). The 1:N relationships map to foreign keys on the N side, which is why budgets and expenses carry user_id and expenses carries category_id. The CHECK constraints (amount > 0, age between 1 and 120, budget_year 2000\u20132100, budget_month 1\u201312, expense_date \u2265 2000-01-01) and the UNIQUE constraints (category_name, one budget per user per month) complete the schema. Monthly total spent is a derived value: it is computed by SUM(amount) in the application and by the monthly_summary view in the database rather than being stored, so it can never disagree with the underlying rows."),
]);

const eerDoc = diagramDoc("Enhanced ER Diagram (EER)", [
  h2("1. Purpose"),
  body("The EER diagram extends the basic ERD with three advanced modelling constructs \u2014 aggregation, weak entity and specialisation \u2014 to document both the implemented system and its designed extension points."),
  ...figure("eer.png", 545, "Figure 1  EER diagram of the budget domain"),
  h2("2. Aggregation"),
  body("The dashed frame around USER \u2013 records \u2013 EXPENSE expresses aggregation: the relationship itself is treated as a higher-level object. Here it captures the idea of a monthly spending context: the (user, expenses) aggregate generates REPORTs. In the current implementation the report is the monthly_summary view of PostgreSQL, which computes budget_amount, expense_count, total_spent, remaining and used_percent per user and month; the construct shows where a persistent report table would attach if the system grows."),
  h2("3. Weak Entity"),
  body("MONTHLY BUDGET is a weak entity: it cannot be identified by its own attributes alone and depends on its owner USER through the identifying relationship allocates (drawn with double diamond and double rectangle). Its partial key is the pair (budget_year, budget_month), which becomes a full key only in combination with the owner. This construct is materialised in the implemented schema as the budgets table, with UNIQUE(user_id, budget_year, budget_month) and amount as its descriptive attribute; the API upserts one budget row per selected month."),
  h2("4. Specialisation"),
  body("EXPENSE is specialised by the attribute expense_type into RECURRING EXPENSE and ONE-TIME EXPENSE. The circle marked \u201cd\u201d denotes a disjoint specialisation: an expense is either recurring or one-time, never both, and every expense belongs to at most one subclass (partial). The subclasses add their own attributes \u2014 frequency and next_due_date for recurring expenses, payment_method for one-time expenses. This construct is a design extension point only: it can be realised later with a type column plus optional tables, or with PostgreSQL table inheritance, without changing the existing expenses table."),
  h2("5. Summary"),
  tableTitle("Table 1  EER constructs used"),
  tlt(["Construct", "Notation", "Meaning in this project"], [
    ["Aggregation", "dashed frame", "(USER, EXPENSE) unit generates REPORT \u2192 monthly_summary view"],
    ["Weak entity", "double rectangle + double diamond", "MONTHLY BUDGET owned by USER, partial key (budget_year, budget_month) \u2192 budgets table"],
    ["Disjoint specialisation", "circle with d", "EXPENSE \u2192 RECURRING / ONE-TIME extension point (not implemented)"],
  ], [24, 30, 46]),
]);

const semDoc = diagramDoc("Semantic Network", [
  h2("1. Purpose"),
  body("A semantic network represents knowledge as concepts (nodes) connected by labelled relations (edges). It complements the ERD: the ERD describes the stored tables, while the semantic network describes the meaning of the domain, including computed concepts that are not stored in the database at all."),
  ...figure("semantic_net.png", 545, "Figure 1  Semantic network of the Smart Budget Manager domain"),
  h2("2. Concepts and Relations"),
  tableTitle("Table 1  Main concepts"),
  tlt(["Concept", "Kind", "Role in the system"], [
    ["User", "actor (instance)", "The person whose money is managed"],
    ["Profile, Budget", "concept", "The saved name/age record and the monthly spending limit for the selected month"],
    ["Expense", "concept", "A single spending event with Amount and Date (entered by the user)"],
    ["Category (+ 6 instances)", "concept + instances", "Food, Transport, Shopping, Bills, Entertainment, Other"],
    ["TotalSpending", "computed concept", "SUM of expense amounts in the selected month \u2014 not stored, always derived"],
    ["Status", "concept", "None / Under Control / Warning / Danger classes"],
    ["Dashboard", "concept", "The screen where status and monthly totals are displayed"],
  ], [24, 22, 54]),
  spacer(),
  body("The labelled edges read as sentences: a User has a Profile; a Profile includes a Budget; a User records Expenses; an Expense has an Amount and a Date; the Date determines the Month; an Expense belongs to a Category (with the six categories as instances); expenses aggregate into TotalSpending for the selected month; TotalSpending is evaluated in a Status which can be None, Under Control, Warning or Danger; the Budget sets the limit for the evaluation; and the Status is displayed on the Dashboard."),
  h2("3. Interpretation"),
  body("The network makes the information flow of the application explicit and is deliberately consistent with the DFD and the code: the chain Expense \u2192 TotalSpending \u2192 Status \u2192 Dashboard corresponds to the backend computation of SUM(amount) for the selected month compared against that month\u2019s budgets.amount with the 80% and 100% thresholds, and the Category instances correspond exactly to the six rows seeded in the categories table."),
]);

/* ============ write files ============ */
(async () => {
  const jobs = [
    ["SRS_Smart_Budget_Manager.docx", buildDoc({
      headerTitle: "SRS \u2014 Smart Budget Manager",
      coverCfg: {
        school: "\u3010University Name\u3011",
        docType: "Database Systems \u2014 Course Assignment",
        title: "Smart Budget Manager",
        subtitle: "Software Requirements Specification (SRS)",
        meta: coverMeta,
        date: "December 2026",
      },
      frontMatter: tocBlock(),
      bodyChildren: srsBody,
    })],
    ["SDS_Smart_Budget_Manager.docx", buildDoc({
      headerTitle: "SDS \u2014 Smart Budget Manager",
      coverCfg: {
        school: "\u3010University Name\u3011",
        docType: "Database Systems \u2014 Course Assignment",
        title: "Smart Budget Manager",
        subtitle: "Software Design Specification (SDS)",
        meta: coverMeta,
        date: "December 2026",
      },
      frontMatter: tocBlock(),
      bodyChildren: sdsBody,
    })],
    ["DFD_Smart_Budget_Manager.docx", dfdDoc],
    ["ERD_Smart_Budget_Manager.docx", erdDoc],
    ["EER_Smart_Budget_Manager.docx", eerDoc],
    ["Semantic_Net_Smart_Budget_Manager.docx", semDoc],
  ];
  for (const [name, doc] of jobs) {
    const buf = await Packer.toBuffer(doc);
    fs.writeFileSync(path.join(OUTDIR, name), buf);
    console.log("written", name);
  }
})();
