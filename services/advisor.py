import json
import os
import urllib.error
import urllib.request


def answer_question(question, calculation=None):
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        return _ask_model(api_key, question, calculation)
    return {"answer": _general_guidance(question, calculation), "source": "Built-in general guidance"}


def _ask_model(api_key, question, calculation):
    endpoint = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
    context = json.dumps(calculation or {}, ensure_ascii=True)[:5000]
    request_body = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a cautious Indian tax education assistant. Provide general guidance, "
                    "not tax/legal advice. Rules in provided calculations may be demo and unverified. "
                    "Never claim eligibility is verified; ask the user to confirm with an official source "
                    "or qualified tax professional. Do not invent current law."
                ),
            },
            {"role": "user", "content": f"Calculation context: {context}\n\nQuestion: {question}"},
        ],
        "temperature": 0.2,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(request_body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=18) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError("AI provider request failed.") from exc
    choices = data.get("choices") or []
    if not choices or not choices[0].get("message", {}).get("content"):
        raise RuntimeError("AI provider returned an empty answer.")
    return {"answer": choices[0]["message"]["content"], "source": "Optional AI provider"}


def _general_guidance(question, calculation):
    q = question.lower()
    if calculation:
        recommendation = calculation.get("recommended_regime", "not available")
        savings = calculation.get("potential_savings", 0)
        current = (
            f"Your current estimate favors the {recommendation} regime, with an estimated "
            f"difference of ₹{savings:,.0f}. "
        )
    else:
        current = "Run a calculation to get guidance tailored to your estimate. "

    if "80c" in q or "deduction" in q or "save" in q:
        advice = (
            "For planning, check whether you actually qualify for deductions such as eligible "
            "80C investments, health-insurance premiums under 80D, or eligible NPS contributions. "
            "These usually apply only under the old-regime assumptions represented here. "
            "Check documentation, caps and current official rules before making a payment."
        )
    elif "regime" in q:
        advice = (
            "Compare both regimes using eligible, documented deductions—not just the headline slab rates. "
            "This estimate assumes salary-only income and does not model capital gains or other special cases."
        )
    else:
        advice = (
            "I can offer general tax-planning education, but I cannot verify your personal eligibility or "
            "provide filing advice. Check the latest Income Tax Department guidance or consult a qualified "
            "tax professional for a decision."
        )
    return current + advice
