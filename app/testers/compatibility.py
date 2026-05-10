from __future__ import annotations

from pathlib import Path

from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult
from app.utils import ensure_dir

VIEWPORTS = {
    "desktop": {"width": 1280, "height": 800},
    "tablet": {"width": 768, "height": 1024},
    "mobile": {"width": 375, "height": 667},
}


def run_compatibility_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    screenshot_dir = Path(run_dir) / "screenshots"
    ensure_dir(screenshot_dir)
    results: list[TestResult] = []

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return [
            TestResult(
                category="compatibility",
                name="Playwright availability",
                status="warn",
                severity="medium",
                details="Playwright runtime unavailable; compatibility checks skipped.",
                evidence=Evidence(url=str(request.application_url)),
                suggested_fix="Install playwright and run `playwright install` before scanning.",
            )
        ]

    with sync_playwright() as p:
        browser_map = {"chromium": p.chromium, "firefox": p.firefox, "webkit": p.webkit}

        for browser_name in request.browsers:
            browser_type = browser_map.get(browser_name)
            if browser_type is None:
                continue
            browser = browser_type.launch(headless=True)
            for viewport_name in request.viewports:
                viewport = VIEWPORTS.get(viewport_name)
                if viewport is None:
                    continue
                page = browser.new_page(viewport=viewport)
                page.goto(str(request.application_url), wait_until="domcontentloaded", timeout=30000)
                overflow = page.evaluate(
                    "() => document.documentElement.scrollWidth > document.documentElement.clientWidth"
                )
                screenshot_path = screenshot_dir / f"{browser_name}-{viewport_name}.png"
                page.screenshot(path=str(screenshot_path), full_page=True)
                results.append(
                    TestResult(
                        category="compatibility",
                        name=f"{browser_name} / {viewport_name}",
                        status="warn" if overflow and viewport_name == "mobile" else "pass",
                        severity="medium",
                        details=(
                            "Horizontal overflow detected."
                            if overflow and viewport_name == "mobile"
                            else "Page rendered and screenshot captured."
                        ),
                        evidence=Evidence(
                            url=str(request.application_url), screenshot_path=str(screenshot_path)
                        ),
                        suggested_fix=get_fix("mobile_overflow" if overflow else "browser_render"),
                    )
                )
                page.close()
            browser.close()

    return results
