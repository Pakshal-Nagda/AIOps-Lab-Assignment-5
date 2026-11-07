import requests
import uuid
import time
from ray import serve
import ray
from eta_ray import build

URL = "http://localhost:8000/v1/models/eta:predict"
payload_template = {"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]}

def run_checks():
    # Initialize local Ray with strictly 2 CPUs
    ray.init(num_cpus=2, ignore_reinit_error=True)
    
    print("Deploying app with weight 0.2...")
    serve.run(build(weight=0.2, extra_work_ms=0.0))
    
    ids = [str(uuid.uuid4()) for _ in range(1000)]
    arms_run1 = {}
    
    # (a) Check share is ~0.2
    for cid in ids:
        payload = payload_template.copy()
        payload["customer_id"] = cid
        res = requests.post(URL, json=payload).json()
        arms_run1[cid] = res["arm"]
    
    cand_share = list(arms_run1.values()).count("v2") / 1000.0
    print(f"(a) Candidate share (target 0.2): {cand_share}")
    assert 0.16 <= cand_share <= 0.24, "Share out of range"
    
    # (b) 200 customers get same arm on second call
    same_arm_count = 0
    for cid in ids[:200]:
        payload = payload_template.copy()
        payload["customer_id"] = cid
        res = requests.post(URL, json=payload).json()
        if res["arm"] == arms_run1[cid]:
            same_arm_count += 1
    print(f"(b) Consistent routing on second call: {same_arm_count}/200")
    assert same_arm_count == 200, "Stickiness broken"
    
    # (c) Redeploy identical app, verify stickiness
    print("Redeploying identical app...")
    serve.run(build(weight=0.2, extra_work_ms=0.0))
    same_arm_redeploy = sum(1 for cid in ids[:200] if requests.post(URL, json={"customer_id": cid, **payload_template}).json()["arm"] == arms_run1[cid])
    print(f"(c) Consistent routing after redeploy: {same_arm_redeploy}/200")
    assert same_arm_redeploy == 200, "Stickiness broken across redeploys"
    
    # (d) Upgrade weight to 0.5, ensure v2 customers stay v2
    print("Upgrading weight to 0.5...")
    serve.run(build(weight=0.5, extra_work_ms=0.0))
    kept_cand = 0
    original_cand_users = [cid for cid, arm in arms_run1.items() if arm == "v2"]
    for cid in original_cand_users:
        if requests.post(URL, json={"customer_id": cid, **payload_template}).json()["arm"] == "v2":
            kept_cand += 1
    print(f"(d) Original candidate users kept on candidate: {kept_cand}/{len(original_cand_users)}")
    assert kept_cand == len(original_cand_users), "A candidate user was downgraded to prod"
    
    # (e) Header override
    beta_count = sum(1 for cid in ids[:50] if requests.post(URL, json={"customer_id": cid, **payload_template}, headers={"X-Beta": "1"}).json()["arm"] == "v2")
    print(f"(e) Header override successful: {beta_count}/50")
    assert beta_count == 50, "Header override failed"

    print("All checks done. eta_ray.py works as intended.")

if __name__ == "__main__":
    run_checks()
