from app.testers.security import evaluate_security_headers


def test_evaluate_security_headers_missing_entries():
    missing = evaluate_security_headers({"x-frame-options": "DENY"})
    assert "content-security-policy" in missing
    assert "x-frame-options" not in missing
