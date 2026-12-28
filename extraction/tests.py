from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from .services import ModelOutput, clean_points

CHECKLIST = ["number_of_pages", "features", "deadline", "budget"]


@override_settings(MODEL_ENABLED=False)
class ExtractApiTests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertFalse(response.data["model_enabled"])

    def test_fallback_shape_when_model_disabled(self):
        response = self.client.post(
            "/api/extract/",
            {
                "request_text": "Build a modern website quickly for my cafe.",
                "project_type": "website",
                "checklist": CHECKLIST,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["confirmed"], [])
        self.assertEqual(response.data["unclear"], [])
        self.assertEqual(
            [m["checklist_item"] for m in response.data["missing"]], CHECKLIST
        )
        self.assertTrue(response.data["meta"]["fallback_used"])

    def test_empty_request_returns_all_missing(self):
        response = self.client.post(
            "/api/extract/",
            {"request_text": "", "project_type": "website", "checklist": CHECKLIST},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["missing"]), len(CHECKLIST))
        self.assertFalse(response.data["meta"]["fallback_used"])

    def test_invalid_payload_is_rejected(self):
        response = self.client.post(
            "/api/extract/", {"request_text": "hi"}, format="json"
        )
        self.assertEqual(response.status_code, 400)


class CleanPointsTests(SimpleTestCase):
    def test_invented_quote_is_dropped(self):
        output = ModelOutput.model_validate(
            {
                "confirmed": [
                    {"point": "Menu", "quote": "online menu", "checklist_item": "features"},
                    {"point": "Invented", "quote": "payment gateway", "checklist_item": "features"},
                    {"point": "Off-checklist", "quote": "cafe", "checklist_item": "hosting"},
                ],
                "unclear": [],
            }
        )
        confirmed, _ = clean_points(
            output, "Need online menu for my cafe.", CHECKLIST
        )
        self.assertEqual([p["point"] for p in confirmed], ["Menu", "Off-checklist"])
        self.assertEqual(confirmed[1]["checklist_item"], "")