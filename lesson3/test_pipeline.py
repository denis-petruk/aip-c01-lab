import tempfile
import unittest
from pathlib import Path

import pipeline as p

RULES = {"as_of": "2026-12-23", "max_age_days": 365, "min_chars": 10, "max_chars": 200,
         "max_image_bytes": 100, "min_pass_rate": 0.5}


def ticket(kind="text", body="The payment page is blank.", id="A", created="2026-12-20"):
    return {"id": id, "kind": kind, "created": created, "body": body}


class PipelineTest(unittest.TestCase):
    def test_1_normalize(self):
        self.assertEqual(p.normalize_text("  \uff30ay\u200b \u00a0 page\u0007 "), "Pay page")
        self.assertEqual(p.normalize_text("a \n\n\n\n b\tc"), "a\n\nb c")

    def test_2_mask_pii(self):
        masked = p.mask_pii("Mail a.b@example.com or +1 416 555 0134, order 1182, 2026-12-15.")
        self.assertEqual(masked, "Mail [EMAIL] or [PHONE], order 1182, 2026-12-15.")

    def test_3_validate(self):
        self.assertEqual(p.validate(ticket(), RULES, set()), [])
        self.assertEqual(p.validate(ticket(kind="audio"), RULES, set()), ["unknown_kind"])
        self.assertEqual(p.validate(ticket(body="short"), RULES, set()), ["too_short"])
        self.assertEqual(p.validate(ticket(body="x" * 201), RULES, set()), ["too_long"])
        both = p.validate(ticket(created="2024-01-01"), RULES, {"A"})
        self.assertEqual(sorted(both), ["duplicate_id", "stale"])

    def test_3_validate_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, size, expected in [("ok.png", 10, []), ("big.png", 101, ["bad_image"]), ("a.tiff", 10, ["bad_image"])]:
                path = Path(tmp) / name
                path.write_bytes(b"x" * size)
                body = {"path": str(path), "caption": "What I see on the screen"}
                self.assertEqual(p.validate(ticket("image", body), RULES, set()), expected)
            body = {"path": str(Path(tmp) / "missing.png"), "caption": "What I see on the screen"}
            self.assertEqual(p.validate(ticket("image", body), RULES, set()), ["bad_image"])

    def test_4_gate(self):
        p.check_gate(5, 10, 0.5)
        for passed, total in [(4, 10), (0, 0)]:
            with self.assertRaises(p.BatchRejected):
                p.check_gate(passed, total, 0.5)

    def test_5_chat_roles_alternate(self):
        turns = [("agent", "Hi"), ("customer", "One"), ("customer", "Two"), ("agent", "Three"), ("customer", "Four")]
        messages = p.chat_to_messages([{"speaker": s, "text": t} for s, t in turns])
        self.assertEqual([m["role"] for m in messages], ["user", "assistant", "user"])
        self.assertEqual(messages[0]["content"], [{"text": "One"}, {"text": "Two"}])

    def test_6_text_and_table_requests(self):
        request = p.build_request(ticket())
        self.assertEqual(request["modelId"], p.TEXT_MODEL)
        self.assertEqual(request["messages"][-1]["content"][-1], {"text": p.TASK})
        table = p.build_request(ticket("table", {"columns": ["order", "state"], "rows": [["7", "late"]]}))
        text = table["messages"][0]["content"][0]["text"]
        for value in ("order", "state", "7", "late"):
            self.assertIn(value, text)

    def test_6_chat_request_ends_with_user(self):
        body = [{"speaker": "customer", "text": "It is broken"}, {"speaker": "agent", "text": "Checking"}]
        messages = p.build_request(ticket("chat", body))["messages"]
        self.assertEqual([m["role"] for m in messages], ["user", "assistant", "user"])
        self.assertEqual(messages[-1]["content"], [{"text": p.TASK}])

    def test_6_image_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "photo.JPG"
            path.write_bytes(b"abc")
            request = p.build_request(ticket("image", {"path": str(path), "caption": "Blank screen"}))
        self.assertEqual(request["modelId"], p.IMAGE_MODEL)
        image = request["messages"][0]["content"][0]["image"]
        self.assertEqual(image, {"format": "jpeg", "source": {"bytes": b"abc"}})

    def test_7_whole_batch(self):
        batch = [ticket(body="Write to me: a@example.com"), ticket(id="B", body=" \u00a0 " * 20)]
        clean, quarantine = p.process_batch(batch, RULES)
        self.assertEqual(clean[0]["body"], "Write to me: [EMAIL]")
        self.assertEqual((quarantine[0]["id"], quarantine[0]["failed"]), ("B", ["too_short"]))


if __name__ == "__main__":
    unittest.main()
