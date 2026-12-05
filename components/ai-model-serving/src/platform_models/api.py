import secrets
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .middleware import BodyLimit
from .service import Prediction, Registry, ServingError, read_token
from .serving_v2 import RegistryV2


def create_app(root=".local/models", token_file=None):
    registry = Registry(root)
    registry_v2 = RegistryV2(registry)
    token = read_token(token_file or Path(root) / "api.key")
    app = FastAPI(
        title="Financial Platform Model Serving",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.registry = registry
    app.state.registry_v2 = registry_v2
    app.add_middleware(BodyLimit, max_bytes=65_536)

    def authorized(request):
        header = request.headers.get("authorization", "")
        kind, _, credential = header.partition(" ")
        if (
            kind.lower() != "bearer"
            or not credential.isascii()
            or len(credential) != 43
            or not secrets.compare_digest(credential, token)
        ):
            raise HTTPException(
                401, "Bearer credential required", headers={"WWW-Authenticate": "Bearer"}
            )

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid inference request"}, status_code=422)

    @app.exception_handler(ServingError)
    async def rejected(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @app.exception_handler(sqlite3.Error)
    async def unavailable(request, exc):
        return JSONResponse({"detail": "Model storage unavailable"}, status_code=503)

    @app.get("/health")
    def health():
        with registry.db.transaction() as db:
            db.execute("SELECT 1")
        return {"status": "ok", "component_id": 73}

    @app.get("/v1/models/{name}")
    def describe(name: str, request: Request):
        authorized(request)
        return registry.describe(name)

    @app.get("/metrics")
    def metrics(request: Request):
        authorized(request)
        return registry.metrics()

    @app.post("/v1/predict/{name}")
    def predict(name: str, body: Prediction, request: Request):
        authorized(request)
        return registry.predict(name, body)

    @app.get("/v2/models/{name}")
    def describe_v2(name: str, request: Request):
        authorized(request)
        return registry_v2.describe_v2(name)

    @app.post("/v2/predict/{name}")
    async def predict_v2(name: str, request: Request):
        authorized(request)
        payload = await request.json()
        return registry_v2.predict_v2(name, payload)

    return app
