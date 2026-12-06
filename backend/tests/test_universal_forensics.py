import io
import os
import sys
import unittest
from PIL import Image

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ["TESTING"] = "true"

from app import create_app


class TestUniversalCaptioningAndForensics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()

    def _make_sample_jpeg(self):
        img = Image.new("RGB", (320, 240), color=(40, 110, 190))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        buf.seek(0)
        return buf

    def test_01_api_discovery_lists_forensic_and_pdf_endpoints(self):
        res = self.client.get("/api")
        self.assertEqual(res.status_code, 200)
        payload = res.get_json()
        self.assertTrue(payload["success"])
        endpoints = payload["data"]["endpoints"]
        self.assertIn("forensics_analyze", endpoints)
        self.assertIn("forensics_output", endpoints)
        self.assertIn("universal_pdf_report", endpoints)

    def test_02_universal_caption_with_forensics_and_pdf_report(self):
        img_buf = self._make_sample_jpeg()
        res = self.client.post(
            "/api/caption",
            data={
                "image": (img_buf, "test_universal.jpg"),
                "style": "standard",
                "count": "1",
                "include_forensics": "true",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        payload = res.get_json()
        self.assertTrue(payload["success"])

        data = payload["data"]
        result_id = data["id"]
        self.assertIn("caption", data)
        self.assertIn("image_source", data)
        self.assertIn("source", data["image_source"])
        self.assertIn("url", data["image_source"])
        self.assertIn("forensics", data)

        forensics = data["forensics"]
        self.assertIn("authenticity_score", forensics)
        self.assertIn("risk_level", forensics)
        self.assertIn("fingerprints", forensics)
        self.assertTrue(forensics["fingerprints"].get("sha256"))
        self.assertIn("visual_evidence", forensics)

        # Verify heatmap serving endpoint
        ela_url = forensics["visual_evidence"].get("ela_url")
        self.assertIsNotNone(ela_url)
        ela_res = self.client.get(ela_url)
        self.assertEqual(ela_res.status_code, 200)
        self.assertEqual(ela_res.content_type, "image/png")

        # Verify unified PDF report download endpoint
        pdf_res = self.client.get(f"/api/report/pdf/{result_id}")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.content_type, "application/pdf")
        self.assertTrue(pdf_res.data.startswith(b"%PDF-"))

    def test_03_standalone_forensics_endpoint(self):
        img_buf = self._make_sample_jpeg()
        res = self.client.post(
            "/api/forensics/analyze",
            data={"image": (img_buf, "standalone_audit.jpg")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        payload = res.get_json()
        self.assertTrue(payload["success"])
        forensics = payload["data"]["forensics"]
        self.assertIn("error_level_analysis", forensics)
        self.assertIn("copy_move_forgery", forensics)
        self.assertIn("image_splicing", forensics)
        self.assertIn("noise_compression", forensics)
        self.assertIn("image_quality", forensics)


if __name__ == "__main__":
    unittest.main(verbosity=2)
