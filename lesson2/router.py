import json
import random
import sys
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

RETRYABLE = {
    # TODO 1: error codes worth a retry (throttling, capacity, timeout, internal)
    "ThrottlingException" : 429,
    "ServiceUnavailableException" : 503,
    "ModelTimeoutException" : 408,
    "InternalServerException" : 500
}


def load_config(path: str = "config.json") -> dict:
    with open(path) as f:
        return json.load(f)


def backoff_delay(attempt: int, base: float, cap: float) -> float:
    # TODO 2: full jitter: random number between 0 and min(cap, base * 2 ** attempt)
    ...
    return random.uniform(0, min(cap, base * 2 ** attempt))



class TargetFailed(Exception):
    """All attempts on one target failed with retryable errors."""


class CircuitBreaker:
    def __init__(self, threshold: int, cooldown_s: float, clock=time.monotonic):
        self.threshold = threshold
        self.cooldown_s = cooldown_s
        self.clock = clock
        self.failures = 0
        self.opened_at = None

    def allow(self) -> bool:
        # TODO 3: closed -> True; open -> True only after cooldown_s (this is the half-open trial call)
        ...
        if self.opened_at == None:
            return True
        elif  self.clock() - self.opened_at >= self.cooldown_s:
            return True
        return False


    def record_success(self) -> None:
        # TODO 3: close the circuit
        ...
        self.failures = 0
        self.opened_at = None


    def record_failure(self) -> None:
        # TODO 3: count the failure; at the threshold, open (or re-open) the circuit
        ...
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = self.clock()


class ModelRouter:
    def __init__(self, config_loader=load_config, client_factory=None, sleep=time.sleep, clock=time.monotonic):
        self.config_loader = config_loader
        self.client_factory = client_factory or self._make_client
        self.sleep = sleep
        self.clock = clock
        self.clients = {}
        self.breakers = {}

    @staticmethod
    def _make_client(region: str):
        # One attempt in the SDK: my own code does the retries, so they don't multiply.
        cfg = Config(retries={"total_max_attempts": 1, "mode": "standard"}, connect_timeout=5, read_timeout=60)
        return boto3.client("bedrock-runtime", region_name=region, config=cfg)

    def _client(self, region: str):
        if region not in self.clients:
            self.clients[region] = self.client_factory(region)
        return self.clients[region]

    def _breaker(self, target: dict, cfg: dict) -> CircuitBreaker:
        key = (target["region"], target["model_id"])
        if key not in self.breakers:
            self.breakers[key] = CircuitBreaker(cfg["breaker_threshold"], cfg["breaker_cooldown_s"], self.clock)
        return self.breakers[key]

    def _call_target(self, target: dict, prompt: str, cfg: dict) -> dict:
        # TODO 4: up to max_attempts calls to client.converse(...)
        # - retryable error: sleep backoff_delay(...), then try again; after the last attempt raise TargetFailed
        # - any other ClientError (ValidationException, AccessDeniedException): re-raise at once
        ...
        client = self._client(target["region"])
        for attempt in range(cfg["max_attempts"]):
            try:
                resp = client.converse(
                    modelId=target["model_id"],
                    messages=[{"role": "user", "content": [{"text": prompt}]}],
                    inferenceConfig={"maxTokens": cfg["max_tokens"], "temperature": 0},
                )
                return {
                    "text": resp["output"]["message"]["content"][0]["text"],
                    "target": target["name"],
                    "model_id": target["model_id"],
                    "degraded": False,
                }
            except ClientError as err:
                code = err.response["Error"]["Code"]
                if code not in RETRYABLE.keys():
                    raise
                print(f"{target['name']} attempt {attempt + 1}: {code}", file=sys.stderr)
                if attempt + 1 < cfg["max_attempts"]:
                    self.sleep(backoff_delay(attempt, cfg["base_delay_s"], cfg["max_delay_s"]))
        raise TargetFailed(target["name"])



    def ask(self, prompt: str) -> dict:
        cfg = self.config_loader()  # read on every request, so a config edit needs no restart
        # TODO 5: walk cfg["targets"] in order, skip targets whose breaker is open,
        for target in cfg["targets"]:
            breaker = self._breaker(target, cfg)
            if not breaker.allow():
                print(f"{target['name']} skipped: circuit open", file=sys.stderr)
                continue
            try:
                answer = self._call_target(target, prompt, cfg)
            except TargetFailed:
                breaker.record_failure()
                continue
            breaker.record_success()
            return answer
        # record success or failure, return the first good answer as
        # {"text", "target", "model_id", "degraded": False}
        # TODO 6: nothing worked -> return cfg["degraded_message"] with "degraded": True
        ...
        return {"text": cfg["degraded_message"], "target": None, "model_id": None, "degraded": True}

if __name__ == "__main__":
    router = ModelRouter()
    while True:
        prompt = input("\nprompt (empty to quit)> ").strip()
        if not prompt:
            sys.exit()
        print(json.dumps(router.ask(prompt), indent=2))