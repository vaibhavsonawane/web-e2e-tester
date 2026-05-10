from app.test_cases import get_test_cases


def test_get_test_cases_scoped_categories():
    cases = get_test_cases(["security", "forms"])
    categories = {case["category"] for case in cases}
    assert categories == {"security", "forms"}
