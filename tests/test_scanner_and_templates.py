"""Offline unit & template contract tests (zero network egress)."""

from __future__ import annotations

import datetime as dt
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scanner"))

import scan_scripttags as sc  # noqa: E402


class TestScriptTagRescueOSS(unittest.TestCase):
    def test_asyncload_inner_quote_and_query_param_pixel_ids(self) -> None:
        html = r"""<!doctype html><html><head>
          <script>Shopify.shop = "demo.myshopify.com";</script>
          <script>
            var urls = [
              "https:\/\/connect.facebook.net\/en_US\/fbevents.js",
              "https:\/\/www.googletagmanager.com\/gtag\/js?id=G-ABC12345",
              "https:\/\/cdn.attn.tv\/demo\/dtag.js",
              "https:\/\/config.gorgias.chat\/gorgias-chat-bundle.js",
              "https:\/\/static.example.test\/a='b'"
            ];
          </script>
          <script>fbq('init', '123456789012'); ttq.load('TTQ12345678');</script>
        </head><body class="shopify-section"></body></html>"""
        res = sc.analyze_html(html, "https://demo.myshopify.com/", today=dt.date(2026, 12, 30))
        self.assertTrue(res["isShopifyStore"])
        self.assertEqual(res["daysRemaining"], 61)
        self.assertEqual(res["status"], "RED")
        self.assertEqual(res["counts"]["asyncLoadScriptTags"], 5)
        self.assertEqual(res["detectedPixelIds"]["meta_pixel"], "123456789012")
        self.assertEqual(res["detectedPixelIds"]["ga4"], "G-ABC12345")
        self.assertEqual(res["detectedPixelIds"]["tiktok_pixel"], "TTQ12345678")
        self.assertGreaterEqual(res["counts"]["trackingPixels"], 3)
        self.assertGreaterEqual(res["counts"]["uiWidgets"], 1)

    def test_non_shopify_flagged_honestly(self) -> None:
        res = sc.analyze_html("<html><body>plain site</body></html>", "https://example.org/")
        self.assertFalse(res["isShopifyStore"])
        self.assertEqual(res["grade"], "N/A")
        self.assertEqual(res["status"], "NON_SHOPIFY")

    def test_ssrf_blocks_private_and_non_https(self) -> None:
        for bad in (
            "",
            "http://example.com",
            "file:///etc/passwd",
            "https://127.0.0.1/",
            "https://localhost/",
            "https://169.254.169.254/latest/meta-data",
            "https://user:pass@example.com/",
            "https://example.com:8443/",
        ):
            with self.assertRaises(sc.SSRFError, msg=bad):
                sc.validate_public_https_url(bad)

    def test_customer_events_templates_are_sandbox_safe_and_consent_gated(self) -> None:
        tpl_dir = ROOT / "templates" / "customer-events"
        files = sorted(tpl_dir.glob("*.js"))
        self.assertEqual(len(files), 6)
        for fp in files:
            txt = fp.read_text(encoding="utf-8")
            self.assertNotIn("window.document", txt.split("analytics.subscribe")[1], fp.name)
            self.assertNotIn("document.getElementById", txt, fp.name)
            self.assertIn("init.customerPrivacy", txt, fp.name)
            self.assertIn("visitorConsentCollected", txt, fp.name)
            self.assertIn("checkout_completed", txt, fp.name)


if __name__ == "__main__":
    unittest.main()
