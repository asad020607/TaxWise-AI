# TaxWise AI — Intelligent Tax Saving Assistant

TaxWise AI is a local-first Indian salary-tax planning demo built with Flask, SQLite, HTML/CSS/JavaScript and Chart.js. It compares old- and new-regime estimates, saves calculation history, creates PDF reports and offers a cautious built-in advisor that works without an API key.

## Important tax-rules notice

Tax slabs, rebates, cess, surcharge and deduction limits are isolated in `tax_engine/rules.py`. The configured years are intentionally marked **configurable demo rules — official rate verification pending**. The official Income Tax Department page linked by the app provides AY 2026–27 taxpayer guidance but does not publish the rate tables used here; the rates are therefore not presented as verified official calculations. FY 2026–27 values are explicitly placeholders. Confirm current legislation, notifications and individual eligibility with the Income Tax Department or a qualified tax professional before relying on an estimate or filing a return.

The calculator independently computes tax and requires confirmation that the taxpayer is a resident individual under 60; senior and very-senior old-regime slab schedules are not supported. It assumes salary income only and does not account for capital gains, other income, special-rate income, tax credits, or the user's full eligibility profile. The Section 80D input is capped at the configured non-senior self/family amount and excludes parent premiums and senior-citizen limits. HRA is an amount the user must independently assess; the app does not calculate or validate it against rent, salary or city-specific rules. Eligible employer NPS contributions under 80CCD(2) are not modeled and may change the new-regime estimate.

The app rounds computed total income to the nearest ₹10 and final tax payable to the nearest rupee. When both 80C and NPS 80CCD(1B) amounts are entered, the user must confirm they are separate eligible contributions; the app cannot inspect supporting documents and cannot independently detect a misdeclared overlap. Enter only the amount not claimed again under 80C in the 80CCD(1B) field.

## Run locally

From the project directory, create and activate a virtual environment, install dependencies, and start Flask:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. On systems where `py` is unavailable, use `python -m venv .venv` for the first command.

Calculation history is written to `instance/taxwise.sqlite3`. Reset on-screen estimate state with the reset button; saved calculation history is intentionally retained.

## Optional AI provider

Without any environment variables, the advisor uses built-in general educational guidance. To opt in to an OpenAI-compatible chat-completions API, set `OPENAI_API_KEY` in your local shell. Optional settings are `OPENAI_BASE_URL` and `OPENAI_MODEL` (defaults to the standard OpenAI chat-completions URL and `gpt-4o-mini`). Do not put credentials in source files or commit them. When configured, advisor questions and the current estimate are sent to that provider; otherwise the application makes no AI-provider request. Provider failures are reported in the interface.

## Routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Application dashboard |
| POST | `/api/calculate` | Calculate and save a tax estimate |
| POST | `/api/preview` | Calculate without saving (used by the simulator) |
| POST | `/api/advisor` | Ask the built-in or optional AI advisor |
| GET | `/api/history` | Read saved calculation history |
| GET | `/api/report/<id>` | Download a PDF for a saved calculation |
| GET | `/api/rules?financial_year=FY%202025-26` | Read the configured rules and their status |
| GET | `/api/health` | Health check |

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests cover slab calculations, rebate and surcharge marginal relief, deduction validation, the calculation/history/PDF routes, simulator preview behavior, advisor fallback, health check, and input errors.
