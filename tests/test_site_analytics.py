#!/usr/bin/env python3
"""
Tests for First-Party Web Analytics (`cosplaydad.ops.site_analytics`,
`pwa_public/analytics.js`, and `url_stamper._mirror_hub_html_to_pwa`).
"""

from __future__ import annotations

import datetime
import tempfile
import unittest
from pathlib import Path

from cosplaydad.ops import site_analytics
from cosplaydad.publishing import url_stamper

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestSiteAnalytics(unittest.TestCase):
    def test_summarize_analytics_counts_unique_returning_clicks_and_archives(self) -> None:
        now = datetime.datetime(2026, 12, 25, 18, 0, 0, tzinfo=datetime.timezone.utc)
        events = [
            # Returning visitor v_aaa visited 2 days ago (new) and again today
            {
                "id": "e1",
                "day": "2026-12-23",
                "ts": "2026-12-23T12:00:00Z",
                "event": "pageview",
                "path": "/links.html",
                "target": "",
                "source": "instagram",
                "device": "mobile",
                "vid": "v_aaa111",
                "sid": "s_111111",
                "is_new": True,
            },
            {
                "id": "e2",
                "day": "2026-12-23",
                "ts": "2026-12-23T12:01:00Z",
                "event": "click_mw",
                "path": "/links.html",
                "target": "MW_46AL_Kraken_Octopus_Tentacle_Bracer",
                "source": "instagram",
                "device": "mobile",
                "vid": "v_aaa111",
                "sid": "s_111111",
                "is_new": False,
            },
            {
                "id": "e3",
                "day": "2026-12-25",
                "ts": "2026-12-25T14:00:00Z",
                "event": "pageview",
                "path": "/",
                "target": "model=MW_60",
                "source": "makerworld",
                "device": "mobile",
                "vid": "v_aaa111",
                "sid": "s_222222",
                "is_new": False,
            },
            {
                "id": "e4",
                "day": "2026-12-25",
                "ts": "2026-12-25T14:02:00Z",
                "event": "open_pdf",
                "path": "/",
                "target": "MW_60_Flinns_Lantern_Build_Guide_And_BOM.pdf",
                "source": "makerworld",
                "device": "mobile",
                "vid": "v_aaa111",
                "sid": "s_222222",
                "is_new": False,
            },
            # Brand-new desktop visitor today
            {
                "id": "e5",
                "day": "2026-12-25",
                "ts": "2026-12-25T15:00:00Z",
                "event": "pageview",
                "path": "/",
                "target": "",
                "source": "direct",
                "device": "desktop",
                "vid": "v_bbb222",
                "sid": "s_333333",
                "is_new": True,
            },
            {
                "id": "e6",
                "day": "2026-12-25",
                "ts": "2026-12-25T15:01:00Z",
                "event": "calc_use",
                "path": "/",
                "target": "bracer",
                "source": "direct",
                "device": "desktop",
                "vid": "v_bbb222",
                "sid": "s_333333",
                "is_new": False,
            },
            # Synthetic test visitor should always be ignored in live reports
            {
                "id": "e7",
                "day": "2026-12-25",
                "ts": "2026-12-25T16:00:00Z",
                "event": "pageview",
                "path": "/",
                "target": "",
                "source": "direct",
                "device": "desktop",
                "vid": "test_smoke_1",
                "sid": "s_test_1",
                "is_new": True,
            },
        ]

        archives = [
            # Archived day older than raw events -> merged
            {
                "id": "2026-10-01",
                "day": "2026-10-01",
                "payload": {
                    "visitors": 10,
                    "new_visitors": 8,
                    "sessions": 12,
                    "pageviews": 20,
                    "mw_clicks": 5,
                    "pdf_opens": 2,
                    "pages": {"/links.html": 15, "/": 5},
                    "sources": {"instagram": 9, "direct": 3},
                    "devices": {"mobile": 8, "desktop": 2},
                    "mw_clicks_by_target": {"MW_46AL_Kraken_Octopus_Tentacle_Bracer": 5},
                    "pdf_opens_by_target": {},
                },
            },
            # Duplicate of live day -> must NOT double-count
            {
                "id": "2026-12-25",
                "day": "2026-12-25",
                "payload": {"visitors": 999, "pageviews": 999},
            },
        ]

        summary = site_analytics.summarize_analytics(
            events, daily_archives=archives, now_utc=now, days=None
        )

        # Today: v_aaa111 (returning) + v_bbb222 (new) = 2 unique visitors, 1 new, 2 pageviews
        self.assertEqual(summary["today"]["unique_visitors"], 2)
        self.assertEqual(summary["today"]["new_visitors"], 1)
        self.assertEqual(summary["today"]["returning_visitors"], 1)
        self.assertEqual(summary["today"]["pageviews"], 2)
        self.assertEqual(summary["today"]["pdf_opens"], 1)

        # 7d: 2 unique visitors total across 3 sessions and 3 pageviews
        self.assertEqual(summary["last_7d"]["unique_visitors"], 2)
        self.assertEqual(summary["last_7d"]["sessions"], 3)
        self.assertEqual(summary["last_7d"]["pageviews"], 3)
        self.assertEqual(summary["last_7d"]["mw_clicks"], 1)

        # Merged archive adds 10 visitors & 20 pageviews without duplicating 2026-12-25
        self.assertEqual(summary["archived_days_merged"], 1)
        self.assertEqual(summary["window"]["unique_visitors"], 12)
        self.assertEqual(summary["window"]["pageviews"], 23)
        self.assertEqual(dict(summary["top_mw_clicks"])["MW_46AL_Kraken_Octopus_Tentacle_Bracer"], 6)

        report_text = site_analytics.format_report(
            summary,
            support_snap={
                "ok": True,
                "unanswered_questions": 0,
                "total_user_questions": 0,
                "total_user_requests": 0,
                "unanswered_items": [],
            },
        )
        self.assertIn("MW_46AL_Kraken_Octopus_Tentacle_Bracer", report_text)
        self.assertIn("MW_60_Flinns_Lantern_Build_Guide_And_BOM.pdf", report_text)
        self.assertIn("Messages Inbox: 0 unanswered Q&A", report_text)

    def test_pwa_pages_and_stamper_preserve_analytics_script(self) -> None:
        pwa = REPO_ROOT / "pwa_public"
        self.assertTrue((pwa / "analytics.js").is_file())
        for name in ("index.html", "links.html", "forge.html"):
            txt = (pwa / name).read_text(encoding="utf-8")
            self.assertIn("/analytics.js", txt, f"Missing /analytics.js in {name}")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            hub = root / "MakerWorld_Bio_Link_Hub_Preview.html"
            hub.write_text("<html><body><div>Links</div></body></html>", encoding="utf-8")
            (root / "pwa_public").mkdir()

            out = url_stamper._mirror_hub_html_to_pwa(hub, root)
            self.assertIsNotNone(out)
            content = out.read_text(encoding="utf-8")
            self.assertEqual(content.count("/analytics.js"), 1)

            # Idempotent if source already contains /analytics.js
            hub.write_text(content, encoding="utf-8")
            out2 = url_stamper._mirror_hub_html_to_pwa(hub, root)
            self.assertEqual(out2.read_text(encoding="utf-8").count("/analytics.js"), 1)


if __name__ == "__main__":
    unittest.main()
