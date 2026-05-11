from mlproxy_py.router import ModelRouter


def test_choose_backend():
    r = ModelRouter()
    r.register_model("m", ["http://a", "http://b"])
    b = r.choose_backend("m")
    assert b is not None
    assert b.url in ("http://a", "http://b")


def test_choose_backend_nonexistent_model():
    r = ModelRouter()
    assert r.choose_backend("nonexistent") is None


def test_choose_backend_all_unhealthy():
    r = ModelRouter()
    r.register_model("m", ["http://a"])
    for b in r.pools["m"]:
        b.healthy = False
    assert r.choose_backend("m") is None


def test_choose_backend_picks_lowest_score():
    r = ModelRouter()
    r.register_model("m", ["http://slow", "http://fast"])
    pool = r.pools["m"]
    pool[0].last_latency_ms = 500
    pool[1].last_latency_ms = 50
    chosen = r.choose_backend("m")
    assert chosen.url == "http://fast"


def test_all_backends():
    r = ModelRouter()
    r.register_model("m1", ["http://a", "http://b"])
    r.register_model("m2", ["http://c"])
    all_b = r.all_backends()
    assert len(all_b) == 3


def test_register_overwrites_model():
    r = ModelRouter()
    r.register_model("m", ["http://a"])
    r.register_model("m", ["http://b"])
    assert len(r.pools["m"]) == 1
    assert r.pools["m"][0].url == "http://b"
