from app.testers.links import classify_link_scope, classify_status


def test_classify_status_buckets():
    assert classify_status(200) == "2xx"
    assert classify_status(302) == "3xx"
    assert classify_status(404) == "4xx"
    assert classify_status(503) == "5xx"
    assert classify_status(0) == "timeout"


def test_classify_link_scope():
    assert classify_link_scope("https://example.com", "https://example.com/about") == "internal"
    assert classify_link_scope("https://example.com", "https://other.com/page") == "external"
