from __future__ import annotations

from typing import Dict, List

import yaml
from pydantic import BaseModel, Field


class BackendConfig(BaseModel):
    url: str


class BatchingConfig(BaseModel):
    enabled: bool = False
    max_batch_size: int = 8
    max_wait_ms: int = 20


class ModelPoolConfig(BaseModel):
    sla_ms: int = 300
    batching: BatchingConfig = Field(default_factory=BatchingConfig)
    backends: List[BackendConfig] = Field(default_factory=list)


class MetricsConfig(BaseModel):
    enabled: bool = True
    path: str = "/metrics"


class HealthcheckConfig(BaseModel):
    enabled: bool = True
    interval_seconds: int = 5
    timeout_seconds: int = 2
    path: str = "/health"


class AppConfig(BaseModel):
    listen: str = "0.0.0.0:7000"
    models: Dict[str, ModelPoolConfig] = Field(default_factory=dict)
    metrics: MetricsConfig = Field(default_factory=MetricsConfig)
    healthcheck: HealthcheckConfig = Field(default_factory=HealthcheckConfig)


def load_config(path: str) -> AppConfig:
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return AppConfig.model_validate(raw)
