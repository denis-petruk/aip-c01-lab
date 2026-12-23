import json
import sys
import time
from collections import Counter
from pathlib import Path

import boto3

import pipeline as p


def emf_line(passed: int, failed: int) -> str:
    """CloudWatch embedded metric format. Printed inside Lambda, this log line becomes two metrics."""
    return json.dumps({
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [{
                "Namespace": "AipC01Labs",
                "Dimensions": [["Pipeline"]],
                "Metrics": [{"Name": "RecordsPassed", "Unit": "Count"}, {"Name": "RecordsFailed", "Unit": "Count"}],
            }],
        },
        "Pipeline": "ticket-triage",
        "RecordsPassed": passed,
        "RecordsFailed": failed,
    })


def ask(client, ticket: dict) -> None:
    response = client.converse(**p.build_request(ticket))
    text = response["output"]["message"]["content"][0]["text"]
    print(f"\n{ticket['id']} ({ticket['kind']}), input tokens: {response['usage']['inputTokens']}\n{text}")


tickets = [json.loads(line) for line in Path("data/tickets.jsonl").read_text(encoding="utf-8").splitlines()]
clean, quarantine = p.process_batch(tickets, p.load_rules())

with open("quarantine.jsonl", "w", encoding="utf-8") as f:
    for item in quarantine:
        f.write(json.dumps(item) + "\n")
print(f"passed {len(clean)}, quarantined {len(quarantine)}:", dict(Counter(r for q in quarantine for r in q["failed"])))
print(emf_line(len(clean), len(quarantine)))

if "--dry" not in sys.argv:
    bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
    if "--compare" in sys.argv:
        print("\nT-08 before cleaning, then after")
        ask(bedrock, next(t for t in tickets if t["id"] == "T-08"))
        ask(bedrock, next(t for t in clean if t["id"] == "T-08"))
    else:
        for ticket in clean:
            ask(bedrock, ticket)
