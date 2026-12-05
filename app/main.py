import asyncio
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

SERVICE_NAME = "k8s-gitops-lab"
APP_VERSION = os.getenv("APP_VERSION", "dev")
STARTUP_DELAY_SECONDS = float(os.getenv("STARTUP_DELAY_SECONDS", "0"))

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)


async def become_ready_after_delay(app: FastAPI) -> None:
    await asyncio.sleep(STARTUP_DELAY_SECONDS)
    app.state.ready = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ready = STARTUP_DELAY_SECONDS <= 0
    warm_up = None
    if not app.state.ready:
        warm_up = asyncio.create_task(become_ready_after_delay(app))
    yield
    app.state.ready = False
    if warm_up:
        warm_up.cancel()


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)


def route_template(request: Request) -> str:
    route = request.scope.get("route")
    return route.path if route else "unmatched"


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        path = route_template(request)
        REQUEST_COUNT.labels(request.method, path, str(status)).inc()
        REQUEST_DURATION.labels(request.method, path).observe(time.perf_counter() - started)


@app.get("/")
def root():
    return {"service": SERVICE_NAME, "version": APP_VERSION}


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz(response: Response):
    if not app.state.ready:
        response.status_code = 503
        return {"status": "not ready"}
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
