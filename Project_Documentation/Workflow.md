# TaxWise AI — User Workflow

## Purpose

TaxWise AI is a local-first Indian salary-tax planning demo. It guides a user through an estimate, regime comparison, deduction simulation, general tax guidance, calculation history, and PDF export.

## Primary user journey

1. **Open the dashboard.** The home page presents income, estimated tax, a regime comparison chart, potential difference, and an introductory snapshot. A demo-data action fills an illustrative case.
2. **Enter income and scope confirmations.** In Tax Calculator, enter annual salary income and select a financial year. The current calculator requires confirmation that the taxpayer is a resident individual under 60; senior and very-senior old-regime slab schedules are not supported.
3. **Enter eligible amounts, if applicable.**
   - 80C: enter the eligible amount, up to the configured cap.
   - 80D: the configured input covers the non-senior self/family assumption only; parent premiums and senior-citizen limits are not modelled.
   - NPS 80CCD(1B): enter an eligible self-contribution.
   - HRA: enter an independently assessed exemption. The app does not calculate the legal HRA exemption.
   - If both 80C and NPS 80CCD(1B) are entered, confirm that they are separate eligible contributions and that the same payment is not claimed twice. This is a user confirmation; the app cannot inspect documents.
4. **Calculate.** The browser validates required inputs and posts them to `/api/calculate`. The Python tax engine calculates old- and new-regime estimates independently of the AI advisor. The results show taxable income, tax components, the lower estimate, assumptions, and the difference between estimates. Rules are labelled demo/unverified.
5. **Review and save.** Successful calculations are stored in the local SQLite database. The dashboard and history list update to show the saved estimate.
6. **Simulate deduction changes.** Move the 80C or NPS 80CCD(1B) slider. The browser posts a preview to `/api/preview`; it uses the same calculation engine but does not add a history record.
7. **Ask the advisor.** Submit a tax question in the advisor panel or choose a suggested prompt. Without an API key, built-in general guidance is returned. If an OpenAI-compatible provider is configured, the question and estimate context are sent to it.
8. **Download a report.** Choose the report action for a saved calculation. `/api/report/<id>` builds a PDF containing the income, deductions, regime estimates, recommendation, and important assumptions.
9. **Return to history or reset.** Refresh history to reload saved calculations. Reset clears the current form/results but deliberately retains saved history.

## Validation and feedback

- The eligibility text under the deduction fields is an informational planning note; it does not block calculation.
- The under-60 confirmation is required for the currently supported comparison.
- Separate-contribution confirmation is required only when both 80C and 80CCD(1B) amounts are non-zero.
- Invalid income, unsupported years, deduction-cap violations, and missing confirmations produce an error instead of a tax result.
- PDF creation requires the optional `reportlab` dependency installed from `requirements.txt`.

## Tax-rule notice

FY 2025–26 is configured as demo rules pending official rate verification. FY 2026–27 is explicitly an unverified placeholder copied from the preceding configured year. Estimates are educational only and should not be used as official filing calculations.
