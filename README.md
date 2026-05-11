# mlproxy-py

**mlproxy-py** is a minimal ML inference reverse proxy with QoS-aware routing.

Designed for LLM / ML inference workloads where routing decisions should be based on:
- latency
- SLA targets
- backend health
- queue depth
- batching potential

## MVP Features
- Reverse proxy for JSON inference requests
- Backends grouped into model pools
- SLA-aware routing (choose lowest latency backend)
- Optional micro-batching (collect requests for N ms)
- Prometheus metrics

## Quickstart

### Install (dev)
```bash
pip install -e .
```

### Run proxy
```bash
mlproxy run -c examples/config.yml
```

### Send request
```bash
curl -X POST http://localhost:7000/infer/modelA \
  -H "Content-Type: application/json" \
  -d '{"text":"hello"}'
```

## Config
See `examples/config.yml`

## Roadmap
- Token-level streaming proxy
- Dynamic autoscaling hooks
- A/B routing, canary rollout
- Adaptive batching for LLMs
- Per-tenant rate limits
