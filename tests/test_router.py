from mlproxy_py.router import ModelRouter


def test_choose_backend():
    r = ModelRouter()
    r.register_model("m", ["http://a", "http://b"])
    b = r.choose_backend("m")
    assert b is not None
