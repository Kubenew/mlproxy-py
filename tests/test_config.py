
from mlproxy_py.config import load_config, BatchingConfig


def test_load_config(tmp_path):
    cfg_file = tmp_path / "config.yml"
    cfg_file.write_text("""
listen: "0.0.0.0:8000"
models:
  modelA:
    sla_ms: 500
    backends:
      - url: "http://localhost:8001"
metrics:
  enabled: true
  path: "/metrics"
healthcheck:
  enabled: true
  interval_seconds: 10
""")
    cfg = load_config(str(cfg_file))
    assert cfg.listen == "0.0.0.0:8000"
    assert "modelA" in cfg.models
    assert len(cfg.models["modelA"].backends) == 1
    assert cfg.models["modelA"].backends[0].url == "http://localhost:8001"
    assert cfg.models["modelA"].sla_ms == 500
    assert cfg.healthcheck.interval_seconds == 10


def test_load_config_defaults(tmp_path):
    cfg_file = tmp_path / "config.yml"
    cfg_file.write_text("models:\n  m:\n    backends:\n      - url: http://localhost:8001\n")
    cfg = load_config(str(cfg_file))
    assert cfg.listen == "0.0.0.0:7000"
    assert cfg.metrics.enabled is True
    assert cfg.healthcheck.interval_seconds == 5


def test_load_config_empty(tmp_path):
    cfg_file = tmp_path / "config.yml"
    cfg_file.write_text("")
    cfg = load_config(str(cfg_file))
    assert cfg.listen == "0.0.0.0:7000"
    assert len(cfg.models) == 0


def test_load_config_missing_file():
    import pytest
    with pytest.raises(FileNotFoundError):
        load_config("/nonexistent/config.yml")


def test_batching_config_defaults():
    b = BatchingConfig()
    assert b.enabled is False
    assert b.max_batch_size == 8
    assert b.max_wait_ms == 20
