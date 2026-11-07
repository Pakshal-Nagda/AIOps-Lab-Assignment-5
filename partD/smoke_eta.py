import argparse
import requests
import sys
import time

def smoke_test(url, expect_version, max_p95):
    base_payload = {"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]}
    
    # Check 1: Basic 200 OK and Latency
    start_time = time.time()
    res = requests.post(url, json=base_payload)
    latency_ms = (time.time() - start_time) * 1000
    if res.status_code != 200:
        print(f"Check 1 Failed: Expected 200 OK, got {res.status_code}")
        sys.exit(1)
        
    if latency_ms > max_p95:
        print(f"Check 1.5 Failed: Latency {latency_ms:.2f}ms exceeded max {max_p95}ms")
        sys.exit(1)

    # Check 2: Version Match
    data = res.json()
    if data.get("model_version") != expect_version:
        print(f"Check 2 Failed: Expected version {expect_version}, got {data.get('model_version')}")
        sys.exit(1)

    # Check 3: Invalid Input (422)
    invalid_payload = {"instances": [{"distance_km": 600, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]}
    if requests.post(url, json=invalid_payload).status_code != 422:
        print("Check 3 Failed: Invalid input did not return 422")
        sys.exit(1)

    # Check 4: Sanity 1 (Longer distance should not give shorter ETA)
    dist_payload = {"instances": [{"distance_km": 50, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]}
    pred_base = data["predictions"][0]
    pred_dist = requests.post(url, json=dist_payload).json()["predictions"][0]
    if pred_dist < pred_base:
        print(f"Check 4 Failed: Distance 50km ETA ({pred_dist}) < Distance 10km ETA ({pred_base})")
        sys.exit(1)

    # Check 5: Sanity 2 (Heavier traffic should not give shorter ETA)
    traffic_payload = {"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.9, "rain": 0, "weight_kg": 5}]}
    pred_traffic = requests.post(url, json=traffic_payload).json()["predictions"][0]
    if pred_traffic < pred_base:
        print(f"Check 5 Failed: Traffic 0.9 ETA ({pred_traffic}) < Traffic 0.5 ETA ({pred_base})")
        sys.exit(1)

    print("All 5 smoke tests passed successfully.")
    sys.exit(0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url")
    parser.add_argument("--expect-version", required=True)
    parser.add_argument("--max-p95-ms", type=float, default=80.0)
    args = parser.parse_args()
    
    smoke_test(args.url, args.expect_version, args.max_p95_ms)
