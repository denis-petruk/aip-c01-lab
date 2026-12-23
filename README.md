# AIP-C01 labs

I am preparing for the AWS Certified Generative AI Developer - Professional exam (AIP-C01). Reading alone is not enough for me, so I sit down, build a small lab for each lesson and try to figure out how things work. This repo is where that work goes.

I am taking this exam because I want to build agentic systems, and to learn that through real practice.

## Lesson 1: model benchmark

I compared Nova Pro, Lite and Micro on one task: summarize a job posting in 5 bullets. I picked Nova Micro, with p50 latency of 939 ms and an average cost of $0.000061 per call. This was one posting and 5 runs per model, and the quality scores are my own and not yet confirmed, so I treat it as a rough result.

## Lesson 2: model router with failover

A router that retries, switches to a second model and uses a circuit breaker. All 6 unit tests pass. When I injected throttling on Nova Micro, Nova Lite answered. I have not seen a real Bedrock throttle in this lab.

## Lesson 3: ticket pipeline

A pipeline that validates tickets, masks emails and phone numbers, and keeps a reason for every rejected one. The tickets are invented. All 10 tests pass. On one ticket, cleaning cut input tokens from 163 to 64.

## Running the tests

Lessons 2 and 3 have offline unit tests. You need Python and `boto3`. From the repo root:

```
(cd lesson2 && python -m unittest)
(cd lesson3 && python -m unittest)
```

The real runs call Amazon Bedrock, so they need an AWS account with model access.

## What comes next

Lesson 4: vector store solutions.
