# TaxWise AI — Technical Architecture

## 1. Architecture overview

TaxWise AI is a single-process Flask application serving a server-rendered HTML page and static assets. Browser JavaScript calls JSON API routes. A modular Python tax engine calculates estimates, SQLite stores completed calculations, an advisor service supplies general guidance, and ReportLab generates PDFs on demand.

```text
Browser
  ├── templates/index.html (served by Flask)
  ├── static/css/style.css
  ├── static/js/app.js ── Chart.js (CDN)
  ├── static/manifest.json ── app metadata and icons
  └── service worker ── static cache and offline navigation fallback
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

Creates the Flask app, initializes the database, renders the homepage, serves the service worker at `/service-worker.js` with root scope, defines API routes, and generates PDF reports. Calculation errors become HTTP 400 responses; advisor-provider failures are logged and returned as explicit service errors.

### `tax_engine/rules.py`

Holds per-financial-year slab schedules, standard deductions, rebates, surcharge tiers/caps, cess, deduction limits, assessment year, source note, and verification status. FY 2025–26 remains configurable demo rules pending official rate verification. FY 2026–27 is marked as an unverified placeholder copied from FY 2025–26.

### `tax_engine/calculator.py`

Validates the supported resident-under-60 scope and amounts; enforces configured deduction caps; requires a separate-contribution confirmation when both 80C and NPS 80CCD(1B) are positive; computes old- and new-regime taxable income and tax independently; and returns structured estimates, recommendation, configured rule status, and disclaimers. The engine uses decimal arithmetic and rounds taxable income to the nearest ₹10 and final tax to the nearest rupee.

Entered 80C, 80D, HRA, and self-NPS 80CCD(1B) amounts are applied to the old-regime estimate only. The new-regime estimate uses its configured standard deduction. Employer NPS 80CCD(2) is not modelled. HRA and personal eligibility are not derived from source documents.

At a high level, the engine obtains the selected rule set, validates the requested profile and deduction inputs, computes taxable income for each regime, applies the configured slab/rebate/surcharge/cess logic, and compares the resulting totals. The recommended regime is the one with the lower calculated total; equal totals resolve to the new-regime label in the current implementation. This comparison reports the configured estimates and is not an official tax determination.

### `database.py`

Uses Flask’s application-context `g` to create/reuse a SQLite connection and closes it at context teardown. The `calculations` table stores:

- `id`: integer primary key
- `financial_year`
- `annual_income`
- `deductions_json`
- `result_json`
- `created_at`

The database file is configured at `instance/taxwise.sqlite3` by default.

The `/api/calculate` handler inserts a row only after a successful calculation. The result JSON stored with the row contains the estimate needed to load history and generate a report. `/api/preview` does not write a row. The UI reset action is client-side and does not clear this table.

### `services/advisor.py`

Provides built-in, rule-cautious guidance when no provider key is set. If `OPENAI_API_KEY` exists, it makes a server-side request to the configured OpenAI-compatible chat-completions endpoint. Optional environment settings are `OPENAI_BASE_URL` and `OPENAI_MODEL`. The service is separate from calculation logic.

The Flask route accepts a non-empty question up to 1,200 characters. The built-in response uses simple topic matching for deduction/saving, regime, and general questions; it may include the current estimate’s recommendation and difference when calculation context is supplied. For the optional provider, the service sends the question and a bounded JSON representation of the calculation context, uses a request timeout, and returns the provider answer or an explicit error. The frontend displays the source label returned by the service.

### PDF report generation

PDF construction is implemented in the `/api/report/<id>` route in `app.py`, rather than a separate report module. The route looks up the saved calculation, imports ReportLab when needed, writes a formatted A4 report to an in-memory buffer, and returns it as an attachment. The report presents income and deduction inputs, standard deductions, taxable income and total estimated tax for both regimes, potential difference, lower-estimate regime, planning topics, rule status, and disclaimer. If the record does not exist, the route returns 404; if ReportLab is unavailable, it returns 503.

## 4. Browser modules

### `templates/index.html`

Contains the single-page dashboard and sections for overview, calculator, simulator, advisor, and report history. It loads the CSS and JavaScript assets and exposes configured financial-year options.

### `static/css/style.css`

Defines the navy/violet fintech theme, cards, layouts, animations, form controls, mobile sidebar, and responsive breakpoints.

### `static/js/app.js`

Builds API request payloads from the form, registers `/service-worker.js`, provides client-side checks for the under-60 confirmation and conditional NPS/80C confirmation, posts calculations and previews, draws Chart.js results, updates the simulator, appends advisor messages safely as text, loads history, opens PDF reports, and resets current UI state.

## 5. Progressive Web App behavior

`static/manifest.json` declares the application name, short name, root start URL and scope, standalone display mode, colors, and 192×192/512×512 PNG icons. The template links the manifest and icon assets. `app.py` serves `static/service-worker.js` at the origin root and sets `Service-Worker-Allowed: /`, allowing the worker to control the dashboard rather than only the `/static/` path.

The worker pre-caches the local CSS, JavaScript, manifest, icons, and `static/offline.html`. Static same-origin GET requests use cache-first behavior with successful network responses cached for later use. Page navigations use network-first behavior and fall back to the offline page. API requests and PDF reports are excluded from caching so saved or changing user data is not stored by the service worker. Calculations and other backend-dependent features require connectivity to Flask.

## 6. API and data flow

| Method | Route | Behavior |
| --- | --- | --- |
| GET | `/` | Render dashboard with supported years |
| GET | `/service-worker.js` | Serve root-scoped PWA service worker |
| POST | `/api/calculate` | Validate, calculate, save to SQLite, and return result |
| POST | `/api/preview` | Validate and calculate without saving (simulator) |
| POST | `/api/advisor` | Return built-in or optional provider guidance |
| GET | `/api/history` | Return saved calculations, newest first |
| GET | `/api/report/<id>` | Generate and download a report for a saved calculation |
| GET | `/api/rules` | Return a year’s configured rules and verification status |
| GET | `/api/health` | Report application/database health and supported years |

**Calculation flow:** Browser form → `/api/calculate` → `calculate_tax()` → JSON result plus SQLite insert → dashboard cards/chart/detail view. The simulator follows the same engine through `/api/preview`, omitting the database insert. A report route retrieves a saved result and builds a PDF in memory.

### Request and response boundaries

- Calculation and preview inputs are JSON objects containing `annual_income`, `financial_year`, `under_60`, a `deductions` object, and (when applicable) `nps_contributions_distinct`.
- Calculation validation failures return JSON error messages with HTTP 400. A successful calculation returns the estimate and saved record ID.
- The advisor route accepts `question` and optional calculation context. Invalid question lengths return HTTP 400; provider failures are logged and surfaced as HTTP 502.
- History returns a bounded list of serialized records; the requested limit is constrained by the route.
- Report requests require an existing integer calculation ID.
- The health route reports application status, database connectivity, and configured years. The rules route returns a selected ruleset or a validation error for an unsupported year.

## 7. Persistence and external services

Only successful `/api/calculate` submissions create history rows. Reset affects browser state and does not delete database history. The advisor does not contact an external service unless `OPENAI_API_KEY` is configured; when enabled, the advisor question and supplied estimate context are sent to the configured provider. The provider key stays server-side.

Chart.js and the selected web fonts are loaded by the browser from external CDNs. The Flask application serves the core HTML, CSS, JavaScript, and API locally, but chart rendering and those fonts may depend on network access. The tax engine and PDF route do not depend on the advisor provider.

## 8. Runtime and verification

Install dependencies with `python -m pip install -r requirements.txt` and start locally with `python app.py`. For Render, deploy over HTTPS and use a WSGI start command such as `gunicorn app:app`. The PWA install flow requires a secure context; localhost is treated as secure for local testing. The test suite is run with `python -m unittest discover -s tests -v`. The project has no account/authentication layer; the default configuration is intended for local demonstration, not public multi-user deployment.

## 9. Architecture constraints and limitations

- Tax tables are not automatically fetched or verified. The frontend and reports must retain their demo/unverified status until official rule maintenance is implemented.
- The engine’s supported profile is narrow: resident individual under 60 and salary-only estimate.
- Aggregate deduction inputs cannot prove eligibility or detect source-document overlap; the separate-contribution checkbox is a user attestation.
- The optional AI service can provide general guidance but must never become the source of calculated tax values.
- Chart.js is loaded from a CDN, so chart rendering requires access to that asset; core calculation and backend routes are local.
- The service worker only provides an offline fallback and cached local static assets; it does not make the tax calculator or other API-backed features available offline.
- There is no authentication or per-user data partitioning. The default development server and SQLite setup are for local demonstration and are not configured as a hardened public service.
