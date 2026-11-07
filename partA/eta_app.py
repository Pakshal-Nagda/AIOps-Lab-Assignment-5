import os
import uuid
import time
import joblib
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, conlist, model_validator
from prometheus_client import Counter, Histogram, generate_latest
import pandas as pd

app = FastAPI()

model_path = os.getenv("ETA_MODEL", "data/eta_v1.joblib")
bundle = joblib.load(model_path)
model = bundle["model"]
model_version = bundle.get("version", "v1")
features_cols = bundle.get("feature_columns", ["distance_km", "n_stops", "hour", "weekday", "traffic_index", "rain", "weight_kg"])

REQUEST_COUNT = Counter("eta_requests_total", "Total requests", ["path", "status"])
REQUEST_LATENCY = Histogram("eta_request_latency_seconds", "Request latency", ["path"])

class Instance(BaseModel):
    distance_km: float = Field(..., ge=0.1, le=500.0)
    n_stops: int = Field(..., ge=1, le=60)
    hour: int = Field(..., ge=0, le=23)
    weekday: int = Field(..., ge=0, le=6)
    traffic_index: float = Field(..., ge=0.0, le=1.0)
    rain: int = Field(..., ge=0, le=1)
    weight_kg: float = Field(..., gt=0.0, le=1000.0)

    @model_validator(mode='after')
    def check_infeasible(self):
        if self.distance_km > 150 and self.n_stops > 20:
            raise ValueError("infeasible")
        return self

class PredictRequest(BaseModel):
    instances: conlist(Instance, min_length=1, max_length=500)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    
    req_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.req_id = req_id
    
    start_time = time.time()
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception as e:
        status = 500
        response = Response(status_code=500)
    finally:
        latency = time.time() - start_time
        REQUEST_COUNT.labels(path=request.url.path, status=status).inc()
        REQUEST_LATENCY.labels(path=request.url.path).observe(latency)
        
    response.headers["X-Request-ID"] = req_id
    return response

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [{"field": err["loc"][-1] if err["loc"] else "body", "msg": err["msg"]} for err in exc.errors()]
    return Response(
        content='{"error": "validation_failed", "details": ' + str(details).replace("'", '"') + ', "request_id": "' + getattr(request.state, 'req_id', '') + '"}',
        status_code=422,
        media_type="application/json"
    )

@app.get("/healthz")
def healthz():
    return {"status": "ok", "model_version": model_version}

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")

@app.post("/v1/models/eta:predict")
def predict(req: PredictRequest, request: Request):
    try:
        df = pd.DataFrame([inst.model_dump() for inst in req.instances])[features_cols]
        preds = model.predict(df)
        preds = [round(float(p), 1) for p in preds]
        return {"predictions": preds, "model_version": model_version, "request_id": request.state.req_id}
    except Exception:
        raise HTTPException(status_code=500, detail="Internal Server Error")
