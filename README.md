# SpiritStock: Store Management System

A full-stack point-of-sale and inventory application for a single liquor store: a React dashboard backed by a FastAPI service and a SQLite database, covering checkout, stock levels, low-stock alerts, customer loyalty points and spreadsheet-based stock imports.

[![CI](https://github.com/vishnu14377/store-management-system/actions/workflows/ci.yml/badge.svg)](https://github.com/vishnu14377/store-management-system/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?logo=sqlite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white)

## Overview

Small retail stores often track stock, sales and customer rewards in separate tools, which makes it hard to see what is running low or which products are selling. SpiritStock puts these into one browser-based dashboard. Every checkout records the sale and its line items, decrements stock, credits loyalty points to the customer (identified by mobile number) and re-evaluates reorder thresholds to raise low-stock alerts. Supplier deliveries and external sales can be applied in bulk by uploading spreadsheets, and a category-level analytics view ranks the best and worst sellers. The backend is a single FastAPI service using parameterized SQL over SQLite, so the whole system runs on one machine with no database server.

## Key features

- **Point of sale** - product search, cart, optional customer mobile number and points redemption; `POST /api/sales` stores the sale and its line items and decrements inventory.
- **Loyalty points** - customers are created automatically on first purchase by mobile number; the server credits 10 points per full $10 of the sale total, and the POS screen values each point at $0.01 when redeeming.
- **Inventory** - list, search and add products (brand, size in ml, type, quantity, reorder level, price); the API also exposes update and delete.
- **Low-stock alerts** - after every sale and sales-report import, any product at or below its reorder level gets one open alert (no duplicates while unresolved); alerts can be resolved from the UI.
- **Dashboard** - today's (UTC) transaction count and revenue, total customers and low-stock count, refreshed every 30 seconds.
- **Sales analytics** - top 10 and bottom 10 products by units sold within a category (among products with at least one sale), computed with a SQL join of `sale_items` and `inventory`.
- **Supplier invoice import (Excel)** - `.xlsx`/`.xls` files are parsed with pandas; columns are matched by header keywords, existing products (same brand, size and type) are topped up and unknown products are created with a default reorder level of 10.
- **Sales report import (CSV/Excel)** - `POST /api/sales/process-report` deducts quantities from matching products (never below zero) and re-checks alerts.
- **Accounts** - employee registration and login with bcrypt password hashing (passlib) and HS256 JWTs; the role (`admin` or `employee`) is shown in the dashboard header. See [Known limitations](#known-limitations) for what is not enforced.

## Architecture

```mermaid
flowchart LR
    User["Store staff (browser)"] --> UI["React 19 SPA<br/>frontend/src/App.js"]
    UI -->|JSON over HTTP| API["FastAPI service<br/>backend/server.py"]
    API --> Parsers["pandas spreadsheet parsers<br/>Excel and CSV imports"]
    API --> DAL["Data access layer<br/>backend/database.py"]
    DAL -->|aiosqlite| DB[("SQLite file<br/>liquor_store.db")]
    Seed["Seed scripts<br/>populate_sample_data.py<br/>migrate_to_sqlite.py"] --> DAL
```

| Component | Responsibility | Key files |
| --- | --- | --- |
| React SPA | Login/registration, dashboard tabs (POS, Inventory, Customers, Analytics, Alerts, Reports), API calls via axios | `frontend/src/App.js`, `frontend/src/components/ui/` |
| FastAPI service | REST endpoints under `/api`, request validation with Pydantic models, password hashing, JWT issuing, points and alert logic | `backend/server.py` |
| Spreadsheet parsers | Header-keyword column detection for supplier invoices; fixed-column parsing for sales reports | `backend/server.py` (`process_excel_file_enhanced`, `process_csv_sales_report`, `process_excel_sales_report`) |
| Data access layer | Creates tables and indexes on startup; async query helpers returning dicts | `backend/database.py` |
| SQLite database | Single-file store for employees, inventory, customers, sales, sale items and stock alerts | `liquor_store.db` (created at runtime, git-ignored) |
| Seed and dev scripts | Sample data, VS Code tasks and launch configurations | `populate_sample_data.py`, `migrate_to_sqlite.py`, `scripts/`, `.vscode/` |

### Data model

| Table | Columns | Notes |
| --- | --- | --- |
| `employees` | id, username, password_hash, role, created_at | `username` is unique |
| `inventory` | id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at | indexed on `type` |
| `customers` | id, mobile_number, name, points_balance, created_at, updated_at | `mobile_number` is unique |
| `sales` | id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id, pos_transaction_id | indexed on `date` |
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
    UI->>API: GET /api/customers/{mobile}
    API->>DB: SELECT customer by mobile_number
    API-->>UI: points_balance (404 for a new customer)
    Cashier->>UI: Complete sale (optional points to redeem)
    UI->>API: POST /api/sales
    API->>DB: Find customer or INSERT new one
    API->>DB: INSERT sales row and sale_items rows
    API->>DB: UPDATE inventory quantity per item
    API->>DB: UPDATE customer points_balance
    API->>DB: SELECT items at or below reorder_level
    API->>DB: INSERT stock_alerts (skip if already open)
    API-->>UI: sale_id
    UI->>API: GET /api/inventory (refresh catalog)
```

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, React Router 7, Create React App 5 via CRACO 7, Tailwind CSS 3, shadcn/ui (Radix UI primitives), lucide-react, axios |
| Backend | Python 3.11, FastAPI 0.110, Uvicorn, Pydantic v2, python-dotenv |
| Data | SQLite via aiosqlite (raw parameterized SQL, no ORM) |
| File processing | pandas with openpyxl / xlrd |
| Auth | passlib (bcrypt), PyJWT (HS256) |
| Tooling | VS Code tasks and launch configs, Yarn 1, GitHub Actions |

## Project structure

```text
.
├── backend/
│   ├── server.py              # FastAPI app: models, all /api routes, import parsers, alert logic
│   ├── database.py            # SQLite schema creation and async query helpers
│   ├── requirements.txt       # Python dependencies
│   ├── pyproject.toml         # black / isort / pylint / mypy settings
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
├── populate_sample_data.py    # Resets the database and inserts sample employees, products, customers, sales
├── migrate_to_sqlite.py       # Original seed script used by scripts/setup.sh (see limitations)
├── backend_test_sqlite.py     # End-to-end API script run against a live server
├── backend_test.py, test_file_uploads.py, populate_via_api.py   # API scripts written for the original hosted environment
├── sample_*.csv, sample_*.xlsx                                  # Sample invoices and sales reports for the import features
└── .github/workflows/ci.yml   # Backend smoke test and frontend production build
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
pip install -r requirements.txt
pip install bcrypt          # bcrypt backend for passlib; required for register/login but not listed in requirements.txt
cp .env.example .env

# Optional: create sample data (deletes existing rows, creates login admin_2025 / admin123)
PYTHONPATH=. python ../populate_sample_data.py

uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

The SQLite file is created as `liquor_store.db` in the directory the server is started from. Interactive API docs are served at `http://localhost:8001/docs`.

### Frontend

```bash
cd frontend
cp .env.example .env        # sets REACT_APP_BACKEND_URL=http://localhost:8001
yarn install --frozen-lockfile
yarn start                  # http://localhost:3000
```

`yarn build` produces a static production bundle in `frontend/build/`.

VS Code users can use the bundled tasks and debug configurations instead; see [docs/vscode-setup.md](docs/vscode-setup.md).

Verified while preparing this README: the backend install and startup, the seed command above, login as `admin_2025`, the API smoke flow used in CI, `yarn install --frozen-lockfile` and `yarn build`. The interactive dev server (`yarn start`) and the VS Code tasks were not exercised.

## Configuration

| Name | Read by | Required | Purpose |
| --- | --- | --- | --- |
| `REACT_APP_BACKEND_URL` | `frontend/src/App.js` (build time) | Yes | Base URL of the backend; the app calls `${REACT_APP_BACKEND_URL}/api/...` |
| `DISABLE_HOT_RELOAD` | `frontend/craco.config.js` | No | `true` removes webpack hot reload and file watching |
| `CORS_ORIGINS` | `backend/server.py` | No | Comma-separated allowed origins; defaults to `*` |
| `DATABASE_URL` | `backend/database.py` | No | SQLite location as `sqlite:///<path>`; defaults to `sqlite:///./liquor_store.db`. Read at import time, before `backend/.env` is loaded, so it must be exported in the shell |
| `GOOGLE_API_KEY` | `backend/server.py` | No | Read at startup but not used by any endpoint at present |

Templates: `backend/.env.example` and `frontend/.env.example`. Real `.env` files are git-ignored.

## API reference

All routes are prefixed with `/api`. Request and response schemas are visible in the generated OpenAPI docs at `/docs`.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/auth/register` | Create an employee account (username, password, role) |
| POST | `/api/auth/login` | Verify credentials and return a JWT, role and user id |
| GET | `/api/inventory` | List products ordered by brand |
| POST | `/api/inventory` | Add a product |
| PUT | `/api/inventory/{item_id}` | Update fields of a product |
| DELETE | `/api/inventory/{item_id}` | Delete a product |
| GET | `/api/customers` | List customers, newest first |
| POST | `/api/customers` | Create a customer, or return the existing one for that mobile number |
| GET | `/api/customers/{mobile_number}` | Look up a customer and points balance |
| POST | `/api/sales` | Record a sale, decrement stock, update points, check alerts |
| GET | `/api/sales` | Latest 100 sales |
| POST | `/api/sales/process-report` | Upload a CSV/Excel sales report and deduct quantities |
| POST | `/api/invoices/process` | Upload a supplier invoice (Excel; PDF is a placeholder) and add stock |
| GET | `/api/analytics/top-sellers/{category}` | Top 10 products by units sold in a category |
| GET | `/api/analytics/worst-sellers/{category}` | Bottom 10 products by units sold in a category |
| GET | `/api/alerts` | Open stock alerts (latest 50) |
| PUT | `/api/alerts/{alert_id}/resolve` | Mark an alert resolved |
| GET | `/api/dashboard/stats` | Sales count and revenue since UTC midnight, customer count, low-stock count |

### Sample import files

| File | Rows | Format |
| --- | --- | --- |
| `sample_supplier_invoice_large.xlsx` / `.csv` | 480 | Invoice ID, Supplier Name, Brand, Product Type, Size ML, Quantity Delivered, Unit Cost, Total Cost, Delivery Date |
| `sample_invoice.csv` | 5 | brand, size_ml, type, quantity, price |
| `sample_sales_report.csv` | 4 | brand, size_ml, type, quantity (the column names the sales-report parser reads) |
| `sample_sales_report_320_fixed.csv` / `.xlsx` | 320 | Sales export with `brand`, `type`, `size_ml`, `quantity` columns plus extra fields |
| `sample_sales_report_320.csv` / `.xlsx` | 320 | Same data with title-case headers, which the parser does not recognize |

The invoice endpoint accepts only `.xlsx`, `.xls` and `.pdf`, so the CSV invoice samples cannot be uploaded as invoices.

## Testing

- **Continuous integration** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), on pushes to `main` and on pull requests:
  - *Backend*: installs `backend/requirements.txt` on Python 3.11, byte-compiles the backend and seed scripts, imports the app, then starts Uvicorn against a fresh SQLite file and runs a smoke test: create a product, record a sale for a new customer, and assert the points balance, the low-stock alert and the top-sellers result.
  - *Frontend*: `yarn install --frozen-lockfile` and a production `yarn build` on Node 24.
- **End-to-end API script**: with the backend running and sample data loaded,

  ```bash
  pip install aiohttp        # used by the script; not in requirements.txt
  REACT_APP_BACKEND_URL=http://localhost:8001 python backend_test_sqlite.py
  ```

  It exercises registration, login, inventory, customers, sales, alerts and analytics (16 checks).
- `backend_test.py`, `test_file_uploads.py` and `populate_via_api.py` point at the hosted preview URL and `/app/...` paths of the environment the project was originally built in; edit the URLs and paths before running them locally.
- There is no offline unit test suite yet; `tests/` is an empty package.

## Design decisions and tradeoffs

- **SQLite instead of a database server.** The project started on MongoDB and was moved to SQLite (the analytics endpoints still shape their output to match the earlier MongoDB aggregation format). A single file suits a single-store deployment and needs no setup; the cost is limited write concurrency and no multi-store sharing.
- **Raw parameterized SQL through a thin async helper.** `database.py` opens an aiosqlite connection per call and returns plain dicts, which keeps queries explicit and easy to read. Schema is created with `CREATE TABLE IF NOT EXISTS` at startup instead of a migration tool, so schema changes require manual handling.
- **Keyword-based column detection for supplier spreadsheets.** Invoice headers are matched by substrings such as `brand`, `size`, `qty` and `price`, which tolerates differently formatted supplier files but can pick the wrong column when several headers match.
- **Polling instead of push.** The dashboard re-fetches statistics every 30 seconds; there are no WebSockets or background workers, and alerts are evaluated synchronously at the end of a sale or import.
- **One-file frontend.** All screens live in `frontend/src/App.js` on top of generated shadcn/ui components, which kept iteration fast but would need to be split into feature modules as the app grows.

## Known limitations

- **Authorization is not enforced.** `/api/auth/login` issues a JWT, but no other endpoint verifies it, and registration lets any caller pick the `admin` role. The JWT signing key is a hard-coded placeholder in `backend/server.py`.
- **Inventory updates accept arbitrary keys.** `PUT /api/inventory/{item_id}` builds the column list from the request body keys (values are parameterized, column names are not); fields should be whitelisted.
- **Sales are not atomic.** Each write in `POST /api/sales` commits separately, so a failure part-way can leave a partial sale. Redeemed points are not checked against the balance, and the stored `total_amount` is the pre-discount total.
- **Imports are partial.** PDF invoices return a fixed two-item placeholder instead of parsed data. With `sample_supplier_invoice_large.xlsx`, the keyword matcher maps "Product Type" to the brand and "Total Cost" to the price, and every row gets the type `other`. Unsupported file types on both upload endpoints (`/api/invoices/process` and `/api/sales/process-report`) return HTTP 500 instead of 400, because the 400 is raised inside a broad `except Exception` block. The "Sales Reports" tab in the UI simulates processing and does not yet call `/api/sales/process-report`.
- **"Today" is a UTC day.** `GET /api/dashboard/stats` counts sales from UTC midnight, so for a store outside UTC the daily figures reset at a different local time.
- **UI gaps.** The edit and delete buttons in the inventory table have no handlers yet. The reports screen describes invoice processing as AI-driven, but the code uses rule-based parsing only.
- **Setup scripts.** `scripts/setup.sh` seeds data via `migrate_to_sqlite.py`, whose pre-computed password hashes do not match the documented `admin_2025` / `admin123` login; use `populate_sample_data.py` (see Getting started) or register a new account. `requirements.txt` omits `bcrypt` and lists several packages the backend does not import (for example boto3, python-jose, jq, typer).
- **Frontend shell.** `frontend/public/index.html` still carries the page title, badge and third-party analytics snippet from the app builder used to scaffold the project.

### Possible next steps

1. Add a FastAPI dependency that validates the bearer token and checks roles on write endpoints; move the signing key to configuration.
2. Wrap each sale in a single transaction and validate point redemption against the balance.
3. Whitelist updatable inventory fields and wire the edit/delete buttons.
4. Replace the PDF placeholder with real text extraction and connect the sales-report upload in the UI.
5. Add a pytest suite using FastAPI's test client and a temporary SQLite file.
