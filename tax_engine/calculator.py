import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from tax_engine.rules import get_rules


DEDUCTION_FIELDS = {
    "80C": "deduction_80c",
    "80D": "deduction_80d",
    "80CCD(1B)": "deduction_nps",
    "HRA exemption": "hra_exemption",
}


def _number(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a valid amount.")
    try:
        amount = Decimal(str(value or 0))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{label} must be a valid amount.")
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{label} must be zero or a positive amount.")
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _round_taxable_income(income):
    return int(
        (Decimal(income) / Decimal(10)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        * 10
    )


def _round_tax(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _slab_tax(income, slabs):
    tax = Decimal(0)
    lower = 0
    for upper, rate in slabs:
        taxable_band = income - lower if upper is None else min(income, upper) - lower
        if taxable_band > 0:
            tax += Decimal(taxable_band) * Decimal(str(rate))
        if upper is None or income <= upper:
            break
        lower = upper
    return tax


def _surcharge_rate(income, tiers, cap):
    active_rate = 0
    for limit, tier_rate in tiers:
        if limit is None:
            return min(tier_rate, cap)
        if income <= limit:
            return min(active_rate, cap)
        active_rate = tier_rate
    return min(active_rate, cap)


def _tax_at_income(taxable_income, regime, rules):
    income = max(0, taxable_income)
    base_tax = _slab_tax(income, regime["slabs"])
    rebate_max = Decimal(regime["rebate_max"])
    if income <= regime["rebate_limit"]:
        rebate = min(base_tax, rebate_max)
    elif regime.get("rebate_marginal_relief"):
        maximum_tax_including_cess = Decimal(income - regime["rebate_limit"])
        cess_rate = Decimal(str(rules["cess"]))
        maximum_tax_before_cess = maximum_tax_including_cess / (1 + cess_rate)
        rebate = max(0, base_tax - maximum_tax_before_cess)
    else:
        rebate = Decimal(0)
    tax_after_rebate = max(Decimal(0), base_tax - rebate)
    rate = Decimal(str(_surcharge_rate(income, rules["surcharge"], regime["surcharge_cap"])))
    surcharge = tax_after_rebate * rate

    # Marginal relief prevents tax plus surcharge from increasing by more than
    # the income above a surcharge threshold.
    surcharge_thresholds = [
        threshold for threshold, _ in rules["surcharge"]
        if threshold is not None and income > threshold
    ]
    if surcharge_thresholds:
        threshold = max(surcharge_thresholds)
        base_at_threshold = _slab_tax(threshold, regime["slabs"])
        rebate_at_threshold = (
            min(base_at_threshold, rebate_max)
            if threshold <= regime["rebate_limit"] else 0
        )
        threshold_tax = max(Decimal(0), base_at_threshold - rebate_at_threshold)
        threshold_rate = Decimal(str(_surcharge_rate(
            threshold, rules["surcharge"], regime["surcharge_cap"]
        )))
        threshold_total = threshold_tax + threshold_tax * threshold_rate
        surcharge = min(
            surcharge,
            max(Decimal(0), threshold_total + income - threshold - tax_after_rebate),
        )

    pre_cess = tax_after_rebate + surcharge
    cess = pre_cess * Decimal(str(rules["cess"]))
    total_tax = _round_tax(pre_cess + cess)
    return {
        "base_tax": _round_tax(base_tax),
        "rebate": _round_tax(rebate),
        "surcharge": _round_tax(surcharge),
        "cess": _round_tax(cess),
        "total_tax": total_tax,
        "effective_rate": float(
            (Decimal(total_tax) / Decimal(income) * 100).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        ) if income else 0,
    }


def _regime_result(gross_income, deductions, regime_name, regime, rules):
    allowed = deductions if regime_name == "old_regime" else {}
    eligible_deductions = sum(allowed.values())
    standard_deduction = min(gross_income, regime["standard_deduction"])
    taxable_income = _round_taxable_income(
        max(0, gross_income - standard_deduction - eligible_deductions)
    )
    tax = _tax_at_income(taxable_income, regime, rules)
    return {
        "taxable_income": taxable_income,
        "standard_deduction": standard_deduction,
        "eligible_deductions": eligible_deductions,
        "deductions_applied": allowed,
        **tax,
    }


def calculate_tax(payload):
    payload = payload or {}
    financial_year = str(payload.get("financial_year", "FY 2025-26"))
    ruleset = get_rules(financial_year)
    if payload.get("under_60") is not True:
        raise ValueError(
            "This estimate supports only resident individuals under 60. Confirm the taxpayer is under 60 to continue."
        )
    gross_income = _number(payload.get("annual_income"), "Annual income")
    if gross_income <= 0 or gross_income > 1000000000:
        raise ValueError("Annual salary income must be greater than ₹0 and no more than ₹100 crore.")
    raw_deductions = payload.get("deductions") or {}
    if not isinstance(raw_deductions, dict):
        raise ValueError("Deductions must be provided as an object.")
    deductions = {}
    for label, field in DEDUCTION_FIELDS.items():
        amount = _number(raw_deductions.get(field), label)
        if label in ruleset["deduction_limits"] and amount > ruleset["deduction_limits"][label]:
            raise ValueError(f"{label} exceeds the configured maximum of ₹{ruleset['deduction_limits'][label]:,}.")
        if label == "HRA exemption" and amount > gross_income:
            raise ValueError("HRA exemption cannot exceed annual salary income.")
        deductions[label] = amount
    if (
        deductions["80C"] > 0
        and deductions["80CCD(1B)"] > 0
        and payload.get("nps_contributions_distinct") is not True
    ):
        raise ValueError(
            "Confirm that the 80C amount excludes the same NPS contribution claimed under 80CCD(1B)."
        )

    old = _regime_result(gross_income, deductions, "old_regime", ruleset["old_regime"], ruleset)
    new = _regime_result(gross_income, deductions, "new_regime", ruleset["new_regime"], ruleset)
    difference = abs(old["total_tax"] - new["total_tax"])
    return {
        "financial_year": financial_year,
        "assessment_year": ruleset["assessment_year"],
        "annual_income": gross_income,
        "deductions": deductions,
        "old_regime": old,
        "new_regime": new,
        "recommended_regime": "old" if old["total_tax"] < new["total_tax"] else "new",
        "potential_savings": difference,
        "rules": {
            "status": ruleset["status"],
            "source": ruleset["source"],
            "source_note": ruleset["source_note"],
        },
        "disclaimer": (
            "Estimate only. Assumes a resident individual under 60 with salary income and no "
            "special-rate income, capital gains, other income, or tax credits. Does not include "
            "eligible employer NPS contributions under 80CCD(2). HRA eligibility is not calculated, "
            "and the 80D input is limited to the configured non-senior self/family assumption. "
            "Verify rules and personal eligibility before filing."
        ),
        "deductions_json": json.dumps(deductions),
        "result_json": "",
    }
