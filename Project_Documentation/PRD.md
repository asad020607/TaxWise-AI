# TaxWise AI — Product Requirements Document

## 1. Product summary

**Product:** TaxWise AI — Intelligent Tax Saving Assistant  
**Product type:** Responsive local-first web application  
**Primary users:** Individuals who want an educational estimate of Indian salary income tax and a comparison of the old and new regimes.

TaxWise AI combines a deterministic Python tax calculator with a web dashboard, deduction simulator, optional AI-powered guidance, SQLite calculation history, and PDF reports. The AI advisor is not used to compute tax.

## 2. Objectives

- Let a user enter salary income and compare estimates for both tax regimes.
- Show an understandable breakdown, recommendation, and assumptions.
- Let users explore the impact of eligible 80C and NPS 80CCD(1B) amounts without saving every simulation.
- Provide cautious general tax guidance with or without an external AI API key.
- Save completed calculations locally and let users export a report.
- Clearly distinguish configured demo rules from verified tax rules.

## 3. Scope and current product constraints

### In scope

- Dashboard with estimate metrics and a Chart.js regime comparison.
- Salary-income tax calculator and validation.
- Old- and new-regime estimate comparison.
- 80C, 80D, NPS 80CCD(1B), and user-entered HRA exemption fields.
- 80C/NPS non-overlap confirmation when both amounts are entered.
- 80C/NPS deduction simulator preview.
- General tax advisor with deterministic fallback and optional OpenAI-compatible provider.
- SQLite calculation history and downloadable PDF report.
- Health and configured-rules endpoints.

### Explicit limitations

- The calculator requires confirmation that the taxpayer is a resident individual under 60. Senior and very-senior old-regime slab schedules are unsupported.
- It assumes salary income only. Capital gains, other income, special-rate income, credits, and other personal tax details are not modelled.
- The configured 80D amount is limited to the non-senior self/family assumption; parent premiums and senior-citizen limits are not covered.
- HRA eligibility is user-entered and not calculated or checked against rent, salary, or city conditions.
- Employer NPS contributions under 80CCD(2) are not modelled.
- The app cannot verify documents or automatically detect whether the user has entered the same payment in two deduction fields.
- FY 2025–26 rate tables are labelled demo rules pending official verification. FY 2026–27 is an unverified placeholder copied from FY 2025–26.
- The product is an educational demo, not tax, legal, investment, or filing advice.

## 4. Functional requirements

### FR-1: Dashboard

Display annual salary income, lower estimated tax, potential difference between regimes, recommended lower-tax estimate, and an interactive old/new comparison chart. Provide illustrative demo data.

### FR-2: Tax calculation

Accept annual salary income, financial year, supported-scope confirmation, and eligible deduction amounts. Validate inputs and calculate both regimes using the Python tax engine. Display taxable income, tax components, assumptions, and configured rule status. Persist successful calculations.

### FR-3: Deduction checks

Apply configured limits for supported deductions. When both 80C and NPS 80CCD(1B) are entered, require confirmation that the claimed amounts are separate. Disclose that the app does not verify evidence.

### FR-4: Savings simulator

Allow users to adjust supported 80C and NPS 80CCD(1B) values and preview the changed old-regime estimate. Previews must use `/api/preview` and must not create calculation-history rows.

### FR-5: AI tax advisor

Accept a tax-related question and optional estimate context. Without `OPENAI_API_KEY`, return built-in general guidance. When configured, call an OpenAI-compatible chat-completions provider server-side. Do not treat AI output as a tax calculation or verified rule.

### FR-6: Reports and history

List persisted calculations from SQLite. Generate a downloadable PDF for an existing calculation with income, deductions, regime comparison, recommendations, tax-rule status, and disclaimers.

### FR-7: Health and rules status

Expose health and configured-rules endpoints. Identify the selected financial year and mark unverified/demo rates in responses and user-facing reports.

### FR-8: Reset

Clear the current browser form/results while retaining saved calculation history.

## 5. Non-functional requirements

- **Accuracy and transparency:** Tax is computed deterministically; rules and unsupported scenarios are visible. Never present unverified tables as official.
- **Privacy:** History is stored in the local SQLite database. Questions and estimate context leave the app only when the optional provider is configured.
- **Secret handling:** Provider credentials are read from server environment variables and must not be stored in frontend code or committed files.
- **Usability:** Responsive desktop/mobile layout, clear validation messages, loading states, and a distinct informational note versus blocking validation.
- **Maintainability:** Tax rules, calculation logic, persistence, advisor, API routes, and presentation remain separated into modules.
- **Reliability:** Invalid requests return explicit errors; simulator previews do not mutate history; report requests for unknown calculation IDs return not found.
- **Performance:** Typical calculations and local database queries should complete interactively without external AI calls.
- **Accessibility:** Use semantic forms, labels, keyboard-operable controls, and visible result/error states.

## 6. Success criteria

- A supported valid input produces both regime estimates and a lower-estimate comparison.
- Invalid inputs and missing required confirmations do not produce success-shaped results.
- Changing supported simulator deductions changes the preview without adding history.
- Advisor fallback works without credentials.
- A saved calculation can be retrieved from history and exported as a PDF.
- Unsupported tax rules and scenarios remain clearly disclosed.

## 7. Future considerations (not currently implemented)

Officially verifying and maintaining rule tables; age-specific slab handling; eligible employer NPS treatment; additional 80D categories; and detailed HRA eligibility calculations.
