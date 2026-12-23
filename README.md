# TaxWise AI
## Intelligent Tax Saving Assistant

TaxWise AI is a local-first web application for exploring Indian salary-tax estimates. It compares old- and new-regime estimates, helps users examine selected deduction scenarios, and presents the results through an interactive dashboard. The project demonstrates a full-stack application built with Python, Flask, SQLite, HTML, CSS, and JavaScript.

> **Academic project notice:** TaxWise AI is an educational tax-planning demonstrator. Its configured tax rules are marked as demo or unverified and must not be treated as official tax calculations, legal advice, or a substitute for filing guidance from a qualified professional.

## Problem Statement

Taxpayers may find it difficult to compare tax regimes, understand the effect of deductions, and organize an estimate in a clear format. This project provides a single interface for entering salary and selected deductions, comparing illustrative regime results, and reviewing the assumptions behind those results.

## Project Objectives

- Build a responsive, polished tax-planning interface using standard web technologies.
- Implement an independent Python tax engine with configurable, year-specific rules.
- Compare illustrative old- and new-regime estimates and show a potential lower-tax option.
- Let users preview the impact of eligible deduction inputs.
- Persist saved calculations locally and make them available as history and PDF reports.
- Provide general tax education through a built-in advisor, with optional server-side AI integration.
- Communicate limitations and rule-verification status clearly.

## Key Features

- **Dashboard:** Summary cards, regime comparison, and interactive charts.
- **Tax calculator:** Salary income, financial-year selection, selected deduction inputs, validation, and an itemized regime comparison.
- **Deduction simulator:** Preview estimated tax changes without saving each preview to history.
- **AI tax advisor:** Built-in general guidance works without an API key; an optional OpenAI-compatible provider can be configured server-side.
- **Calculation history:** Saved calculations are stored in SQLite.
- **PDF reports:** Generate a downloadable report from a saved calculation.
- **Android PWA support:** Installable app manifest, branded icons, a root-scoped service worker, and an offline fallback page.
- **Eligibility and assumption notices:** Highlights supported assumptions and selected unsupported or user-verified inputs.
- **Health and rules endpoints:** Check application status and view the configured rules and their status.

## Technologies

| Area | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, JavaScript |
| Charts | Chart.js |
| Backend | Python 3, Flask |
| Tax calculation | Modular Python tax engine |
| Database | SQLite |
| PDF generation | ReportLab |
| Tests | Python `unittest` |

## Project Structure

```text
tax/
├── app.py                         # Flask application and HTTP routes
├── database.py                    # SQLite connection and persistence helpers
├── requirements.txt               # Python dependencies
├── README.md
├── .gitignore
├── tax_engine/
│   ├── __init__.py
│   ├── calculator.py              # Input validation and regime calculations
│   └── rules.py                   # Configurable rules and financial years
├── services/
│   ├── __init__.py
│   └── advisor.py                 # Built-in and optional AI advisor
├── templates/
│   └── index.html                 # Dashboard and application interface
├── static/
│   ├── css/style.css              # Responsive styling
│   ├── js/app.js                  # Frontend behavior and API requests
│   ├── manifest.json              # PWA name, display mode, colors, and icons
│   ├── service-worker.js          # Safe static-asset caching and offline fallback
│   ├── offline.html               # Network-unavailable page
│   └── icons/                     # 192×192 and 512×512 PWA icons
├── tests/
│   └── test_app.py                # Backend and route tests
├── instance/
│   └── taxwise.sqlite3            # Local SQLite database (created at runtime)
└── Project_Documentation/
    ├── Workflow.md
    ├── PRD.md
    └── Technical_Architecture.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- `pip`
- A modern web browser

### Windows PowerShell

Open PowerShell in the project root and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If the Python launcher `py` is unavailable, create the environment with:

```powershell
python -m venv .venv
```

## Run the Flask Application

With the virtual environment activated, start the development server:

```powershell
python app.py
```

Open <http://127.0.0.1:5000> in a browser. Calculation history is stored in `instance/taxwise.sqlite3`. The server is intended for local development and demonstration, not production deployment.

### Install as an Android PWA

Deploy or serve the application over HTTPS, then open its URL in Android Chrome and use the browser’s install option. The manifest and icons provide the install identity; the service worker caches local static assets and displays an offline page when navigation cannot reach the server. Tax calculations, advisor requests, history, and PDF reports still require a connection to the Flask application. Render deployments should use HTTPS and a Gunicorn start command such as `gunicorn app:app`.

### Optional AI Advisor Configuration

The advisor uses built-in general guidance when no provider is configured. To enable the optional OpenAI-compatible service, set `OPENAI_API_KEY` in the environment where Flask runs. Optional settings are `OPENAI_BASE_URL` and `OPENAI_MODEL`. Keep credentials out of source files and version control. When enabled, advisor questions and the current estimate may be sent to the configured provider; the tax engine itself remains independent of the AI model.

## API Overview

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | Render the dashboard |
| `POST` | `/api/calculate` | Calculate and save an estimate |
| `POST` | `/api/preview` | Calculate a preview without saving history |
| `POST` | `/api/advisor` | Request general advisor guidance |
| `GET` | `/api/history` | Retrieve saved calculations |
| `GET` | `/api/report/<id>` | Download a PDF for a saved calculation |
| `GET` | `/api/rules` | Retrieve configured rule information |
| `GET` | `/api/health` | Check application and database status |

## Run Tests

From the project root:

```powershell
python -m unittest discover -s tests -v
```

## Tax Calculation Limitations and Disclaimer

- Tax rules, including slabs, rebates, cess, surcharge, and deduction limits, are kept in `tax_engine/rules.py`. The configured FY 2025–26 rules are **demo rules pending official verification**. FY 2026–27 is explicitly an **unverified demo placeholder**. Results are not represented as official calculations.
- The calculator is scoped to a resident individual under 60 with salary income. It does not model every income type, tax credit, taxpayer status, or individual eligibility scenario.
- HRA eligibility is not independently calculated or validated. Users must verify their own eligibility and supporting records.
- 80D inputs use the configured non-senior self/family assumptions; parent premiums and senior-citizen limits are outside the model.
- Employer NPS contributions under 80CCD(2) are not modeled.
- Where both 80C and NPS 80CCD(1B) are claimed, users must confirm that the entered contributions are distinct. The application cannot verify supporting documents or independently detect a misdeclared overlap.
- Estimates and recommendations are for educational planning only. Verify current law and personal eligibility with official sources or a qualified tax professional before making financial decisions or filing a return.

## Project Documentation

- [Workflow](Project_Documentation/Workflow.md) — user journey and application workflow.
- [Product Requirements Document](Project_Documentation/PRD.md) — objectives, scope, and requirements.
- [Technical Architecture](Project_Documentation/Technical_Architecture.md) — modules, data flow, and technology architecture.
