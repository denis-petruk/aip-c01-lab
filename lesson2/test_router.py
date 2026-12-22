import unittest

from botocore.exceptions import ClientError

from router import ModelRouter, load_config


class FakeBedrock:
    """Stands in for bedrock-runtime. broken maps model_id -> error code."""

    def __init__(self):
        self.broken = {}
        self.calls = []

    def converse(self, modelId, **kwargs):
        self.calls.append(modelId)
        if modelId in self.broken:
            raise ClientError({"Error": {"Code": self.broken[modelId], "Message": "injected"}}, "Converse")
        return {"output": {"message": {"role": "assistant", "content": [{"text": f"hello from {modelId}"}]}}}


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config()
        self.primary, self.fallback = (t["model_id"] for t in self.cfg["targets"][:2])
        self.fake = FakeBedrock()
        self.now = 0.0
        self.router = ModelRouter(
            config_loader=lambda: self.cfg,
            client_factory=lambda region: self.fake,
            sleep=lambda s: None,
            clock=lambda: self.now,
        )

    def test_healthy_primary_answers(self):
        self.assertEqual(self.router.ask("hi")["model_id"], self.primary)
        self.assertEqual(self.fake.calls, [self.primary])

    def test_config_change_switches_model(self):
        self.cfg["targets"].reverse()
        self.assertEqual(self.router.ask("hi")["model_id"], self.fallback)

    def test_throttled_primary_fails_over_after_retries(self):
        self.fake.broken[self.primary] = "ThrottlingException"
        self.assertEqual(self.router.ask("hi")["model_id"], self.fallback)
        self.assertEqual(self.fake.calls.count(self.primary), self.cfg["max_attempts"])

    def test_breaker_opens_then_recovers(self):
        self.fake.broken[self.primary] = "ServiceUnavailableException"
        for _ in range(self.cfg["breaker_threshold"]):
            self.router.ask("hi")
        self.fake.calls.clear()
        self.router.ask("hi")
        self.assertNotIn(self.primary, self.fake.calls)  # open: primary skipped
        self.fake.broken.clear()
        self.now += self.cfg["breaker_cooldown_s"]
        self.assertEqual(self.router.ask("hi")["model_id"], self.primary)  # trial call closes it

    def test_bad_request_is_not_retried(self):
        self.fake.broken[self.primary] = "ValidationException"
        with self.assertRaises(ClientError):
            self.router.ask("hi")
        self.assertEqual(len(self.fake.calls), 1)

    def test_everything_down_degrades(self):
        self.fake.broken = {self.primary: "ThrottlingException", self.fallback: "ThrottlingException"}
        self.assertTrue(self.router.ask("hi")["degraded"])


if __name__ == "__main__":
    unittest.main()