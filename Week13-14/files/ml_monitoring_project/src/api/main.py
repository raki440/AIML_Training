"""Churn API.  Run: uvicorn src.api.main:app --reload   (docs at /docs)"""

import logging
import os
import socket
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from src.api import v1, v2
from src.api.logging_config import request_id_var, setup_logging
from src.api.metrics import LATENCY, REQUESTS
from src.api.service import ModelService
from src.train import MODEL_DIR

log = logging.getLogger("churn-api")


def create_app(model_dir=MODEL_DIR) -> FastAPI:
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.service = ModelService.load(model_dir)  # load once, at startup
        yield

    app = FastAPI(title="Churn API", version="2.0.0", lifespan=lifespan)

    @app.middleware("http")
    async def observe_requests(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request_id_var.set(request_id)
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        route = request.scope.get("route")
        path = route.path if route else "unmatched"  # route template keeps label values few
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Served-By"] = os.getenv("INSTANCE_NAME", socket.gethostname())
        if path != "/metrics":
            REQUESTS.labels(request.method, path, str(response.status_code)).inc()
            LATENCY.labels(request.method, path).observe(duration)
            log.info(
                "request",
                extra={
                    "event": "request",
                    "method": request.method,
                    "path": path,
                    "status": response.status_code,
                    "duration_ms": round(duration * 1000, 1),
                },
            )
        return response

    @app.get("/health")
    def health(request: Request):
        return {"status": "ok", "model_version": request.app.state.service.version}

    @app.get("/metrics", include_in_schema=True)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    app.include_router(v1.router)
    app.include_router(v2.router)
    return app


app = create_app()
