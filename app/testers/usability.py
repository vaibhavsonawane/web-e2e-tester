from __future__ import annotations

import httpx
from bs4 import BeautifulSoup

from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult


def run_usability_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del run_dir
    url = str(request.application_url)
    try:
        response = httpx.get(url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
    except httpx.HTTPError as exc:
        return [
            TestResult(
                category="usability",
                name="Usability fetch",
                status="fail",
                severity="high",
                details=f"Unable to fetch page for usability checks: {exc}",
                evidence=Evidence(url=url),
                suggested_fix=get_fix("page_load"),
            )
        ]

    results: list[TestResult] = []

    title_text = (soup.title.string or "").strip() if soup.title else ""
    results.append(
        TestResult(
            category="usability",
            name="Title present",
            status="pass" if title_text else "warn",
            severity="medium",
            details="Title tag found." if title_text else "Missing title tag.",
            evidence=Evidence(snippet=title_text, url=url),
            suggested_fix=get_fix("title_missing"),
        )
    )

    meta_description = soup.find("meta", attrs={"name": "description"})
    has_meta_description = bool(meta_description and meta_description.get("content", "").strip())
    results.append(
        TestResult(
            category="usability",
            name="Meta description present",
            status="pass" if has_meta_description else "warn",
            severity="low",
            details="Meta description present." if has_meta_description else "Meta description missing.",
            evidence=Evidence(url=url),
            suggested_fix=get_fix("meta_description_missing"),
        )
    )

    images = soup.find_all("img")
    missing_alt = [img.get("src", "") for img in images if not (img.get("alt") or "").strip()]
    results.append(
        TestResult(
            category="usability",
            name="Image alt attributes",
            status="pass" if not missing_alt else "warn",
            severity="medium",
            details=(
                "All images include alt text."
                if not missing_alt
                else f"{len(missing_alt)} image(s) missing alt text."
            ),
            evidence=Evidence(snippet="\n".join(missing_alt[:5])),
            suggested_fix=get_fix("image_alt_missing"),
        )
    )

    headings = [int(tag.name[1]) for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]
    hierarchy_ok = (
        all(curr - prev <= 1 for prev, curr in zip(headings, headings[1:], strict=False))
        if headings
        else True
    )
    results.append(
        TestResult(
            category="usability",
            name="Heading hierarchy",
            status="pass" if hierarchy_ok else "warn",
            severity="medium",
            details="Heading hierarchy looks consistent." if hierarchy_ok else "Heading levels appear to skip levels.",
            evidence=Evidence(snippet=str(headings[:20])),
            suggested_fix=get_fix("heading_hierarchy"),
        )
    )

    playwright_available = True
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 375, "height": 667})
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            has_overflow = page.evaluate(
                "() => document.documentElement.scrollWidth > document.documentElement.clientWidth"
            )
            small_targets = page.evaluate(
                """() => {
                  const selectors = 'a,button,input[type="button"],input[type="submit"],[role="button"]';
                  const elements = Array.from(document.querySelectorAll(selectors));
                  return elements
                    .map(el => ({text: (el.innerText || el.value || '').trim().slice(0, 40), rect: el.getBoundingClientRect()}))
                    .filter(item => item.rect.width > 0 && item.rect.height > 0)
                    .filter(item => item.rect.width < 44 || item.rect.height < 44)
                    .slice(0, 10);
                }"""
            )
            browser.close()
    except Exception:
        playwright_available = False
        has_overflow = False
        small_targets = []

    results.append(
        TestResult(
            category="usability",
            name="Mobile horizontal scroll",
            status="warn" if has_overflow else ("pass" if playwright_available else "info"),
            severity="medium",
            details=(
                "Horizontal overflow detected on mobile viewport."
                if has_overflow
                else (
                    "No horizontal overflow detected on mobile viewport."
                    if playwright_available
                    else "Playwright unavailable; mobile overflow check skipped."
                )
            ),
            evidence=Evidence(url=url),
            suggested_fix=get_fix("mobile_overflow"),
        )
    )
    results.append(
        TestResult(
            category="usability",
            name="Tap target size",
            status="warn" if small_targets else ("pass" if playwright_available else "info"),
            severity="low",
            details=(
                f"{len(small_targets)} interactive element(s) below 44x44 detected."
                if small_targets
                else (
                    "No undersized tap targets detected in sampled interactive elements."
                    if playwright_available
                    else "Playwright unavailable; tap target size check skipped."
                )
            ),
            evidence=Evidence(snippet=str(small_targets[:5]), url=url),
            suggested_fix=get_fix("tap_target_small"),
        )
    )

    return results
