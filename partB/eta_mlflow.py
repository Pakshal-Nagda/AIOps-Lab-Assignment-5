import os, sys
import time
import joblib
import mlflow
import pandas as pd
import numpy as np
from mlflow.models.signature import infer_signature
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import eta_data

class EtaModelWrapper(mlflow.pyfunc.PythonModel):
    def load_context(self, context):
        self.bundle = joblib.load(context.artifacts["model_path"])
        self.model = self.bundle["model"]
        self.version = self.bundle.get("version", "unknown")
        self.cols = self.bundle.get("feature_columns", [])

    def predict(self, context, model_input: pd.DataFrame):
        preds = self.model.predict(model_input[self.cols])
        return pd.DataFrame({
            "eta_minutes": np.round(preds, 1),
            "model_version": self.version
        })

def decide(prod, cand, min_rel_gain=0.03, max_p95_ms=10.0, max_slice_regression=0.05):
    overall_improvement = (prod["mae"] - cand["mae"]) / prod["mae"]
    gain_ok = overall_improvement >= min_rel_gain
    latency_ok = cand["p95_ms"] <= max_p95_ms
    rush_diff = cand["mae_rush"] - prod["mae_rush"]
    rain_diff = cand["mae_rain"] - prod["mae_rain"]
    slice_ok = (rush_diff <= max_slice_regression) and (rain_diff <= max_slice_regression)
    
    promote = bool(gain_ok and latency_ok and slice_ok)
    return {
        "criteria": {
            "gain_ok": gain_ok,
            "latency_ok": latency_ok,
            "slice_ok": slice_ok
        },
        "promote": promote
    }

def promotion_gate(**thresholds):
    df = eta_data.make_data(2000, seed=99)
    prod_model = mlflow.pyfunc.load_model("models:/eta-model@prod")
    cand_model = mlflow.pyfunc.load_model("models:/eta-model@candidate")
    
    def evaluate(m, df):
        preds = m.predict(df.drop("eta_minutes", axis=1))["eta_minutes"]
        mae = np.mean(np.abs(preds - df["eta_minutes"]))
        rush_mask = df["hour"].isin([7, 8, 9, 16, 17, 18, 19])
        mae_rush = np.mean(np.abs(preds[rush_mask] - df.loc[rush_mask, "eta_minutes"]))
        rain_mask = df["rain"] == 1
        mae_rain = np.mean(np.abs(preds[rain_mask] - df.loc[rain_mask, "eta_minutes"]))

        latencies = []
        for i in range(200):
            start = time.time()
            m.predict(df.drop("eta_minutes", axis=1).iloc[[i]])
            latencies.append((time.time() - start) * 1000)
        p95_ms = np.percentile(latencies, 95)
        return {"mae": mae, "mae_rush": mae_rush, "mae_rain": mae_rain, "p95_ms": p95_ms}
        
    return decide(evaluate(prod_model, df), evaluate(cand_model, df), **thresholds)

def register():
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("swiftparcel-eta")
    
    # Generate a tiny dataset just for the signature and input example
    sample_data = eta_data.make_data(5, seed=42)
    sample_input = sample_data[eta_data.FEATURES]
    sample_output = sample_data[["eta_minutes"]]
    signature = infer_signature(sample_input, sample_output)
    
    for v_name, file_name, alias in [("v1", "data/eta_v1.joblib", "prod"), ("v2", "data/eta_v2.joblib", "candidate")]:
        with mlflow.start_run():
            mlflow.pyfunc.log_model(
                artifact_path="model",
                python_model=EtaModelWrapper(),
                artifacts={"model_path": file_name},
                registered_model_name="eta-model",
                signature=signature,
                input_example=sample_input,
                pip_requirements=["scikit-learn", "pandas", "joblib"]
            )
            client = mlflow.client.MlflowClient()
            model_version = client.get_latest_versions("eta-model", stages=["None"])[0].version
            client.set_registered_model_alias("eta-model", alias, model_version)

if __name__ == '__main__':
    register()
    with open("partB/gate_output.txt", 'w') as f:
        for gain in [0.03, 0.6]:
            if promotion_gate(min_rel_gain=gain)["promote"]:
                f.write(f"Candidate can be promoted to production (min_rel_gain={gain:.2f})\n")
                print(f"Candidate can be promoted to production (min_rel_gain={gain:.2f})")
            else:
                f.write(f"Candidate is not fit to be promoted (min_rel_gain={gain:.2f})\n")
                print(f"Candidate is not fit to be promoted (min_rel_gain={gain:.2f})")
