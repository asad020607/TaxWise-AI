# TaxWise AI — User Workflow

## Purpose

TaxWise AI is a local-first Indian salary-tax planning demo. It guides a user through an estimate, regime comparison, deduction simulation, general tax guidance, calculation history, and PDF export.

## Step-by-step user journey

### 1. Start the application

The user installs the dependencies and starts the local Flask development server with `python app.py`, then opens `http://127.0.0.1:5000`. Flask renders the dashboard from `templates/index.html`; the browser loads the CSS and JavaScript from `static/`. The page requests saved calculations so the history panel can be populated.

### 2. Explore the dashboard

The Overview section shows the product’s estimate state: annual income, the lower estimated tax, the absolute difference between the two regime estimates, and the lower-estimate regime. Before a calculation, placeholder text and an empty chart are shown. The user can select **Explore with demo data** to load the illustrative input values used by the interface and submit them as a calculation.

### 3. Enter income, financial year, and deductions

In the Tax Calculator section, the user enters annual salary income, selects one of the configured financial years, and confirms that the taxpayer is a resident individual under 60. The confirmation reflects the supported calculation scope; it is not an age-selection control.

The user may enter the following amounts:

| Input | How the application uses it |
| --- | --- |
| 80C | Old-regime deduction, subject to the limit in the selected configured rules |
| 80D | Old-regime deduction under the configured non-senior self/family assumption |
| NPS 80CCD(1B) | Old-regime self-contribution deduction, subject to the configured limit |
| HRA exemption | User-entered old-regime amount; the application does not calculate or validate HRA eligibility |

The new-regime estimate uses its configured standard deduction and does not apply the entered deduction fields. The eligibility note beside the form is informational; it does not prevent submission. Employer contributions under 80CCD(2) are not included.

### 4. Validate and calculate

When the user selects **Calculate my tax**, the browser constructs a JSON payload and sends it to `POST /api/calculate`. Client-side checks provide immediate feedback for missing income and required confirmations. The server independently validates the request, including positive salary income, supported financial year, numeric non-negative deduction amounts, configured deduction caps, and the HRA amount not exceeding salary income.

The user must confirm the under-60 supported scope. If both 80C and NPS 80CCD(1B) amounts are greater than zero, the user must also confirm that the contributions are distinct. This is an attestation only; the application cannot inspect receipts or independently detect a duplicated payment. Invalid input returns an error message rather than a result.

The Python tax engine calculates both regime estimates without calling the advisor. A successful calculation is stored in SQLite and returned to the browser with a calculation ID. The response includes the selected financial year, configured-rule status, the two regime breakdowns, the lower-estimate regime, the absolute estimated difference, and a disclaimer.

### 5. Review the comparison

After a successful response, the dashboard updates its summary cards and Chart.js comparison. The detailed result section shows each regime’s taxable income, effective rate, total estimated tax, and breakdown values for base tax, rebate, surcharge, and cess. It also labels the selected year and demo/unverified status. The lower estimate is a comparison of the configured estimates, not a verified tax recommendation.

The saved result appears in Reports & History. History entries show the financial year, salary income, lower estimated tax, and creation date. Refreshing the section reloads records from the backend.

### 6. Use the tax-saving simulator

After a calculation exists, the user can adjust the 80C and NPS 80CCD(1B) sliders. The interface sends a debounced request to `POST /api/preview`, using the same tax engine and current calculation context with the slider amounts substituted. It displays the resulting old-regime estimate and its difference from the saved calculation’s old-regime estimate.

Preview requests do not create SQLite history entries. The simulator covers only the two slider-controlled amounts; it does not model every possible deduction or establish that a hypothetical contribution is eligible. If both amounts are positive, the same separate-contribution confirmation is required.

### 7. Ask the AI Tax Advisor

The user enters a question (up to 1,200 characters) or selects a suggested prompt, then submits it to `POST /api/advisor`. With no `OPENAI_API_KEY`, the service returns built-in general educational guidance. If an OpenAI-compatible provider is configured on the server, the service sends the question and available calculation context to that provider and returns its response. Provider errors are surfaced to the user.

The advisor is separate from the tax engine: it does not calculate or verify tax rules. Guidance is general, does not verify personal eligibility, and should be checked against current official information or a qualified professional. When an external provider is enabled, the submitted question and estimate context leave the local application.

### 8. Download a PDF report

The user selects the PDF action for a saved calculation. The browser requests `GET /api/report/<id>`. Flask retrieves the saved calculation and uses ReportLab to build a PDF in memory. The report includes the financial year and generation date, salary income, entered deductions, standard deductions, taxable income by regime, estimated tax by regime, potential difference, lower-estimate regime, planning topics, rule status, and disclaimer. The response is served as an attachment.

PDF generation requires ReportLab, which is listed in `requirements.txt`. A request for an unknown calculation ID returns a not-found response.

### 9. Reset the current workspace

The reset control clears the current form, result cards, chart, and simulator state in the browser. It does not delete saved SQLite history. Existing reports remain available through the history panel.

### Install and offline behavior

When deployed over HTTPS, the application can be installed from a supported Android browser using its web-app manifest and 192×192/512×512 icons. The root-scoped service worker caches local static assets and the standalone offline fallback page. On a network failure during page navigation, the user sees that fallback with a prompt to reconnect. Tax calculations, saved history, advisor requests, and PDF reports still require the Flask server; those API responses are deliberately not cached.

## Validation and feedback

- The eligibility text under the deduction fields is an informational planning note; it does not block calculation.
- The under-60 confirmation is required for the currently supported comparison.
- Separate-contribution confirmation is required only when both 80C and 80CCD(1B) amounts are non-zero.
- Invalid income, unsupported years, deduction-cap violations, and missing confirmations produce an error instead of a tax result.
- The backend repeats validation even when the browser has already performed client-side checks.
- Successful calculations persist; simulator previews do not. Resetting the interface preserves saved records.
- PDF creation requires the optional `reportlab` dependency installed from `requirements.txt`.

## Tax-rule notice

FY 2025–26 is configured as demo rules pending official rate verification. FY 2026–27 is explicitly an unverified placeholder copied from the preceding configured year. Estimates are educational only and should not be used as official filing calculations.
