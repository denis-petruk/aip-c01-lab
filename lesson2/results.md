# Lesson 2 lab: model router with failover

Task: keep the app answering when a model is throttled, and switch models through config without code changes.

Criteria set before the run (from the lesson page): all 6 unit tests pass, the router fails over to a second model on `ThrottlingException`, and to a second Region if my account allows it.

Setup: Amazon Bedrock, Converse API, temperature 0, maxTokens 300. Up to 3 attempts per target, full jitter backoff (base 0.5 s, cap 4 s). The breaker opens after 2 failed requests and allows a trial call after 30 s. Models: Nova Micro first, Nova Lite second, both in us-east-1. SDK retries are off, so only my code retries.

## Results

| Check | Result |
| --- | --- |
| Unit tests (offline, fake Bedrock client) | 6 of 6 pass |
| Swap the targets in config.json while the router runs | the other model answered, no code change |
| Demo, requests 1 and 2: Micro throttled on purpose | 3 attempts on Micro, then Nova Lite answered |
| Demo, request 3 | Micro skipped (circuit open), Nova Lite answered |
| Second Region: Nova Lite in us-west-2 | answered |

The throttling in the demo was injected in code. The answers came from real Bedrock calls.

Demo output:

Run on 2026-12-23.

```
primary attempt 1: ThrottlingException
primary attempt 2: ThrottlingException
primary attempt 3: ThrottlingException
primary attempt 1: ThrottlingException
primary attempt 2: ThrottlingException
primary attempt 3: ThrottlingException
primary skipped: circuit open
3 answers, each: "target": "fallback", "model_id": "amazon.nova-lite-v1:0", "degraded": false
```

## Which layer handled each failure

| Failure | Layer (retry, breaker, fallback, degradation) | Why |
| --- | --- | --- |
| One short throttle, the next attempt works | Retry | Backoff with jitter on the same model is enough |
| Micro throttled on all 3 attempts (requests 1 and 2) | Fallback | The next target in config.json answers |
| Micro still down on request 3 | Circuit breaker | After 2 failed requests Micro is skipped for 30 s, then one trial call |
| Both models down (unit test only) | Graceful degradation | The caller gets an honest busy message |
| ValidationException (unit test only) | None, fails at once | A retry would give the same error |

## Bugs I fixed

- `not self.opened_at` treated time 0.0 as a closed circuit. I compare with `None` now.
- `self.clock` was not called, and `>` missed the exact cooldown boundary. It is `self.clock()` and `>=` now.
- I misspelled `InternalServerException`, and no test caught it.
- An IDE auto-import pulled my Lesson 1 script into router.py.

## Decision

The router meets the criteria: 6 of 6 tests pass, it fails over on ThrottlingException, and a second Region answered. Before production I would keep the breaker state in DynamoDB, to ensure a consistent routing strategy across instances.

## Risks and limits

- The failures were injected. I have not seen a real Bedrock throttle in this lab.
- I did not measure latency, so the delay added by 3 attempts and backoff is unknown.
- The breaker keeps its state in process memory. With several Lambda instances the state is not shared, so behaviour is inconsistent: one instance skips the failing model while the others keep calling it.
