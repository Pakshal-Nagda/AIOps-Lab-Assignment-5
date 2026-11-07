import pandas as pd
import requests
import time
import numpy as np
from eta_mlflow import promotion_gate

def run_shadow_test():
    df = pd.read_csv("data/eta_sample.csv")
    
    prod_url = "http://localhost:5101/invocations"
    cand_url = "http://localhost:5102/invocations"
    headers = {"Content-Type": "application/json"}
    
    prod_preds = []
    cand_preds = []
    prod_latencies = []
    cand_latencies = []
    
    for _, row in df.iterrows():
        # MLflow standard payload format
        payload = {
            "dataframe_split": {
                "columns": df.columns.tolist(),
                "data": [row.tolist()]
            }
        }
        
        # Test Prod
        start_prod = time.time()
        res_prod = requests.post(prod_url, json=payload, headers=headers).json()
        prod_latencies.append((time.time() - start_prod) * 1000)
        
        # Test Candidate
        start_cand = time.time()
        res_cand = requests.post(cand_url, json=payload, headers=headers).json()
        cand_latencies.append((time.time() - start_cand) * 1000)
        
        # Extract predictions (handling MLflow 2.x response format)
        p_prod = res_prod.get("predictions", res_prod)[0]["eta_minutes"]
        p_cand = res_cand.get("predictions", res_cand)[0]["eta_minutes"]
        
        prod_preds.append(p_prod)
        cand_preds.append(p_cand)
        
    # Calculate Metrics
    prod_preds = np.array(prod_preds)
    cand_preds = np.array(cand_preds)
    
    abs_diff = np.abs(prod_preds - cand_preds)
    mean_abs_diff = np.mean(abs_diff)
    pct_diff_gt_10 = np.mean(abs_diff > 10.0) * 100
    
    prod_p95 = np.percentile(prod_latencies, 95)
    cand_p95 = np.percentile(cand_latencies, 95)

    print(f"(i) Mean absolute difference: {mean_abs_diff:.2f} mins")
    print(f"(ii) Requests differing by > 10 mins: {pct_diff_gt_10:.1f}%")
    print(f"(iii) Prod p95 latency: {prod_p95:.2f} ms, Candidate p95 latency: {cand_p95:.2f} ms")

    with open('partB/shadow_output.txt', 'w') as f:
        f.write(f"(i) Mean absolute difference: {mean_abs_diff:.2f} mins\n")
        f.write(f"(ii) Requests differing by > 10 mins: {pct_diff_gt_10:.1f}%\n")
        f.write(f"(iii) Prod p95 latency: {prod_p95:.2f} ms, Candidate p95 latency: {cand_p95:.2f} ms\n")

if __name__ == "__main__":
    run_shadow_test()
