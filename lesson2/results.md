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

```
[paste the output of python demo.py]
```

## Which layer handled each failure

| Failure | Layer (retry, breaker, fallback, degradation) | Why |
| --- | --- | --- |
| One short throttle, the next attempt works | [your answer] | [your answer] |
| Micro throttled on all 3 attempts (requests 1 and 2) | [your answer] | [your answer] |
| Micro still down on request 3 | [your answer] | [your answer] |
| Both models down (unit test only) | [your answer] | [your answer] |
| ValidationException (unit test only) | [your answer] | [your answer] |

## Bugs I fixed

- `not self.opened_at` treated time 0.0 as a closed circuit. I compare with `None` now.
- `self.clock` was not called, and `>` missed the exact cooldown boundary. It is `self.clock()` and `>=` now.
- I misspelled `InternalServerException`, and no test caught it.
- An IDE auto-import pulled my Lesson 1 script into router.py.

## Decision

[Does the router meet the criteria? What would you change before production, and why?]

## Risks and limits

- The failures were injected. I have not seen a real Bedrock throttle in this lab.
- I did not measure latency, so the delay added by 3 attempts and backoff is unknown.
- [Add one of your own. Hint: where does the breaker keep its state, and what happens with several Lambda instances?]
