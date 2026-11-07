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
