from __future__ import annotations

from urllib.parse import urlparse

from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult

DESTRUCTIVE_KEYWORDS = ("delete", "logout", "pay", "checkout")


def run_functionality_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del run_dir
    results: list[TestResult] = []
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return [
            TestResult(
                category="functionality",
                name="Playwright availability",
                status="warn",
                severity="medium",
                details="Playwright runtime unavailable; functionality checks skipped.",
                evidence=Evidence(url=str(request.application_url)),
                suggested_fix="Install playwright and run `playwright install` before scanning.",
            )
        ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        console_errors: list[str] = []
        base_url = str(request.application_url)
        parsed_base = urlparse(base_url)

        def _capture_console(msg) -> None:
            if msg.type == "error":
                console_errors.append(msg.text)

        page.on("console", _capture_console)

        response = page.goto(base_url, wait_until="domcontentloaded", timeout=30000)
        if response and response.ok:
            results.append(
                TestResult(
                    category="functionality",
                    name="Page load",
                    status="pass",
                    severity="high",
                    details="Landing page loaded successfully.",
                    evidence=Evidence(url=base_url),
                    suggested_fix=get_fix("page_load"),
                )
            )
        else:
            results.append(
                TestResult(
                    category="functionality",
                    name="Page load",
                    status="fail",
                    severity="high",
                    details="Landing page failed to load successfully.",
                    evidence=Evidence(url=base_url),
                    suggested_fix=get_fix("page_load"),
                )
            )

        if console_errors:
            results.append(
                TestResult(
                    category="functionality",
                    name="JavaScript console errors",
                    status="warn",
                    severity="medium",
                    details=f"Detected {len(console_errors)} console error message(s).",
                    evidence=Evidence(snippet="\n".join(console_errors[:5])),
                    suggested_fix=get_fix("console_errors"),
                )
            )
        else:
            results.append(
                TestResult(
                    category="functionality",
                    name="JavaScript console errors",
                    status="pass",
                    severity="low",
                    details="No JavaScript console errors detected on initial load.",
                    evidence=Evidence(url=base_url),
                    suggested_fix=get_fix("console_errors"),
                )
            )

        discovered_links = page.eval_on_selector_all("a[href]", "els => els.map(el => el.href)")
        internal_links: list[str] = []
        for href in discovered_links:
            parsed_href = urlparse(href)
            if parsed_href.scheme not in {"http", "https"}:
                continue
            if parsed_href.netloc != parsed_base.netloc:
                continue
            if href == base_url:
                continue
            if any(keyword in href.lower() for keyword in DESTRUCTIVE_KEYWORDS):
                continue
            if href not in internal_links:
                internal_links.append(href)
        navigation_pass_count = 0
        for link in internal_links[:2]:
            try:
                nav_response = page.goto(link, wait_until="domcontentloaded", timeout=15000)
                if nav_response and nav_response.ok:
                    navigation_pass_count += 1
            except Exception:
                continue
        page.goto(base_url, wait_until="domcontentloaded", timeout=30000)
        results.append(
            TestResult(
                category="functionality",
                name="Navigation works",
                status="pass" if navigation_pass_count > 0 else "warn",
                severity="medium",
                details=(
                    f"Successfully navigated {navigation_pass_count} internal link(s)."
                    if internal_links
                    else "No safe internal links discovered for navigation validation."
                ),
                evidence=Evidence(snippet="\n".join(internal_links[:5]), url=base_url),
                suggested_fix=get_fix("navigation"),
            )
        )

        form_submission_done = False
        form_feedback_found = False
        safe_form_selector = (
            "form:not([action*='delete']):not([action*='logout']):not([action*='pay']):not([action*='checkout'])"
        )
        for idx, form in enumerate(page.query_selector_all(safe_form_selector)):
            try:
                inputs = form.query_selector_all("input, textarea")
                for element in inputs:
                    input_type = (element.get_attribute("type") or "text").lower()
                    if input_type in {"hidden", "submit", "button", "reset", "file"}:
                        continue
                    if input_type in {"checkbox", "radio"}:
                        element.check(force=True)
                        continue
                    if input_type == "email":
                        element.fill("e2e@example.com")
                    elif input_type in {"url"}:
                        element.fill("https://example.com")
                    elif input_type in {"password"}:
                        element.fill("Password123!")
                    else:
                        element.fill("e2e-test")
                submit = form.query_selector("button[type='submit'], input[type='submit'], button")
                if not submit:
                    continue
                submit_text = (submit.inner_text() or "").lower()
                action_text = (form.get_attribute("action") or "").lower()
                if any(keyword in f"{submit_text} {action_text}" for keyword in DESTRUCTIVE_KEYWORDS):
                    continue
                form_submission_done = True
                submit.click()
                page.wait_for_load_state("domcontentloaded", timeout=10000)
                content = page.content().lower()
                form_feedback_found = any(
                    token in content
                    for token in ("success", "error", "invalid", "required", "thank you", "submitted")
                )
                break
            except Exception:
                if idx == 0:
                    continue
        if form_submission_done:
            results.append(
                TestResult(
                    category="functionality",
                    name="Safe form submission feedback",
                    status="pass" if form_feedback_found else "warn",
                    severity="medium",
                    details=(
                        "A non-destructive form submission produced visible feedback."
                        if form_feedback_found
                        else "Non-destructive form submission attempted, but explicit feedback keywords were not detected."
                    ),
                    evidence=Evidence(url=page.url),
                    suggested_fix=get_fix("safe_form_submission"),
                )
            )
        else:
            results.append(
                TestResult(
                    category="functionality",
                    name="Safe form submission feedback",
                    status="info",
                    severity="low",
                    details="No non-destructive submittable forms were found for functionality submission checks.",
                    evidence=Evidence(url=base_url),
                    suggested_fix=get_fix("safe_form_submission"),
                )
            )

        browser.close()

    return results
