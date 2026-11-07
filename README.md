# DA3408 AIOps Lab - Assignment 5

## Instructions for running the code

### Setup

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python eta_data.py            # writes data/eta_train.csv, data/eta_fresh.csv, data/eta_v1.joblib, data/eta_v2.joblib
    python -c "import pandas as pd, eta_data; pd.read_csv('data/eta_fresh.csv')[eta_data.FEATURES].head(200).to_csv('data/eta_sample.csv', index=False)"

### Part A: REST Service

    uvicorn partA.eta_app:app                   # Start the app at 127.0.0.1:8000 (in a separate terminal)
    python -m pytest partA/test_eta_app.py      # Run unit tests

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

## Reference for evaluation (for TAs)
- A1) The FastAPI service with all the requirements has been implemented at [partA/eta_app.py](partA/eta_app.py)
- A2) 11 tests have been designed in [partA/test_eta_app.py](partA/test_eta_app.py)
- A3) Load test results stored in [partA/loadtest_results.json](partA/loadtest_results.json), experimental and conceptual questions answered in [REPORT.md](REPORT.md)

## LLM Usage Disclosure
Gemini was used significantly for coding since I am not very comfortable with FastAPI syntax. ChatGPT was used to resolve minor conceptual doubts. I take ownership of all code submitted and confirm that the report has been written by me only.