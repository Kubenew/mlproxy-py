from mlproxy_py.backends import Backend


def test_score_default():
    b = Backend(url="http://localhost:8000")
    assert b.score() > 0


def test_score_latency():
    b = Backend(url="http://localhost:8000", last_latency_ms=100)
    assert b.score() == 100


def test_score_active_requests():
    b = Backend(url="http://localhost:8000", last_latency_ms=100, active_requests=2)
    assert b.score() == 100 + 2 * 5


def test_healthy_default():
    b = Backend(url="http://localhost:8000")
    assert b.healthy is True


def test_last_seen_default():
    import time
    b = Backend(url="http://localhost:8000")
    assert abs(b.last_seen - time.time()) < 1
