import os
import json
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request, send_file, send_from_directory
from io import BytesIO

from database import get_calculation, get_db, init_db, list_calculations
from services.advisor import answer_question
from tax_engine.calculator import calculate_tax
from tax_engine.rules import get_rules, supported_years


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "local-development-key"),
        DATABASE=os.path.join(app.instance_path, "taxwise.sqlite3"),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    init_db(app)

    @app.get("/")
    def home():
        return render_template("index.html", years=supported_years())

    @app.get("/service-worker.js")
    def service_worker():
        response = send_from_directory(
            app.static_folder, "service-worker.js", mimetype="application/javascript"
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.post("/api/calculate")
    def calculate():
        payload = request.get_json(silent=True) or {}
        try:
            result = calculate_tax(payload)
        except (TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

        result["created_at"] = datetime.now(timezone.utc).isoformat()
        stored_result = {
            key: value for key, value in result.items()
            if key not in {"deductions_json", "result_json"}
        }
        db = get_db()
        cursor = db.execute(
            """INSERT INTO calculations
               (financial_year, annual_income, deductions_json, result_json, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                result["financial_year"],
                result["annual_income"],
                result["deductions_json"],
                json.dumps(stored_result),
                result["created_at"],
            ),
        )
        db.commit()
        result["id"] = cursor.lastrowid
        result.pop("deductions_json", None)
        result.pop("result_json", None)
        return jsonify(result)

    @app.post("/api/preview")
    def preview():
        payload = request.get_json(silent=True) or {}
        try:
            result = calculate_tax(payload)
        except (TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        result.pop("deductions_json", None)
        result.pop("result_json", None)
        return jsonify(result)

    @app.post("/api/advisor")
    def advisor():
        payload = request.get_json(silent=True) or {}
        question = str(payload.get("question", "")).strip()
        if not question or len(question) > 1200:
            return jsonify({"error": "Enter a question of 1–1,200 characters."}), 400
        try:
            response = answer_question(question, payload.get("calculation"))
        except Exception:
            app.logger.exception("AI advisor provider request failed")
            return jsonify({"error": "The AI provider could not be reached. Please try again."}), 502
        return jsonify(response)

    @app.get("/api/history")
    def history():
        try:
            limit = min(max(int(request.args.get("limit", 20)), 1), 100)
        except ValueError:
            return jsonify({"error": "History limit must be a number."}), 400
        return jsonify({"items": list_calculations(limit)})

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "database": "connected", "tax_years": supported_years()})

    @app.get("/api/rules")
    def rules():
        year = request.args.get("financial_year", supported_years()[0])
        try:
            return jsonify(get_rules(year))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.get("/api/report/<int:calculation_id>")
    def report(calculation_id):
        record = get_calculation(calculation_id)
        if record is None:
            return jsonify({"error": "Calculation not found."}), 404
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        except ImportError:
            return jsonify({"error": "PDF support is unavailable. Install the project requirements."}), 503

        result = record["result"]
        ruleset = result["rules"]
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
            topMargin=20 * mm, bottomMargin=20 * mm,
        )
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="Muted", parent=styles["Normal"], textColor=colors.HexColor("#63718a")))
        story = [
            Paragraph("TaxWise AI", styles["Title"]),
            Paragraph("Personal tax estimate · India", styles["Heading2"]),
            Paragraph(
                f"Financial year {record['financial_year']} · Generated {record['created_at'][:10]}",
                styles["Muted"],
            ),
            Spacer(1, 8 * mm),
            Paragraph("Income & deductions", styles["Heading2"]),
        ]
        rows = [["Item", "Amount"]]
        rows.append(["Annual salary income", _inr(record["annual_income"])])
        for label, amount in result["deductions"].items():
            rows.append([label, _inr(amount)])
        rows.extend([
            ["Old regime standard deduction", _inr(result["old_regime"]["standard_deduction"])],
            ["New regime standard deduction", _inr(result["new_regime"]["standard_deduction"])],
            ["Old regime taxable income", _inr(result["old_regime"]["taxable_income"])],
            ["New regime taxable income", _inr(result["new_regime"]["taxable_income"])],
            ["Estimated tax — old regime", _inr(result["old_regime"]["total_tax"])],
            ["Estimated tax — new regime", _inr(result["new_regime"]["total_tax"])],
            ["Potential estimated savings", _inr(result["potential_savings"])],
        ])
        table = Table(rows, colWidths=[105 * mm, 55 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17264b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f5fa")]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#dce2ed")),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.extend([table, Spacer(1, 8 * mm), Paragraph("Regime comparison", styles["Heading2"])])
        story.append(Paragraph(
            f"Based on the information entered, the {result['recommended_regime']} regime has the lower estimated tax. "
            f"Estimated difference: {_inr(result['potential_savings'])}.",
            styles["BodyText"],
        ))
        story.extend([
            Spacer(1, 3 * mm),
            Paragraph(
                "Planning topics to verify: if considering the old regime, check eligibility and documentation "
                "for 80C investments/payments, 80D health-insurance premiums, eligible NPS contributions and "
                "any HRA exemption. Do not make a payment solely for a tax benefit; confirm current rules first.",
                styles["BodyText"],
            ),
        ])
        story.extend([
            Spacer(1, 5 * mm),
            Paragraph(f"Tax rules status: {ruleset['status']}.", styles["Muted"]),
            Paragraph(result["disclaimer"], styles["Muted"]),
        ])
        doc.build(story)
        buffer.seek(0)
        return send_file(
            buffer, mimetype="application/pdf", as_attachment=True,
            download_name=f"taxwise-report-{record['financial_year'].replace('-', '_')}.pdf",
        )

    return app


def _inr(amount):
    return "₹{:,.0f}".format(amount)


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
