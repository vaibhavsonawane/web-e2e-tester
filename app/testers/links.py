from __future__ import annotations

from urllib.parse import urlparse

import httpx

from app.crawler import crawl_site
from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult


def classify_status(status_code: int) -> str:
    if status_code == 0:
        return "timeout"
    if 200 <= status_code < 300:
        return "2xx"
    if 300 <= status_code < 400:
        return "3xx"
    if 400 <= status_code < 500:
        return "4xx"
    if status_code >= 500:
        return "5xx"
    return "unknown"


def classify_link_scope(base_url: str, target_url: str) -> str:
    return "internal" if urlparse(base_url).netloc == urlparse(target_url).netloc else "external"


def run_links_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del run_dir
    crawl = crawl_site(
        start_url=str(request.application_url),
        max_depth=request.crawl_depth,
        max_pages=request.max_pages,
        paths_to_skip=request.paths_to_skip,
    )
    results: list[TestResult] = []

    for link in crawl["links"]:
        target = str(link["target"])
        source = str(link["source"])
        scope = classify_link_scope(str(request.application_url), target)
        try:
            code = httpx.get(target, timeout=8, follow_redirects=True).status_code
        except httpx.HTTPError:
            code = 0
        bucket = classify_status(code)
        is_broken = bucket in {"4xx", "5xx", "timeout"}
        results.append(
            TestResult(
                category="links",
                name=f"Link check: {target}",
                status="fail" if is_broken else "pass",
                severity="medium" if is_broken else "low",
                details=f"Scope={scope}, status class={bucket}, status={code}, source={source}",
                evidence=Evidence(url=target, snippet=f"source: {source}"),
                suggested_fix=get_fix("broken_link"),
            )
        )

    if not results:
        results.append(
            TestResult(
                category="links",
                name="Link discovery",
                status="info",
                severity="low",
                details="No links discovered within configured crawl limits.",
                evidence=Evidence(url=str(request.application_url)),
                suggested_fix=get_fix("broken_link"),
            )
        )

    return results
