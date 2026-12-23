import os
import tempfile
import unittest

from app import create_app
from tax_engine.calculator import calculate_tax


class TaxWiseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "DATABASE": os.path.join(self.temp_dir.name, "test.sqlite3"),
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_slab_calculation_and_regime_recommendation(self):
        result = calculate_tax({
            "annual_income": 1800000,
            "financial_year": "FY 2025-26",
            "under_60": True,
            "nps_contributions_distinct": True,
            "deductions": {"deduction_80c": 150000, "deduction_80d": 25000, "deduction_nps": 50000},
        })
        self.assertEqual(result["new_regime"]["taxable_income"], 1725000)
        self.assertEqual(result["new_regime"]["total_tax"], 150800)
        self.assertEqual(result["recommended_regime"], "new")
        self.assertIn("demo rules", result["rules"]["status"].lower())

    def test_rebate_marginal_relief_and_surcharge_marginal_relief(self):
        just_over_rebate = calculate_tax({"annual_income": 1280000, "under_60": True})["new_regime"]
        self.assertLessEqual(just_over_rebate["total_tax"], 1205000 - 1200000)
        just_over_surcharge = calculate_tax({"annual_income": 5000000 + 75000, "under_60": True})["old_regime"]
        at_threshold = calculate_tax({"annual_income": 5000000, "under_60": True})["old_regime"]
        self.assertLessEqual(
            just_over_surcharge["total_tax"] - at_threshold["total_tax"],
            75000 * 1.04 + 1,
        )

    def test_deduction_caps_and_invalid_inputs(self):
        with self.assertRaisesRegex(ValueError, "80C exceeds"):
            calculate_tax({"annual_income": 1000000, "under_60": True, "deductions": {"deduction_80c": 150001}})
        with self.assertRaisesRegex(ValueError, "valid amount"):
            calculate_tax({"annual_income": "not-a-number", "under_60": True})
        with self.assertRaisesRegex(ValueError, "supported financial years"):
            calculate_tax({"annual_income": 1000000, "under_60": True, "financial_year": "FY 2030-31"})

    def test_under_60_confirmation_is_required(self):
        with self.assertRaisesRegex(ValueError, "under 60"):
            calculate_tax({"annual_income": 1000000})
        with self.assertRaisesRegex(ValueError, "under 60"):
            calculate_tax({"annual_income": 1000000, "under_60": False})
        self.assertEqual(
            calculate_tax({"annual_income": 1000000, "under_60": True})["financial_year"],
            "FY 2025-26",
        )

    def test_nps_overlap_requires_explicit_distinct_contribution_confirmation(self):
        payload = {
            "annual_income": 1800000,
            "under_60": True,
            "deductions": {"deduction_80c": 150000, "deduction_nps": 50000},
        }
        with self.assertRaisesRegex(ValueError, "same NPS contribution"):
            calculate_tax(payload)
        payload["nps_contributions_distinct"] = True
        result = calculate_tax(payload)
        self.assertEqual(result["old_regime"]["eligible_deductions"], 200000)

    def test_80c_and_nps_change_only_old_regime_tax(self):
        common = {"annual_income": 1800000, "under_60": True}
        no_claims = calculate_tax(common)
        with_80c = calculate_tax({
            **common, "deductions": {"deduction_80c": 150000},
        })
        with_nps = calculate_tax({
            **common, "deductions": {"deduction_nps": 50000},
        })
        with_both = calculate_tax({
            **common,
            "nps_contributions_distinct": True,
            "deductions": {"deduction_80c": 150000, "deduction_nps": 50000},
        })
        self.assertEqual(with_80c["old_regime"]["total_tax"], 304200)
        self.assertEqual(with_nps["old_regime"]["total_tax"], 335400)
        self.assertEqual(with_both["old_regime"]["total_tax"], 288600)
        for result in (no_claims, with_80c, with_nps, with_both):
            self.assertEqual(result["new_regime"]["total_tax"], 150800)

    def test_taxable_income_rounds_to_nearest_ten_and_reports_unsupported_items(self):
        lower = calculate_tax({"annual_income": 1000004, "under_60": True})
        upper = calculate_tax({"annual_income": 1000006, "under_60": True})
        self.assertEqual(lower["new_regime"]["taxable_income"], 925000)
        self.assertEqual(upper["new_regime"]["taxable_income"], 925010)
        fractional_tax = calculate_tax({"annual_income": 1375010, "under_60": True})["new_regime"]
        self.assertEqual(fractional_tax["base_tax"], 75002)
        self.assertEqual(fractional_tax["total_tax"], 78002)
        self.assertIn("80CCD(2)", upper["disclaimer"])
        self.assertIn("HRA eligibility is not calculated", upper["disclaimer"])
        self.assertIn("80D input is limited", upper["disclaimer"])

    def test_calculation_history_pdf_and_health_routes(self):
        response = self.client.post("/api/calculate", json={
            "annual_income": 1800000,
            "financial_year": "FY 2025-26",
            "under_60": True,
            "deductions": {"deduction_80c": 150000},
        })
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertIn("id", result)
        history = self.client.get("/api/history").get_json()["items"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["annual_income"], 1800000)
        self.assertEqual(self.client.get("/api/health").get_json()["status"], "ok")
        report = self.client.get(f"/api/report/{result['id']}")
        self.assertEqual(report.status_code, 200)
        self.assertTrue(report.data.startswith(b"%PDF"))
        self.assertEqual(self.client.get("/api/report/999").status_code, 404)

    def test_preview_does_not_add_history_and_advisor_works_without_key(self):
        self.assertEqual(self.client.post("/api/preview", json={"annual_income": 900000, "under_60": True}).status_code, 200)
        self.assertEqual(self.client.get("/api/history").get_json()["items"], [])
        advisor = self.client.post("/api/advisor", json={"question": "How can I save tax?"})
        self.assertEqual(advisor.status_code, 200)
        self.assertIn("guidance", advisor.get_json()["source"].lower())
        self.assertEqual(self.client.post("/api/advisor", json={"question": ""}).status_code, 400)

    def test_homepage_and_invalid_calculation_response(self):
        homepage = self.client.get("/")
        self.assertEqual(homepage.status_code, 200)
        self.assertIn(b'rel="manifest"', homepage.data)
        self.assertIn(b"UNVERIFIED PLACEHOLDER", homepage.data)
        self.assertIn(b"this does not block calculation", homepage.data)
        future_rules = self.client.get("/api/rules?financial_year=FY%202026-27").get_json()
        self.assertIn("UNVERIFIED DEMO PLACEHOLDER", future_rules["status"])
        self.assertIn("placeholders", future_rules["source_note"])
        missing_age_confirmation = self.client.post("/api/calculate", json={"annual_income": 1000000})
        self.assertEqual(missing_age_confirmation.status_code, 400)
        self.assertIn("under 60", missing_age_confirmation.get_json()["error"])
        response = self.client.post("/api/calculate", json={"annual_income": -1, "under_60": True})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_pwa_manifest_service_worker_and_offline_fallback(self):
        manifest = self.client.get("/static/manifest.json")
        self.assertEqual(manifest.status_code, 200)
        manifest_data = manifest.get_json()
        manifest.close()
        self.assertEqual(manifest_data["name"], "TaxWise AI")
        self.assertEqual(manifest_data["short_name"], "TaxWise")
        self.assertEqual(manifest_data["display"], "standalone")
        self.assertEqual(manifest_data["start_url"], "/")
        self.assertEqual(len(manifest_data["icons"]), 2)

        service_worker = self.client.get("/service-worker.js")
        self.assertEqual(service_worker.status_code, 200)
        self.assertEqual(service_worker.headers["Service-Worker-Allowed"], "/")
        self.assertIn(b"OFFLINE_URL", service_worker.data)
        self.assertNotIn(b"/api/", service_worker.data)
        service_worker.close()

        offline = self.client.get("/static/offline.html")
        self.assertEqual(offline.status_code, 200)
        self.assertIn(b"You\xe2\x80\x99re offline", offline.data)
        offline.close()
        for icon in ("taxwise-192.png", "taxwise-512.png"):
            response = self.client.get(f"/static/icons/{icon}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data[:8], b"\x89PNG\r\n\x1a\n")
            response.close()


if __name__ == "__main__":
    unittest.main()
