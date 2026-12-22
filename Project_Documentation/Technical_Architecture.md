# TaxWise AI — Technical Architecture

## 1. Architecture overview

TaxWise AI is a single-process Flask application serving a server-rendered HTML page and static assets. Browser JavaScript calls JSON API routes. A modular Python tax engine calculates estimates, SQLite stores completed calculations, an advisor service supplies general guidance, and ReportLab generates PDFs on demand.

```text
Browser
  ├── templates/index.html (served by Flask)
  ├── static/css/style.css
  ├── static/js/app.js ── Chart.js (CDN)
  └── JSON / PDF requests
        ↓
Flask application (app.py)
  ├── tax_engine/rules.py
  ├── tax_engine/calculator.py
  ├── database.py ── SQLite (instance/taxwise.sqlite3)
  ├── services/advisor.py ── built-in guidance or optional remote provider
  └── ReportLab PDF generation
```

## 2. Technology stack

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend | HTML5/Jinja template | Dashboard, calculator, simulator, advisor, and history markup |
| Styling | CSS3 | Fintech visual system and responsive layout |
| Browser logic | JavaScript | Form validation, API calls, result rendering, simulator, history, and navigation |
| Charts | Chart.js 4 (CDN) | Old/new regime comparison chart |
| Web server/API | Python Flask | Page rendering and JSON/PDF endpoints |
| Tax engine | Python standard library | Rule-driven deterministic calculation, validation, and rounding |
| Persistence | SQLite via `sqlite3` | Saved calculation history |
| PDF | ReportLab | In-memory downloadable PDF report |
| Optional AI | OpenAI-compatible chat-completions API | General guidance only; not used by the tax engine |

## 3. Python modules

### `app.py`

Creates the Flask app, initializes the database, renders the homepage, defines API routes, and generates PDF reports. Calculation errors become HTTP 400 responses; advisor-provider failures are logged and returned as explicit service errors.

### `tax_engine/rules.py`

Holds per-financial-year slab schedules, standard deductions, rebates, surcharge tiers/caps, cess, deduction limits, assessment year, source note, and verification status. FY 2025–26 remains configurable demo rules pending official rate verification. FY 2026–27 is marked as an unverified placeholder copied from FY 2025–26.

### `tax_engine/calculator.py`

Validates the supported resident-under-60 scope and amounts; enforces configured deduction caps; requires a separate-contribution confirmation when both 80C and NPS 80CCD(1B) are positive; computes old- and new-regime taxable income and tax independently; and returns structured estimates, recommendation, configured rule status, and disclaimers. The engine uses decimal arithmetic and rounds taxable income to the nearest ₹10 and final tax to the nearest rupee.

Entered 80C, 80D, HRA, and self-NPS 80CCD(1B) amounts are applied to the old-regime estimate only. The new-regime estimate uses its configured standard deduction. Employer NPS 80CCD(2) is not modelled. HRA and personal eligibility are not derived from source documents.

### `database.py`

Uses Flask’s application-context `g` to create/reuse a SQLite connection and closes it at context teardown. The `calculations` table stores:

- `id`: integer primary key
- `financial_year`
- `annual_income`
- `deductions_json`
- `result_json`
- `created_at`

The database file is configured at `instance/taxwise.sqlite3` by default.

### `services/advisor.py`

Provides built-in, rule-cautious guidance when no provider key is set. If `OPENAI_API_KEY` exists, it makes a server-side request to the configured OpenAI-compatible chat-completions endpoint. Optional environment settings are `OPENAI_BASE_URL` and `OPENAI_MODEL`. The service is separate from calculation logic.

## 4. Browser modules

### `templates/index.html`

Contains the single-page dashboard and sections for overview, calculator, simulator, advisor, and report history. It loads the CSS and JavaScript assets and exposes configured financial-year options.

### `static/css/style.css`

Defines the navy/violet fintech theme, cards, layouts, animations, form controls, mobile sidebar, and responsive breakpoints.

### `static/js/app.js`

Builds API request payloads from the form, provides client-side checks for the under-60 confirmation and conditional NPS/80C confirmation, posts calculations and previews, draws Chart.js results, updates the simulator, appends advisor messages safely as text, loads history, opens PDF reports, and resets current UI state.

## 5. API and data flow

| Method | Route | Behavior |
| --- | --- | --- |
| GET | `/` | Render dashboard with supported years |
| POST | `/api/calculate` | Validate, calculate, save to SQLite, and return result |
| POST | `/api/preview` | Validate and calculate without saving (simulator) |
| POST | `/api/advisor` | Return built-in or optional provider guidance |
| GET | `/api/history` | Return saved calculations, newest first |
| GET | `/api/report/<id>` | Generate and download a report for a saved calculation |
| GET | `/api/rules` | Return a year’s configured rules and verification status |
| GET | `/api/health` | Report application/database health and supported years |

**Calculation flow:** Browser form → `/api/calculate` → `calculate_tax()` → JSON result plus SQLite insert → dashboard cards/chart/detail view. The simulator follows the same engine through `/api/preview`, omitting the database insert. A report route retrieves a saved result and builds a PDF in memory.

## 6. Persistence and external services

Only successful `/api/calculate` submissions create history rows. Reset affects browser state and does not delete database history. The advisor does not contact an external service unless `OPENAI_API_KEY` is configured; when enabled, the advisor question and supplied estimate context are sent to the configured provider. The provider key stays server-side.

## 7. Runtime and verification

Install dependencies with `python -m pip install -r requirements.txt` and start locally with `python app.py`. The test suite is run with `python -m unittest discover -s tests -v`. The project has no account/authentication layer; the default configuration is intended for local demonstration, not public multi-user deployment.

## 8. Architecture constraints and limitations

- Tax tables are not automatically fetched or verified. The frontend and reports must retain their demo/unverified status until official rule maintenance is implemented.
- The engine’s supported profile is narrow: resident individual under 60 and salary-only estimate.
- Aggregate deduction inputs cannot prove eligibility or detect source-document overlap; the separate-contribution checkbox is a user attestation.
- The optional AI service can provide general guidance but must never become the source of calculated tax values.
- Chart.js is loaded from a CDN, so chart rendering requires access to that asset; core calculation and backend routes are local.
