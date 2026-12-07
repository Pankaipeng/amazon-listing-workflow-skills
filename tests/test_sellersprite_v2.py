"""Exercise the V2 session, collection contracts, and V1 replay without network calls."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1] / "SKILLS"
sys.path.insert(0, str(SKILLS / "scripts"))
sys.path.insert(0, str(SKILLS / "skills/sellersprite-amazon-research/scripts"))

from collect_sellersprite import collect, transcript_call
from mcp_call import SellerSpriteClient


class FakeResponse(io.BytesIO):
    def __init__(self, body, **headers):
        super().__init__(body.encode())
        self.headers = headers


class SellerSpriteV2Test(unittest.TestCase):
    def test_session_sse_and_structured_response(self):
        requests = []

        def open_request(request, timeout):
            body = json.loads(request.data)
            headers = {key.lower(): value for key, value in request.header_items()}
            requests.append((body, headers))
            self.assertTrue(request.full_url.endswith("/v2/mcp"))
            if body["method"] == "initialize":
                return FakeResponse(json.dumps({
                    "id": body["id"], "result": {"protocolVersion": "2025-03-26"},
                }), **{"Mcp-Session-Id": "session-123"})
            self.assertEqual(headers["mcp-session-id"], "session-123")
            self.assertEqual(headers["mcp-protocol-version"], "2025-03-26")
            if body["method"] == "notifications/initialized":
                self.assertNotIn("id", body)
                return FakeResponse("")
            self.assertEqual(body["params"]["name"], "asin.detail")
            event = {
                "id": body["id"],
                "result": {"structuredContent": {"billing": {"chargedUnits": 1}, "items": []},
                           "content": [{"type": "text", "text": "{}"}]},
            }
            return FakeResponse('data: {"method":"progress"}\n\ndata: ' + json.dumps(event) + "\n\n",
                                **{"Content-Type": "text/event-stream"})

        stderr = io.StringIO()
        with patch("mcp_call.urllib.request.urlopen", side_effect=open_request), contextlib.redirect_stderr(stderr):
            client = SellerSpriteClient("mock-key")
            for _ in range(2):
                self.assertEqual(client.call("asin.detail", {"asins": ["B07N7KFHVH"]})["items"], [])
        self.assertEqual([body["method"] for body, _ in requests],
                         ["initialize", "notifications/initialized", "tools/call", "tools/call"])
        self.assertEqual(stderr.getvalue().count("本次扣 1 次"), 2)
        self.assertNotIn("剩余", stderr.getvalue())

    def test_traffic_uses_next_cursor_and_preserves_csv_fields(self):
        cursors = []

        def call(tool, args):
            self.assertEqual(tool, "keyword.asin.list")
            self.assertEqual((args["dataRange"], args["month"]), ("MONTH", "202610"))
            cursor = args["page"]["cursor"]
            cursors.append(cursor)
            return {"dataRange": "MONTH", "dataMonth": "202610",
                    "summary": {"keywordCount": 2, "allAnalyzed": True},
                    "page": {"cursor": cursor, "hasMore": cursor == 0, "nextCursor": 7},
                    "items": [{"keyword": str(cursor), "searchVolume": 22, "trafficShare": 0.25}]}

        rows, ledger = collect(call, "traffic_keyword",
                               {"asin": "B07N7KFHVH", "marketplace": "US", "month": "202610"},
                               max_pages=3, page_size=5, v2=True)
        self.assertEqual(cursors, [0, 7])
        self.assertEqual((rows[0]["searches"], rows[0]["trafficPercentage"]), (22, 0.25))
        self.assertEqual((ledger["status"], ledger["gap"]), ("complete", 0))

    def test_traffic_truncation_and_unanalyzed_are_partial(self):
        for analyzed, truncated, stop in ((True, True, "provider_limit"),
                                          (False, False, "coverage_unverified")):
            with self.subTest(stop=stop):
                def call(tool, args):
                    return {"items": [{"keyword": "test"}], "dataRange": "LAST_30_DAYS",
                            "summary": {"keywordCount": 5, "allAnalyzed": analyzed},
                            "page": {"truncated": truncated, "hasMore": False}}
                rows, ledger = collect(call, "traffic_keyword", {"asin": "B07N7KFHVH", "marketplace": "US"},
                                       max_pages=2, page_size=5, v2=True)
                self.assertEqual(len(rows), 1)
                self.assertEqual((ledger["status"], ledger["gap"], ledger["base"]["stop"]),
                                 ("partial", 4, stop))

    def test_filtered_reviews_do_not_claim_parent_total(self):
        offsets = []

        def call(tool, args):
            self.assertEqual(tool, "asin.review.list")
            self.assertEqual(args["star"], [1, 2, 3])
            offset = args["offset"]
            offsets.append(offset)
            return {"reviews": [{"reviewId": "r1"}] if not offset else [],
                    "parentAsin": "B00000DMF5", "collectionStatus": "COMPLETE",
                    "totalStoredReviewCount": 300}

        _, ledger = collect(call, "review", {"asin": "B07N7KFHVH", "marketplace": "US", "starList": [1, 2, 3]},
                            max_pages=3, page_size=20, v2=True)
        self.assertEqual(offsets, [0, 20])
        self.assertEqual((ledger["status"], ledger["api_total"], ledger["gap"]), ("complete", None, None))
        self.assertEqual(ledger["base"]["pages"][0]["parentAsin"], "B00000DMF5")

    def test_transcripts_keep_v1_and_resolve_v2_connector_names(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "replay.json"
            for alias, wire, version in (("review", "review", False),
                                         ("asin_review_list", "asin.review.list", True)):
                path.write_text(json.dumps([{"tool": alias, "arguments": {"asin": "B07N7KFHVH"},
                                            "response": {"test": True}}]), encoding="utf-8")
                call, v2 = transcript_call(path)
                self.assertIs(v2, version)
                self.assertEqual(call(wire, {"asin": "B07N7KFHVH"}), {"test": True})


if __name__ == "__main__":
    unittest.main()
