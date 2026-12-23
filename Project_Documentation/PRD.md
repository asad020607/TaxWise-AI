# TaxWise AI — Product Requirements Document

## 1. Product overview

**Product:** TaxWise AI — Intelligent Tax Saving Assistant  
**Product type:** Responsive local-first web application  
**Primary users:** Individuals who want an educational estimate of Indian salary income tax and a comparison of the old and new regimes.

TaxWise AI combines a deterministic Python tax calculator with a web dashboard, deduction simulator, optional AI-powered guidance, SQLite calculation history, and PDF reports. The AI advisor is not used to compute tax.

### Problem statement

People comparing Indian tax regimes may need to gather income and deduction information, understand how assumptions affect an estimate, and retain a useful summary. A static table or one-off calculation can make it difficult to compare scenarios or understand what the estimate includes. TaxWise AI provides a guided interface for entering a limited salary-and-deduction profile, comparing two configured estimates, and reviewing the limitations alongside the results.

### Project objectives

- Let a user enter salary income and compare estimates for both tax regimes.
- Show an understandable breakdown, recommendation, and assumptions.
- Let users explore the impact of eligible 80C and NPS 80CCD(1B) amounts without saving every simulation.
- Provide cautious general tax guidance with or without an external AI API key.
- Save completed calculations locally and let users export a report.
- Clearly distinguish configured demo rules from verified tax rules.

## 2. Target users

- **Individual salary earners exploring an estimate:** Users who want an educational comparison for a resident individual under 60 using salary income and the deduction inputs supported by the application.
- **Students and instructors:** Users demonstrating a modular full-stack project involving a browser interface, REST-style Flask routes, a Python calculation module, persistence, and report generation.
- **Users learning about regime comparison:** People who want to see how selected inputs change the two estimates and ask for general explanations.

The product is not designed as a tax-return filing platform, a professional tax-preparation tool, a multi-user financial service, or a means of confirming an individual’s legal eligibility.

## 3. Scope and current product constraints

### In scope

- A dashboard with annual-income, lower-estimated-tax, potential-difference, and lower-estimate regime metrics, plus a Chart.js comparison.
- A salary-income calculator that accepts a configured financial year and supported-scope confirmation.
- Old- and new-regime estimates from an independent Python tax engine, with a detailed result summary and configured-rule status.
- Inputs for 80C, 80D, NPS 80CCD(1B), and a user-entered HRA exemption amount.
- Conditional confirmation that 80C and NPS 80CCD(1B) claims are distinct when both are non-zero.
- A slider-based 80C/NPS preview that uses the calculation engine without saving a history row.
- General advisor guidance that works without credentials, with an optional OpenAI-compatible provider.
- Locally persisted calculation history and downloadable PDF reports for saved calculations.
- An installable PWA manifest, Android icon assets, service-worker registration, static-asset caching, and an offline navigation fallback.
- Homepage, calculation, preview, advisor, history, rules, report, and health routes.
- Illustrative demo data, a reset of current browser state, and user-facing validation and error messages.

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

### FR-1: Dashboard and navigation

Display annual salary income, lower estimated tax, potential difference between regimes, recommended lower-tax estimate, and an interactive old/new comparison chart. Provide illustrative demo data and navigation to the calculator, simulator, advisor, and reports/history sections.

### FR-2: Tax calculation

Accept annual salary income, financial year, supported-scope confirmation, and eligible deduction amounts. Validate inputs in the browser and again on the server. Calculate both regimes using the Python tax engine. Display taxable income, base tax, rebate, surcharge, cess, total estimated tax, effective rate, assumptions, and configured-rule status. Persist successful calculations with a generated record ID.

### FR-3: Deduction checks

Apply configured limits for supported deductions. When both 80C and NPS 80CCD(1B) are entered, require confirmation that the claimed amounts are separate. Disclose that the app does not verify evidence.

### FR-4: Savings simulator

After a completed calculation, allow users to adjust supported 80C and NPS 80CCD(1B) values and preview the changed old-regime estimate and difference from the current baseline. Previews must use `/api/preview` and must not create calculation-history rows. Simulator values remain illustrative and do not establish eligibility.

### FR-5: AI tax advisor

Accept a tax-related question and optional estimate context. Without `OPENAI_API_KEY`, return built-in general guidance. When configured, call an OpenAI-compatible chat-completions provider server-side. Do not treat AI output as a tax calculation or verified rule.

### FR-6: Reports and history

Load persisted calculations from SQLite and show their financial year, income, lower estimated tax, and creation date. Generate a downloadable PDF for an existing calculation with income, deduction entries, standard deductions, taxable-income and estimated-tax comparison, potential difference, planning topics, tax-rule status, and disclaimers.

### FR-7: Health and rules status

Expose health and configured-rules endpoints. Identify the selected financial year and mark unverified/demo rates in responses and user-facing reports.

### FR-8: Reset

Clear the current browser form/results while retaining saved calculation history.

### FR-9: PWA installation and offline fallback

Provide a valid web-app manifest, app icons, HTTPS-compatible service-worker registration, and a fallback page for navigation while offline. Cache only local static resources; calculation, advisor, history, and report APIs remain network-dependent and are not cached.

## 5. Non-functional requirements

- **Accuracy and transparency:** Tax is computed deterministically; rules and unsupported scenarios are visible. Never present unverified tables as official.
- **Privacy:** History is stored in the local SQLite database. Questions and estimate context leave the app only when the optional provider is configured.
- **Secret handling:** Provider credentials are read from server environment variables and must not be stored in frontend code or committed files.
- **Usability:** Responsive desktop/mobile layout, clear validation messages, loading states, and a distinct informational note versus blocking validation.
- **Maintainability:** Tax rules, calculation logic, persistence, advisor, API routes, and presentation remain separated into modules.
- **Reliability:** Invalid requests return explicit errors; simulator previews do not mutate history; report requests for unknown calculation IDs return not found.
- **Performance:** Typical calculations and local database queries should complete interactively without external AI calls.
- **Accessibility:** Use semantic forms, labels, keyboard-operable controls, and visible result/error states.
- **Progressive enhancement:** PWA installation and cached static assets must not replace or interfere with the existing Flask application or its API-backed features.

### Deployment boundary

The current product is a local development and academic demonstration application. It has no account system, authentication, user-specific authorization, production deployment configuration, or multi-user data separation. The local database is shared by the running application instance. Deploying it publicly would require a separate security, privacy, operational, and tax-compliance review.

## 6. Features, limitations, and out-of-scope items

The implemented features are the dashboard, supported salary calculator, configured regime comparison, selected deduction inputs, non-overlap confirmation, preview simulator, built-in/optional advisor, SQLite history, PDF export, rules and health endpoints, demo data, and browser reset behavior.

The calculator does not support age-specific old-regime slabs for senior citizens, non-salary income, capital gains, special-rate income, tax credits, employer NPS under 80CCD(2), parent-premium or senior-citizen 80D limits, or automatic HRA eligibility computation. It cannot verify documentation or determine whether the user qualifies for a deduction. Tax rules are not fetched or automatically verified from official sources.

The following are not currently implemented: tax-return filing or submission, user accounts, cloud synchronization, document upload or verification, automated rule updates, and AI-based tax calculation. These are outside the current product scope and must not be presented as existing functionality.

## 7. Success criteria

- A supported valid input produces both regime estimates and a lower-estimate comparison.
- Invalid inputs and missing required confirmations do not produce success-shaped results.
- Changing supported simulator deductions changes the preview without adding history.
- Advisor fallback works without credentials.
- A saved calculation can be retrieved from history and exported as a PDF.
- Unsupported tax rules and scenarios remain clearly disclosed.

## 8. Future considerations (not currently implemented)

Officially verifying and maintaining rule tables; age-specific slab handling; eligible employer NPS treatment; additional 80D categories; and detailed HRA eligibility calculations.
