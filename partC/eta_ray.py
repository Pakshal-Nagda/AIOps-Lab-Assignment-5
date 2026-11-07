import joblib
import time
import hashlib
import pandas as pd
from typing import List, Dict, Any
from fastapi import FastAPI, Request
from ray import serve

app = FastAPI()

@serve.deployment(num_replicas=2, ray_actor_options={"num_cpus": 0.5})
class EtaModelProd:
    def __init__(self):
        self.bundle = joblib.load("data/eta_v1.joblib")
        self.model = self.bundle["model"]
        self.cols = self.bundle["feature_columns"]

    def __call__(self, instances: List[Dict]) -> List[float]:
        df = pd.DataFrame(instances)[self.cols]
        return [round(float(p), 1) for p in self.model.predict(df)]

@serve.deployment(autoscaling_config={"min_replicas": 1, "max_replicas": 3, "target_ongoing_requests": 5}, ray_actor_options={"num_cpus": 0.5})
class EtaModelCand:
    def __init__(self):
        self.bundle = joblib.load("data/eta_v2.joblib")
        self.model = self.bundle["model"]
        self.cols = self.bundle["feature_columns"]

    def __call__(self, instances: List[Dict]) -> List[float]:
        df = pd.DataFrame(instances)[self.cols]
        return [round(float(p), 1) for p in self.model.predict(df)]

@serve.deployment(ray_actor_options={"num_cpus": 0.5})
@serve.ingress(app)
class EtaRouter:
    def __init__(self, prod_handle, cand_handle, weight: float, extra_work_ms: float):
        self.prod_handle = prod_handle
        self.cand_handle = cand_handle
        self.weight = weight
        self.extra_work_ms = extra_work_ms

    def _get_arm(self, customer_id: str, beta_header: str) -> str:
        if beta_header == "1":
            return "v2"
        h = int(hashlib.md5(customer_id.encode()).hexdigest(), 16)
        return "v2" if (h % 10000) / 10000.0 < self.weight else "v1"

    @app.post("/v1/models/eta:predict")
    async def predict(self, req: Request) -> Dict[str, Any]:
        body = await req.json()
        customer_id = body.get("customer_id", "default")
        instances = body.get("instances", [])
        
        arm = self._get_arm(customer_id, req.headers.get("X-Beta", "0"))
        if self.extra_work_ms > 0:
            time.sleep(self.extra_work_ms / 1000.0)
            
        handle = self.cand_handle if arm == "v2" else self.prod_handle
        predictions = await handle.remote(instances)
        return {"predictions": predictions, "arm": arm}

def build(weight=0.1, extra_work_ms=0.0):
    prod = EtaModelProd.bind()
    cand = EtaModelCand.bind()
    return EtaRouter.bind(prod, cand, weight, extra_work_ms)
