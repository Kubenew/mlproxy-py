from __future__ import annotations

import asyncio
import typer
import uvicorn

from .config import load_config
from .router import ModelRouter
from .healthcheck import loop as healthcheck_loop
from .app import create_app

app = typer.Typer(help="mlproxy-py - QoS-aware ML inference reverse proxy")


@app.command()
def run(config: str = typer.Option(..., "--config", "-c", help="Path to YAML config file")):
    cfg = load_config(config)

    router = ModelRouter()
    for model, pool_cfg in cfg.models.items():
        router.register_model(model, [b.url for b in pool_cfg.backends])

    host, port = "0.0.0.0", 7000
    if ":" in cfg.listen:
        host, port_str = cfg.listen.split(":", 1)
        port = int(port_str)

    app_instance = create_app(
        router=router,
        model_cfg=cfg.models,
        metrics_enabled=cfg.metrics.enabled,
        metrics_path=cfg.metrics.path,
    )

    loop = asyncio.get_event_loop()
    if cfg.healthcheck.enabled:
        loop.create_task(
            healthcheck_loop(
                router=router,
                interval_seconds=cfg.healthcheck.interval_seconds,
                timeout_seconds=cfg.healthcheck.timeout_seconds,
                path=cfg.healthcheck.path,
            )
        )

    uvicorn.run(app_instance, host=host, port=port)


if __name__ == "__main__":
    app()
