"""Measure POST-to-observation latency for the running producer and consumer."""

import argparse
import statistics
import time
from uuid import uuid4

import httpx

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--samples", type=int, default=10)
args = parser.parse_args()
if args.samples < 1:
    parser.error("--samples must be positive")

with httpx.Client(timeout=5, trust_env=False) as client:
    producer = "http://127.0.0.1:8000"
    consumer = "http://127.0.0.1:8001"
    health = client.get(f"{producer}/health").raise_for_status().json()
    consumer_health = client.get(f"{consumer}/health").raise_for_status().json()
    if health["broker"] != consumer_health["broker"]:
        raise SystemExit("Producer and consumer use different brokers")

    samples = []
    for _ in range(args.samples + 1):
        marker = uuid4().hex
        start = time.perf_counter()
        client.post(
            f"{producer}/notify/", json={"user_id": 100, "message": marker}
        ).raise_for_status()
        while True:
            result = client.get(f"{consumer}/notifications/").raise_for_status().json()
            if any(row["message"] == marker for row in result["notifications"]):
                samples.append((time.perf_counter() - start) * 1000)
                break
            if time.perf_counter() - start > 10:
                raise SystemExit(f"Timed out: {marker}")
            time.sleep(0.02)

    measurements = samples[1:]
    print(f"{health['broker']} n={len(measurements)}")
    print(f"median={statistics.median(measurements):.1f} ms")
    print(f"min={min(measurements):.1f} ms max={max(measurements):.1f} ms")
