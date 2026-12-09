# SpiritStock: Store Management System

A full-stack point-of-sale and inventory application for a single liquor store: a React dashboard backed by a FastAPI service and a SQLite database, covering checkout, stock levels, low-stock alerts, customer loyalty points and spreadsheet and PDF stock imports.

[![CI](https://github.com/vishnu14377/store-management-system/actions/workflows/ci.yml/badge.svg)](https://github.com/vishnu14377/store-management-system/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?logo=sqlite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white)

## Overview

Small retail stores often track stock, sales and customer rewards in separate tools, which makes it hard to see what is running low or which products are selling. SpiritStock puts these into one browser-based dashboard. Every checkout records the sale and its line items, decrements stock and credits loyalty points to the customer (identified by mobile number) in a single database transaction, then re-evaluates reorder thresholds to raise low-stock alerts. Supplier deliveries (Excel or PDF) and external sales (CSV or Excel) can be applied in bulk by uploading files, and a category-level analytics view ranks the best and worst sellers. Every API route except login and registration requires a signed, expiring JWT, and product changes and imports require the admin role. The backend is a single FastAPI service using parameterized SQL over SQLite, so the whole system runs on one machine with no database server.

## Key features

- **Point of sale** - product search, cart, optional customer mobile number and points redemption; `POST /api/sales` stores the sale (attributed to the signed-in employee), its line items, the stock decrements and the points update in one SQLite transaction, so a failure part-way leaves no partial sale.
- **Loyalty points** - customers are created automatically on first purchase by mobile number; the server credits 10 points per full $10 of the sale total and rejects a redemption larger than the customer's balance; the POS screen values each point at $0.01 when redeeming.
- **Inventory** - list and search products (brand, size in ml, type, quantity, reorder level, price); admins can add, edit and delete them from the table, choosing the type from a fixed list. The API stores types trimmed and lowercase, the form imports produce and analytics filter on. `PUT /api/inventory/{item_id}` accepts only those six fields and rejects any other key with HTTP 422.
- **Low-stock alerts** - after every sale, inventory edit and sales-report import, any product at or below its reorder level gets one open alert (no duplicates while unresolved); alerts can be resolved from the UI.
- **Dashboard** - today's (UTC) transaction count and revenue, total customers and low-stock count, refreshed every 30 seconds.
- **Sales analytics** - top 10 and bottom 10 products by units sold within a category (among products with at least one sale), computed with a SQL join of `sale_items` and `inventory`.
- **Supplier invoice import (Excel or PDF)** - `.xlsx`/`.xls` files are read with pandas; PDFs are read with pdfplumber, first from ruled tables and otherwise from text lines of the form `<brand> <size> [ml] <type> <quantity> [$]<unit price>`, where the size is 50 to 5000 ml and the price has cents (for example `Highland Malt 750 ml whiskey 12 $31.50`). Columns are matched by header name (see [Design decisions](#design-decisions-and-tradeoffs)); existing products (same brand, size and type) are topped up and unknown products are created with a default reorder level of 10. The whole file is applied in one transaction.
- **Sales report import (CSV or Excel)** - `POST /api/sales/process-report` uses the same header matching, deducts quantities from matching products (never below zero), lists products it could not match and re-checks alerts. The Reports tab uploads to this endpoint and shows the per-row result.
- **Accounts and access control** - login with bcrypt password hashing (passlib) and HS256 JWTs that expire after `JWT_EXPIRE_MINUTES` (default 480). A FastAPI dependency verifies the token's signature and expiry and loads the employee on every non-auth route; product create/edit/delete and both imports also require the `admin` role. Self-registration always creates an `employee` account; admin accounts come from the seed scripts. The frontend sends the token as `Authorization: Bearer <token>` and returns to the login screen on HTTP 401.

## Architecture

```mermaid
flowchart LR
    User["Store staff (browser)"] --> UI["React 19 SPA<br/>frontend/src/App.js"]
    UI -->|"JSON over HTTP, Bearer JWT"| API["FastAPI service<br/>backend/server.py"]
    API --> Auth["Auth dependencies<br/>get_current_user, require_admin"]
    API --> Parsers["Import parsers<br/>pandas for Excel and CSV<br/>pdfplumber for PDF"]
    API --> DAL["Data access layer<br/>backend/database.py"]
    Auth --> DAL
    DAL -->|aiosqlite| DB[("SQLite file<br/>liquor_store.db")]
    Seed["Seed scripts<br/>populate_sample_data.py<br/>migrate_to_sqlite.py"] --> DAL
```

| Component | Responsibility | Key files |
| --- | --- | --- |
| React SPA | Login/registration, dashboard tabs (POS, Inventory, Customers, Analytics, Alerts, Reports), API calls via axios with a bearer-token interceptor; admin-only controls are hidden for employees | `frontend/src/App.js`, `frontend/src/components/ui/` |
| FastAPI service | Public `/api/auth` routes and a token-protected `/api` router, request validation with Pydantic models, password hashing, JWT issuing and verification, points and alert logic | `backend/server.py` |
| Import parsers | Ranked header matching shared by invoices and sales reports; pdfplumber table and text-line extraction for PDF invoices | `backend/server.py` (`classify_column`, `match_columns`, `records_from_rows`, `extract_invoice_rows_from_pdf`) |
| Data access layer | Loads `backend/.env`, creates tables and indexes on startup, async query helpers returning dicts, and a `transaction()` context manager used by sales, deletes and imports | `backend/database.py` |
| SQLite database | Single-file store for employees, inventory, customers, sales, sale items and stock alerts | `liquor_store.db` (created at runtime, git-ignored) |
| Seed and dev scripts | Sample data, VS Code tasks and launch configurations | `populate_sample_data.py`, `migrate_to_sqlite.py`, `scripts/`, `.vscode/` |

### Data model

| Table | Columns | Notes |
| --- | --- | --- |
| `employees` | id, username, password_hash, role, created_at | `username` is unique |
| `inventory` | id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at | indexed on `type` |
| `customers` | id, mobile_number, name, points_balance, created_at, updated_at | `mobile_number` is unique |
| `sales` | id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id, pos_transaction_id | indexed on `date`; `employee_id` is the signed-in employee |
| `sale_items` | id, sale_id, inventory_id, quantity, price | indexed on `sale_id` |
| `stock_alerts` | id, inventory_id, alert_type, message, created_at, resolved_at | open alerts have `resolved_at` = NULL |

IDs are UUID strings and timestamps are ISO-8601 strings.

## Checkout flow

```mermaid
sequenceDiagram
    participant Cashier
    participant UI as React POS
    participant API as FastAPI
    participant DB as SQLite
    Cashier->>UI: Add products to cart, enter customer mobile
    UI->>API: GET /api/customers/{mobile} with Bearer token
    API->>DB: SELECT employee named in the verified token
    API->>DB: SELECT customer by mobile_number
    API-->>UI: points_balance or 404 for a new customer
    Cashier->>UI: Complete sale with optional points to redeem
    UI->>API: POST /api/sales with Bearer token
    API->>DB: BEGIN IMMEDIATE
    API->>DB: Find customer or INSERT new one
    API->>DB: Reject with 400 and ROLLBACK if points exceed the balance
    API->>DB: INSERT sales row, then per item UPDATE inventory and INSERT sale_items
    API->>DB: UPDATE customer points_balance
    API->>DB: COMMIT
    API->>DB: INSERT stock_alerts for items at or below reorder_level unless one is open
    API-->>UI: sale_id
    UI->>API: GET /api/inventory to refresh the catalog
```

An unknown `inventory_id` in any line item also rolls the whole transaction back. A 401 from any call clears the stored token and shows the login screen.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, React Router 7, Create React App 5 via CRACO 7, Tailwind CSS 3, shadcn/ui (Radix UI primitives), lucide-react, axios |
| Backend | Python 3.11, FastAPI 0.110, Uvicorn, Pydantic v2, python-dotenv |
| Data | SQLite via aiosqlite (raw parameterized SQL, no ORM) |
| File processing | pandas with openpyxl / xlrd, pdfplumber |
| Auth | passlib 1.7.4 with bcrypt 4.0.1, PyJWT (HS256 with expiry), FastAPI `HTTPBearer` dependency |
| Testing | pytest with FastAPI `TestClient` and a temporary SQLite file per test |
| Tooling | VS Code tasks and launch configs, Yarn 1, GitHub Actions |

## Project structure

```text
.
├── backend/
│   ├── server.py              # FastAPI app: models, auth dependencies, all /api routes, import parsers, alert logic
│   ├── database.py            # SQLite schema creation, async query helpers, transaction() helper
│   ├── tests/                 # pytest suite (auth, inventory, sales, imports, seed scripts)
│   ├── requirements.txt       # Runtime dependencies
│   ├── requirements-dev.txt   # Runtime dependencies plus pytest, httpx, black, isort and flake8
│   ├── pyproject.toml         # pytest, black, isort, pylint and mypy settings
│   └── .env.example           # Backend configuration template
├── frontend/
│   ├── src/App.js             # Single-file React app (auth context, dashboard and all tabs)
│   ├── src/components/ui/     # shadcn/ui component library (46 components)
│   ├── craco.config.js        # Webpack alias and optional hot-reload switch
│   ├── package.json, yarn.lock
│   ├── README.md              # Frontend layout and commands
│   └── .env.example           # Frontend configuration template
├── docs/vscode-setup.md       # VS Code tasks, debug configurations and troubleshooting
├── scripts/                   # setup.sh (install + seed) and reset_db.sh
├── sample_data/               # Sample supplier invoices and sales reports for the import features
├── populate_sample_data.py    # Resets the database and inserts sample employees, products, customers, sales
├── migrate_to_sqlite.py       # Seed script used by scripts/setup.sh and scripts/reset_db.sh
└── .github/workflows/ci.yml   # pytest suite, server smoke test and frontend production build
```

## Getting started

### Prerequisites

- Python 3.11
- Node.js (CI uses Node 24) and Yarn 1.22

### Backend

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt     # or requirements.txt without the test and format tools
cp .env.example .env
# Set the required signing key in .env, for example:
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(32))" >> .env

# Optional: create sample data (deletes existing rows). Demo logins:
#   admin_2025 / admin123 (admin), employee01 / emp123 (employee)
python ../populate_sample_data.py

uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

The server exits at import with a message naming `JWT_SECRET_KEY` if the key is missing. The SQLite file is created as `liquor_store.db` in the directory the server is started from unless `DATABASE_URL` says otherwise. Interactive API docs are served at `http://localhost:8001/docs`; use the Authorize button with a token from `/api/auth/login` to call protected routes there. Accounts created through the registration form are employees; use the seeded `admin_2025` account for inventory changes and imports.

### Frontend

```bash
cd frontend
cp .env.example .env        # sets REACT_APP_BACKEND_URL=http://localhost:8001
yarn install --frozen-lockfile
yarn start                  # http://localhost:3000
```

`yarn build` produces a static production bundle in `frontend/build/`.

VS Code users can use the bundled tasks and debug configurations instead; see [docs/vscode-setup.md](docs/vscode-setup.md).

## Configuration

| Name | Read by | Required | Purpose |
| --- | --- | --- | --- |
| `REACT_APP_BACKEND_URL` | `frontend/src/App.js` (build time) | Yes | Base URL of the backend; the app calls `${REACT_APP_BACKEND_URL}/api/...` |
| `DISABLE_HOT_RELOAD` | `frontend/craco.config.js` | No | `true` removes webpack hot reload and file watching |
| `JWT_SECRET_KEY` | `backend/server.py` | Yes | HS256 signing key for login tokens; no default, the server refuses to start without it |
| `JWT_EXPIRE_MINUTES` | `backend/server.py` | No | Token lifetime in minutes; defaults to 480 |
| `CORS_ORIGINS` | `backend/server.py` | No | Comma-separated allowed origins; defaults to `*`. Credentialed (cookie) requests are not allowed, since auth uses the `Authorization` header |
| `DATABASE_URL` | `backend/database.py` | No | SQLite location as `sqlite:///<path>`; defaults to `sqlite:///./liquor_store.db` |

Backend values can be exported in the shell or placed in `backend/.env`, which `backend/database.py` and `backend/server.py` load at import time (shell values win). Templates: `backend/.env.example` and `frontend/.env.example`. Real `.env` files are git-ignored.

## API reference

All routes are prefixed with `/api`. Request and response schemas are visible in the generated OpenAPI docs at `/docs`.

Access: **public** routes need no token. **Employee** routes need `Authorization: Bearer <token>` from `/api/auth/login` for any account and return 401 when the token is missing, malformed, wrongly signed, expired or names a deleted account. **Admin** routes additionally return 403 for non-admin accounts.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | public | Create an account (username, password); the role is always `employee` |
| POST | `/api/auth/login` | public | Verify credentials and return a JWT, role and user id |
| GET | `/api/inventory` | employee | List products ordered by brand |
| POST | `/api/inventory` | admin | Add a product (the type is stored trimmed and lowercase) |
| PUT | `/api/inventory/{item_id}` | admin | Update brand, size_ml, type, quantity, reorder_level and/or price; other keys return 422, an unknown id 404 |
| DELETE | `/api/inventory/{item_id}` | admin | Delete a product and resolve its open alerts |
| GET | `/api/customers` | employee | List customers, newest first |
| POST | `/api/customers` | employee | Create a customer, or return the existing one for that mobile number |
| GET | `/api/customers/{mobile_number}` | employee | Look up a customer and points balance |
| POST | `/api/sales` | employee | Record a sale in one transaction; 400 if redeemed points exceed the balance or an item id is unknown |
| GET | `/api/sales` | employee | Latest 100 sales |
| POST | `/api/sales/process-report` | admin | Upload a CSV/Excel sales report and deduct quantities |
| POST | `/api/invoices/process` | admin | Upload a supplier invoice (Excel or PDF) and add stock |
| GET | `/api/analytics/top-sellers/{category}` | employee | Top 10 products by units sold in a category |
| GET | `/api/analytics/worst-sellers/{category}` | employee | Bottom 10 products by units sold in a category |
| GET | `/api/alerts` | employee | Open stock alerts (latest 50) |
| PUT | `/api/alerts/{alert_id}/resolve` | employee | Mark an alert resolved |
| GET | `/api/dashboard/stats` | employee | Sales count and revenue since UTC midnight, customer count, low-stock count |

Both upload routes return 415 for an unsupported file extension, 400 for a file that cannot be read, and 422 when no brand and quantity columns or no usable rows are found; nothing is written in those cases.

### Sample import files

All in `sample_data/`.

| File | Rows | Format |
| --- | --- | --- |
| `sample_supplier_invoice_large.xlsx` / `.csv` | 480 | Invoice ID, Supplier Name, Brand, Product Type, Size ML, Quantity Delivered, Unit Cost, Total Cost, Delivery Date. Matched as brand = Brand, type = Product Type, size = Size ML, quantity = Quantity Delivered, price = Unit Cost. The 50 rows whose size is a word such as "pack" or "bag" are skipped; the remaining 430 rows produce 424 products |
| `sample_invoice.csv` | 5 | brand, size_ml, type, quantity, price |
| `sample_sales_report.csv` | 4 | brand, size_ml, type, quantity |
| `sample_sales_report_320.csv` / `.xlsx` | 320 | Sales export with title-case headers (Brand, Product Type, Size ML, Quantity Sold) plus customer and price fields, which the import ignores |

The invoice endpoint accepts only `.xlsx`, `.xls` and `.pdf`, so the CSV invoice samples cannot be uploaded as invoices.

## Testing

- **pytest suite** (`backend/tests/`, 79 tests). Each test gets its own temporary SQLite file and talks to the app through FastAPI's `TestClient`; no server or network access is needed.

  ```bash
  cd backend
  pip install -r requirements-dev.txt
  python -m pytest -q
  ```

  | File | Covers |
  | --- | --- |
  | `test_auth.py` | 401 on every non-auth route without a token; malformed, wrongly signed, expired, expiry-less and deleted-account tokens; 403 for employees on admin routes; registration ignores a requested `admin` role and does not return the password hash; startup fails without `JWT_SECRET_KEY`; `DATABASE_URL` is read from `backend/.env`; CORS responses never allow credentials |
  | `test_inventory.py` | Whitelisted updates, 422 for unknown or SQL-like keys with the row unchanged, lowercase type on create and update, 400/404/422 cases, low-stock alert after an edit, delete resolving open alerts |
  | `test_sales.py` | Stock, points, alert and employee attribution for a sale; redemption within and above the balance; rollback of every write when a later line item fails; request validation |
  | `test_imports.py` | Header matching against the bundled sample invoice, the full sample invoice import, PDF table and PDF text-line extraction on PDFs generated in the test (header, address and summary lines are not imported), 400/415/422 responses, the title-case sample sales report |
  | `test_seed_scripts.py` | Both seed scripts, followed by login with each demo account |

- **Continuous integration** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), on pushes to `main` and on pull requests:
  - *Backend*: installs `backend/requirements-dev.txt` on Python 3.11, byte-compiles the backend and seed scripts, runs the pytest suite, then seeds a fresh SQLite file with `populate_sample_data.py`, starts Uvicorn with a generated `JWT_SECRET_KEY`, checks that `/api/inventory` returns 401 without a token, logs in as `admin_2025` and lists the six seeded products with the token.
  - *Frontend*: `yarn install --frozen-lockfile` and a production `yarn build` on Node 24 (GitHub Actions sets `CI=true`, so lint warnings fail the build).
- The frontend has no automated tests; CI only checks that the production build succeeds.

## Design decisions and tradeoffs

- **SQLite instead of a database server.** The project started on MongoDB and was moved to SQLite (the analytics endpoints still shape their output to match the earlier MongoDB aggregation format). A single file suits a single-store deployment and needs no setup; the cost is limited write concurrency and no multi-store sharing.
- **Raw parameterized SQL through a thin async helper.** `database.py` opens an aiosqlite connection per call and returns plain dicts, which keeps queries explicit and easy to read. Multi-statement writes (sales, product deletes and both imports) go through `db.transaction()`, which runs them on one connection after `BEGIN IMMEDIATE` and rolls back on any exception. Schema is created with `CREATE TABLE IF NOT EXISTS` at startup instead of a migration tool, so schema changes require manual handling.
- **Ranked header matching for imports.** Invoice and sales-report headers are split into words and mapped to fields: headers containing `total`, `supplier`, `vendor`, `customer`, `date` or `id` are ignored; `type`/`category` wins over `product` so "Product Type" is the type; a `unit` price or cost wins over a plain `cost`. This tolerates differently formatted files, but an unusual header (for example "Bottles" for quantity) is not recognized and the upload is rejected with 422 and the headers it found.
- **Authorization as a router dependency.** Every route on the `/api` router depends on `get_current_user`, so a new route is protected by default; only the separate `/api/auth` router is public. The role is read from the database on each request rather than trusted from the token, so a changed role or deleted account takes effect before the token expires.
- **Polling instead of push.** The dashboard re-fetches statistics every 30 seconds; there are no WebSockets or background workers, and alerts are evaluated synchronously at the end of a sale or import.
- **One-file frontend.** All screens live in `frontend/src/App.js` on top of generated shadcn/ui components, which kept iteration fast but would need to be split into feature modules as the app grows.

## Known limitations

- **Open self-registration.** Anyone who can reach the API can create an employee account, which can record sales and read customer data. There is no rate limiting or lockout on login.
- **Public demo credentials and no password change.** The only admin account is the one the seed scripts create, and its password (`admin123`, like `emp123` for `employee01`) is published in this README and the scripts. There is no endpoint or screen for changing a password, so before any shared deployment, change the demo passwords in `migrate_to_sqlite.py` / `populate_sample_data.py` before seeding, or replace the stored hashes directly in the database.
- **Token handling.** The frontend keeps the JWT in `localStorage`, which a cross-site scripting bug could read. There is no refresh token and no server-side revocation: signing out clears the browser copy only, and a token stays valid until it expires (deleting the account does revoke it).
- **Sale totals and stock.** The stored `total_amount` is the pre-discount total (redeemed points are recorded separately), and points are earned on that total. A POS sale is not checked against the quantity in stock, so stock can go negative.
- **Imports.** Sales-report uploads only deduct stock; they do not create `sales` rows or credit loyalty points. Invoice imports add quantity to existing products but do not change their price. Rows skipped for a missing brand, a non-positive quantity or a non-numeric size or price are not listed in the response. PDF extraction needs a text layer (scanned invoices are not OCR'd) and either a ruled table with recognizable headers or one item per line. On a PDF without such a table, every text line that fits the item-line shape (size 50 to 5000 and a price with cents) is imported as a product, even if it is not an invoice item.
- **Deletes.** Deleting a product keeps its `sale_items` rows, but analytics join on `inventory`, so the product disappears from the top and worst seller lists.
- **"Today" is a UTC day.** `GET /api/dashboard/stats` counts sales from UTC midnight, so for a store outside UTC the daily figures reset at a different local time.

### Possible next steps

1. Restrict registration to admins (or an invite flow), add login rate limiting and a password-change flow.
2. Store the discounted total on each sale and validate quantities against stock.
3. Record sales-report rows as sales so analytics and loyalty points include them.
4. Report skipped import rows in the upload response.
5. Add frontend tests for the auth interceptor and the inventory and upload flows.
