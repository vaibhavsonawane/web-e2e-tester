from __future__ import annotations

from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.crawler import crawl_site
from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult

DESTRUCTIVE_KEYWORDS = ("delete", "logout", "pay", "checkout")


def _is_destructive(action: str, text: str) -> bool:
    return any(k in f"{action} {text}".lower() for k in DESTRUCTIVE_KEYWORDS)


def run_forms_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del run_dir
    crawl = crawl_site(
        start_url=str(request.application_url),
        max_depth=min(request.crawl_depth, 1),
        max_pages=min(request.max_pages, 10),
        paths_to_skip=request.paths_to_skip,
    )
    pages = [str(page["url"]) for page in crawl["pages"] if int(page.get("status_code", 0)) < 400]
    results: list[TestResult] = []

    for page_url in pages:
        try:
            response = httpx.get(page_url, timeout=10)
        except httpx.HTTPError:
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        for form in soup.find_all("form"):
            action = form.get("action", "")
            method = form.get("method", "get").lower()
            submit_text = " ".join(btn.get_text(" ", strip=True) for btn in form.find_all(["button", "input"]))
            if _is_destructive(action, submit_text):
                results.append(
                    TestResult(
                        category="forms",
                        name=f"Skipped destructive form on {page_url}",
                        status="info",
                        severity="low",
                        details="Form looks destructive and was intentionally not submitted.",
                        evidence=Evidence(url=urljoin(page_url, action)),
                        suggested_fix="No action needed. Destructive actions are intentionally skipped by design.",
                    )
                )
                continue

            has_method_action = bool(action and method in {"get", "post"})
            csrf_present = any(
                inp.get("type") == "hidden"
                and any(token in (inp.get("name", "").lower()) for token in ("csrf", "token"))
                for inp in form.find_all("input")
            )
            password_fields = form.find_all("input", attrs={"type": "password"})
            pwd_autocomplete_ok = all((fld.get("autocomplete") or "").strip() for fld in password_fields)
            required_inputs = form.find_all("input", attrs={"required": True})

            results.extend(
                [
                    TestResult(
                        category="forms",
                        name=f"Form method/action on {page_url}",
                        status="pass" if has_method_action else "warn",
                        severity="medium",
                        details=f"method={method}, action={action or '(missing)'}",
                        evidence=Evidence(url=page_url),
                        suggested_fix=get_fix("form_method"),
                    ),
                    TestResult(
                        category="forms",
                        name=f"CSRF heuristic on {page_url}",
                        status="pass" if csrf_present else "warn",
                        severity="high",
                        details=(
                            "Potential CSRF token detected."
                            if csrf_present
                            else "No hidden csrf/token-like field detected."
                        ),
                        evidence=Evidence(url=page_url),
                        suggested_fix=get_fix("form_csrf"),
                    ),
                    TestResult(
                        category="forms",
                        name=f"Password autocomplete on {page_url}",
                        status="pass" if pwd_autocomplete_ok else "warn",
                        severity="low",
                        details=(
                            "Password fields include autocomplete."
                            if pwd_autocomplete_ok
                            else "Password fields missing autocomplete attributes."
                        ),
                        evidence=Evidence(url=page_url),
                        suggested_fix=get_fix("password_autocomplete"),
                    ),
                    TestResult(
                        category="forms",
                        name=f"Required-field validation on {page_url}",
                        status="pass" if required_inputs else "warn",
                        severity="medium",
                        details=f"Required fields detected: {len(required_inputs)}",
                        evidence=Evidence(url=page_url),
                        suggested_fix=get_fix("required_validation"),
                    ),
                ]
            )

    if not results:
        results.append(
            TestResult(
                category="forms",
                name="Form discovery",
                status="info",
                severity="low",
                details="No forms discovered in crawled pages.",
                evidence=Evidence(url=str(request.application_url)),
                suggested_fix=get_fix("form_method"),
            )
        )

    return results
