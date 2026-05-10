from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class TestCase:
    id: str
    category: str
    name: str
    steps: str
    expected_result: str
    severity: str


TEST_CASES: list[TestCase] = [
    TestCase("FUNC-001", "functionality", "Page load", "Open the URL.", "Page loads without errors.", "high"),
    TestCase("USA-001", "usability", "Title present", "Inspect head title.", "Title exists.", "medium"),
    TestCase("SEC-001", "security", "HTTPS enforced", "Open app URL.", "URL uses HTTPS.", "critical"),
    TestCase("COMP-001", "compatibility", "Cross-browser render", "Open app in selected browsers.", "Core page renders.", "medium"),
    TestCase("LINK-001", "links", "Broken links", "Crawl and request links.", "No 4xx/5xx internal links.", "high"),
    TestCase("FORM-001", "forms", "CSRF token", "Inspect forms for hidden csrf-like token.", "State-changing forms include CSRF protection.", "high"),
    TestCase("UNIT-001", "unit", "Pytest health", "Run pytest.", "Tests pass.", "medium"),
]


def get_test_cases(categories: list[str]) -> list[dict[str, str]]:
    selected = set(categories)
    return [asdict(case) for case in TEST_CASES if case.category in selected]
