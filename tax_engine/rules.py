"""Configurable tax rules. Demo status is intentional until source verification."""

RULES = {
    "FY 2025-26": {
        "status": "Configurable demo rules — official rate verification pending",
        "assessment_year": "AY 2026-27",
        "source": "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
        "source_note": "Official portal page confirms AY 2026-27 guidance, but does not publish the slab table here.",
        "new_regime": {
            "slabs": [[400000, 0], [800000, 0.05], [1200000, 0.10], [1600000, 0.15],
                      [2000000, 0.20], [2400000, 0.25], [None, 0.30]],
            "rebate_limit": 1200000, "rebate_max": 60000, "rebate_marginal_relief": True,
            "standard_deduction": 75000, "surcharge_cap": 0.25,
        },
        "old_regime": {
            "slabs": [[250000, 0], [500000, 0.05], [1000000, 0.20], [None, 0.30]],
            "rebate_limit": 500000, "rebate_max": 12500,
            "standard_deduction": 50000, "surcharge_cap": 0.37,
        },
        "surcharge": [[5000000, 0.10], [10000000, 0.15], [20000000, 0.25], [50000000, 0.37], [None, 0.37]],
        "cess": 0.04,
        "deduction_limits": {"80C": 150000, "80D": 25000, "80CCD(1B)": 50000},
    },
    "FY 2026-27": {
        "status": "UNVERIFIED DEMO PLACEHOLDER — copied from FY 2025-26; official rate verification pending",
        "assessment_year": "AY 2027-28",
        "source": "https://www.incometax.gov.in/",
        "source_note": "Rates are placeholders copied from the preceding configured demo year; verify before relying on them.",
        "new_regime": {
            "slabs": [[400000, 0], [800000, 0.05], [1200000, 0.10], [1600000, 0.15],
                      [2000000, 0.20], [2400000, 0.25], [None, 0.30]],
            "rebate_limit": 1200000, "rebate_max": 60000, "rebate_marginal_relief": True,
            "standard_deduction": 75000, "surcharge_cap": 0.25,
        },
        "old_regime": {
            "slabs": [[250000, 0], [500000, 0.05], [1000000, 0.20], [None, 0.30]],
            "rebate_limit": 500000, "rebate_max": 12500,
            "standard_deduction": 50000, "surcharge_cap": 0.37,
        },
        "surcharge": [[5000000, 0.10], [10000000, 0.15], [20000000, 0.25], [50000000, 0.37], [None, 0.37]],
        "cess": 0.04,
        "deduction_limits": {"80C": 150000, "80D": 25000, "80CCD(1B)": 50000},
    },
}


def supported_years():
    return list(RULES)


def get_rules(financial_year):
    if financial_year not in RULES:
        raise ValueError("Select one of the supported financial years.")
    return {"financial_year": financial_year, **RULES[financial_year]}
