# Lesson 1 lab: model benchmark PoC

Task: summarize a job posting in 5 bullet points. Criteria set before the run: p50 latency under 3000 ms, quality at least 4 of 5, pick the cheapest model that passes.

Setup: Amazon Bedrock, us-east-1, Converse API, temperature 0, maxTokens 400, 5 runs per model, one real posting (Soneil Spark, AI/ML Embedded Engineer).

| Model | p50 latency | Avg cost per call | Truncated | Quality (1-5) | Passes? |
| --- | --- | --- | --- | --- | --- |
| nova-pro | 2751 ms | $0.001304 | 0/5 | 5 (to confirm) | latency barely |
| nova-lite | 1865 ms | $0.000127 | 0/5 | 3 (to confirm) | no, quality |
| nova-micro | 939 ms | $0.000061 | 0/5 | 5 (to confirm) | yes |

Quality rubric (4 checks): facts correct, key fields present (role, company, requirements, pay, benefits), exactly 5 bullets, concise and readable.

## Decision
I pick Nova Micro. It is the cheapest model that meets both criteria: p50 939 ms and quality 5 of 5. Pro gives similar quality but costs about 21x more and is about 2.9x slower, with only about 250 ms of margin under the 3 s limit. Lite is the most detailed on technical skills but omits the company name, pay and benefits, and nests 11 sub-bullets under 5 headings, so it fails the key fields check.

## Risks and limits
- One posting and 5 runs, so p50 is rough and p95 is unknown.
- Quality scores are subjective and from one person.
- Temperature 0 did not make outputs identical across runs (seen with Nova Pro).
- Micro has less technical depth than Lite (protocols and debug tools are not listed).
- In an earlier test Micro followed an injected instruction. Job text is untrusted input, so production needs guardrails.
- Earlier quality scores were invalid because the models had no posting text (Pro and Micro hallucinated). I re-scored after fixing the input.