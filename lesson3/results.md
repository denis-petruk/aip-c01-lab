# Lesson 3 lab: ticket pipeline

Task: stop bad data before it reaches a model, format clean tickets for the Converse API, and keep the reason for every rejected ticket.

Criteria set before the run (from the lesson page): all 10 tests pass, 5 of the 11 sample tickets are quarantined, Nova answers the other 6.

Setup: Amazon Bedrock in us-east-1, Converse API, temperature 0, maxTokens 200. Nova Micro for text, table and chat tickets, Nova Lite for the image ticket. Pipeline order: normalize, validate, mask PII, batch gate. Tickets are invented.

## Results

| Check | Result |
| --- | --- |
| Unit tests (offline) | 10 of 10 pass |
| Dry run | 6 passed, 5 quarantined |
| Batch gate, min_pass_rate 0.9 | BatchRejected (6 of 11 passed), no model call |
| Real run | 6 of 6 answers are JSON, no code fences. Some are on one line, some are indented |
| T-08 input tokens, before and after cleaning | 163 and 64 (about 61% fewer) |

## Quarantine

| Ticket | Rule | Why |
| --- | --- | --- |
| T-02 | too_short | Only whitespace, empty after normalization |
| T-01 (second copy) | duplicate_id | The id was already accepted |
| T-06 | stale | Created 2024-02-01, the limit is 365 days |
| T-07 | unknown_kind | Audio. It needs Amazon Transcribe first, then it is a text ticket |
| T-10 | bad_image | TIFF is not an allowed image format |

## What would do this in AWS

| My function | In production |
| --- | --- |
| normalize_text | Lambda: deterministic code |
| validate | AWS Glue Data Quality rules (DQDL) |
| mask_pii | Amazon Comprehend DetectPiiEntities |
| check_gate | Code in the pipeline stops the batch; CloudWatch metrics and an alarm report it |
| chat_to_messages, build_request | Stay as code (for example in Lambda) and call Bedrock Converse |

## Bug I fixed

- `validate` read `ticket["date"]`, but the field is `created`. Three tests failed with KeyError.

## Decision

The pipeline meets the criteria. Before production I would move the steps to AWS services, called with boto3: normalization in Lambda, PII masking with Amazon Comprehend (`detect_pii_entities`), record rules in AWS Glue Data Quality, and a CloudWatch alarm on the share of rejected tickets. If quarantine grows, I would find the cause first and only then change the rules, not lower the threshold.

## Risks and limits

- Masking runs after validation, so a ticket that is only an email address passes the length rule and reaches the model as `[EMAIL]`.
- When the gate rejects a batch, the exception is raised before the metric line is printed, so an alarm on RecordsFailed would not see the worst case.
- The regex masks only emails and phone numbers, not names.
- To review again: `build_request` has no final `else`. Quarantine rejects unknown kinds today, but if a kind is added to the allowed list without a branch, the function fails with an unclear UnboundLocalError on `messages`. An explicit error naming the kind would be better.
