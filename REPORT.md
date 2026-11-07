# DA3408 AIOps Lab - Assignment 5 - Report

## Part A: REST Service
### 1. Load Test Results
| concurrency | requests |   rps | p50_ms | p95_ms | p99_ms | errors | replicas |    versions |
|-------------|----------|-------|--------|--------|--------|--------|----------|-------------|
|           1 |      436 | 109.0 |    9.2 |   10.0 |   11.6 |      0 |        1 | {'v1': 436} |
|           2 |      584 | 146.0 |   13.6 |   17.5 |   19.7 |      0 |        1 | {'v1': 584} |
|           4 |      621 | 155.2 |   25.3 |   37.3 |   44.9 |      0 |        1 | {'v1': 621} |
|           8 |      670 | 167.5 |   47.1 |   70.5 |   79.2 |      0 |        1 | {'v1': 670} |
|          16 |      688 | 172.0 |   89.2 |  145.9 |  193.8 |      0 |        1 | {'v1': 688} |

The above results can be cross-checked from [partA/loadtest_results.json](partA/loadtest_results.json)  
Note that generating the json file using `load_test.py` may give varying results every time.

*Not tested: Performance at concurrency other than 1, 2, 4, 8, 16*

### 2. Saturation Point and Service Capacity
Since p95 $\leq$ 80 ms is satisfied up till 8 concurrent requests, but 16 concurrent requests exceed this limit, we know that the saturation point lies somewhere between 8 and 16. Since we were only asked to run load tests for concurrency 1, 2, 4, 8, 16, I did not run the load test for any concurrencies between 8 and 16. Hence I **linearly interpolate** concurrencies between 8 and 16 to find the concurrency at which p95 = 80 ms (saturation point).

**Saturation concurrency $\approx$ 9**  
**Service capacity at SLO p95 $\leq$ 80 ms $\approx$ 168.07 rps**

### 3. Batching
I used p50_ms for measuring latency. I made 3 measurements and am reporting their average to account for time irregularities induced by my system.

**Batch size 1**: avg p50 = 9.3 ms $\implies$ cost per row = **9.3 ms/row**  
**Batch size 100**: avg p50 = 11.0 ms $\implies$ cost per row = **0.11 ms/row**

Thus a batch size of 100 reduces cost per row by **98.82%**  
This phenonmenon is observed because ridge regression (v1 of the eta predictor model) vectorizes batches to predict outputs in parallel. Hence, we can get predictions for multiple rows in one shot with minimal overhead.

### 4. Doubling capacity
Add a `--workers 2` argument while starting the app using `uvicorn` to use 2 CPU cores instead of 1 (default).  
This approximately doubles the serving capacity, especially for higher concurrencies.

### 5. Why p95/p99 instead of mean?
p95/p99 captures the app's worst-case performance. Average measures like mean/median are dominated by the majority latencies which are relatively smaller and hide the worst case latencies faced by users.

## Part B: MLflow: registry, gate and shadow

### B1. MLFlow Registry Table
![Model Registry Screenshot](images/registry.png)

### B2. Gate Output
Candidate can be promoted to production (min_rel_gain=0.03)  
Candidate is not fit to be promoted (min_rel_gain=0.60)

The output is visible at [partB/gate_output.txt](partB/gate_output.txt)

### B3. Shadow Comparison
(i) Mean absolute difference: 9.48 mins  
(ii) Requests differing by > 10 mins: 35.0%  
(iii) Prod p95 latency: 12.52 ms, Candidate p95 latency: 14.44 ms

The output is visible at [partB/shadow_output.txt](partB/shadow_output.txt)

Although the candidate passes the promotion gate test for min_rel_gain=0.03, the fact that the mean absolute difference is 9.48 mins and that 35% of the requests have > 10 mins difference denotes a significant change in model behaviour. This may be bad if not tested on other experiments. Hence, my verdict is to **NOT to promote**.

Why does moving an alias not change what an already running server returns?  
An MLFlow server loads a model artifact into its memory only once at startup, hence moving an MLFlow alias does not alter what an already running server returns.

What are two ways a running service could pick up the new version without dropping requests?  
1) Use a blue-green deployment where traffic is dynamically balanced at the load balancer level only after the container is fully up.
2) Implement dynamic reloading within the application itself, where a background thread polls the registry and swaps the model reference while temporarily holding incoming requests.

## Part C: Ray Serve: a sticky canary
### C3. Short Answers
1. *Why not Python's built-in `hash()`?*  
    Python's built-in `hash()` uses a random salt that changes every time a new python process starts. So if a Ray router replica crashes and restarts or if traffic hits a different worker, the hash for the same customer changes and breaks the stickiness.
2. *Why stickiness matters?*  
    - **For the product**: A customer repeatedly checking app shouldn't suddenly see ETA algorithm suddenly changing and causing irregularities in the expected delivery time.
    - **For the experiment**: If a customer has unexpectedly seen both algorithms during training data curation, their behavorial data is polluted now and we cannot reliably test the performance of the two models.
3. *Autoscaling parameters justification*  
    `target_ongoing_requests=5` ensures that the model scales up before latency spikes from queueing and maintains the target p95 latency.  
    `max_replicas=3` ensures that the maximum CPU usage is $0.5\times3 + 0.5 = 2$.  
    `delay` is not modeled explicitly as it depends on the host device.

## Part D: Smoke test and abort criteria
I would monitor the following 4 criteria on a rolling window of say 5 minutes to automatically halt the 10% canary rollout of v2 in production:
1. **Error rate spike**: HTTP 5xx rate spikes on candidate arm for more than say, 5%.
2. **Latency degradation**: p95 latency exceeds the default (say 80 ms).
3. **Model degradation**: The model's MAE (computed on the model's actual predictions once the ground truth value gets known) increases by say 25%.
4. **Resource saturation**: CPU utilisation of the candidate deployment replicas increases by over say 80%.

## Machine description
All experiments were done on an Ubuntu Linux machine with 16 GB ram and 16 cpu cores, although most experiments were run with 1 or 2 workers only, as specified in those parts itself.  
All reported results as based on what was tested on my machine. The numbers may vary on different machines.
