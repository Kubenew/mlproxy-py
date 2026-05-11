from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response


REQ_COUNT = Counter(
    "mlproxy_requests_total",
    "Total inference requests",
    ["model", "backend", "status"],
)

REQ_LATENCY = Histogram(
    "mlproxy_request_latency_seconds",
    "Inference request latency seconds",
    ["model", "backend"],
)

BACKEND_LATENCY = Gauge(
    "mlproxy_backend_latency_ms",
    "Observed backend latency (ms)",
    ["model", "backend"],
)


def metrics_response() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
