# DA3408 AIOps Lab - Assignment 5

## Instructions for running the code

### Setup

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python eta_data.py            # writes data/eta_train.csv, data/eta_fresh.csv, data/eta_v1.joblib, data/eta_v2.joblib
    python -c "import pandas as pd, eta_data; pd.read_csv('data/eta_fresh.csv')[eta_data.FEATURES].head(200).to_csv('data/eta_sample.csv', index=False)"

### Part A: REST Service

    uvicorn partA.eta_app:app                   # Start the app at 127.0.0.1:8000 (in a separate terminal)
    pytest partA/test_eta_app.py                # Run unit tests

    # 1. Run load test
    python load_test.py --url http://localhost:8000/v1/models/eta:predict \
                        --concurrency 1 2 4 8 16 \
                        --duration 4 \
                        --out partA/loadtest_results.json

    # 3. Test batch size effects
    python load_test.py -- url http://localhost:8000/v1/models/eta:predict \
                        -- concurrency 1 \
                        -- batch <batch-size-to-be-tested>

    # 4. Double capacity on this device
    uvicorn partA.eta_app:app --workers 2

### Part B: MLflow: registry, gate and shadow

    mlflow server --backend-store-uri sqlite:///mlflow.db       # Start mlflow server
    python partB/eta_mlflow.py                                  # Register models and decide promotion of cand
    pytest partB/test_gate.py                                   # Test decide() function

    # Serve models
    mlflow models serve -m "models:/eta-model@prod" -p 5101 --env-manager local
    mlflow models serve -m "models:/eta-model@candidate" -p 5102 --env-manager local

    python partB/shadow_eta.py                                  # Shadow comparison

### Part C: Ray Serve: a sticky canary

    python partC/verify_ray.py                                  # Verify that eta_ray.py works as expected

### Part D: Smoke test and abort criteria

    # Start the app from Part A
    uvicorn partA.eta_app:app

    # Run smoke test
    python partD/smoke_eta.py --url http://localhost:8000/v1/models/eta:predict --expect-version v1 --max-p95-ms <max-p95-based-on-your-device>


## Reference for evaluation (for TAs)
- A1) The FastAPI service with all the requirements has been implemented at [partA/eta_app.py](partA/eta_app.py).
- A2) 11 tests have been designed in [partA/test_eta_app.py](partA/test_eta_app.py).
- A3) Load test results stored in [partA/loadtest_results.json](partA/loadtest_results.json), experimental and conceptual questions answered in [REPORT.md](REPORT.md).
- B1) The custom pyfunc implementation is done in [partB/eta_mlflow.py](partB/eta_mlflow.py) satisfying all reuirements. The MLFlow registry table has been attached in [REPORT.md](REPORT.md).
- B2) `decide()` and `promotion_gate()` functions have been implemented in [partB/eta_mlflow.py](partB/eta_mlflow.py), 6 boundary-aware tests have been designed in [partB/test_gate.py](partB/test_gate.py) and the outputs are logged in [partB/gate_output.txt](partB/gate_output.txt).
- B3) Identical requests to both models are sent using [partB/shadow_eta.py](partB/shadow_eta.py), its outputs are logged in [partB/shadow_output.txt](partB/shadow_output.txt) and the conceptual questions have been answered in [REPORT.md](REPORT.md).
- C1) The app with all the requirements is implemented in [partC/eta_ray.py](partC/eta_ray.py).
- C2) The verification script is designed in [partC/verify_ray.py](partC/verify_ray.py) for the end-to-end verification of starting the app and running all 5 checks on it.
- C3) Short answers are answered in [REPORT.md](REPORT.md).
- D1) 5 tests designed in [partD/smoke_eta.py](partD/smoke_eta.py) and abort criteria answered in [REPORT.md](REPORT.md).

The video recording of the entire working demo is available [here](https://drive.google.com/file/d/1C4vMTzb8_-HbSPi-q6O2j5UbtHLGEZzY/view?usp=drive_link).

## LLM Usage Disclosure
Gemini was used significantly for coding since I am not very comfortable with FastAPI syntax. ChatGPT was used to resolve minor conceptual doubts. I take ownership of all code submitted and confirm that the report has been written by me only.