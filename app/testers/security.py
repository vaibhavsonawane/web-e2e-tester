from __future__ import annotations

import os
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup

from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult

REQUIRED_HEADERS = [
    "content-security-policy",
    "strict-transport-security",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]


def evaluate_security_headers(headers: dict[str, str]) -> list[str]:
    normalized = {k.lower(): v for k, v in headers.items()}
    return [header for header in REQUIRED_HEADERS if header not in normalized]


def run_security_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del run_dir
    url = str(request.application_url)
    parsed = urlparse(url)
    results: list[TestResult] = []

    results.append(
        TestResult(
            category="security",
            name="HTTPS enforced",
            status="pass" if parsed.scheme == "https" else "fail",
            severity="critical",
            details="URL uses HTTPS." if parsed.scheme == "https" else "URL does not use HTTPS.",
            evidence=Evidence(url=url),
            suggested_fix=get_fix("https_required"),
        )
    )

    try:
        response = httpx.get(url, timeout=12)
    except httpx.HTTPError as exc:
        return results + [
            TestResult(
                category="security",
                name="Security fetch",
                status="fail",
                severity="high",
                details=f"Unable to fetch target for security checks: {exc}",
                evidence=Evidence(url=url),
                suggested_fix=get_fix("page_load"),
            )
        ]

    missing_headers = evaluate_security_headers(dict(response.headers))
    results.append(
        TestResult(
            category="security",
            name="Security headers",
            status="pass" if not missing_headers else "warn",
            severity="high",
            details=(
                "All required security headers present."
                if not missing_headers
                else f"Missing headers: {', '.join(missing_headers)}"
            ),
            evidence=Evidence(snippet=str(missing_headers)),
            suggested_fix=get_fix("missing_security_header"),
        )
    )

    set_cookie_headers = response.headers.get_list("set-cookie") if hasattr(response.headers, "get_list") else []
    weak_cookies = [
        c
        for c in set_cookie_headers
        if "secure" not in c.lower()
        or "httponly" not in c.lower()
        or "samesite" not in c.lower()
    ]
    results.append(
        TestResult(
            category="security",
            name="Cookie flags",
            status="pass" if not weak_cookies else "warn",
            severity="medium",
            details=(
                "Cookie flags look strong."
                if not weak_cookies
                else f"{len(weak_cookies)} cookie(s) missing Secure/HttpOnly/SameSite."
            ),
            evidence=Evidence(snippet="\n".join(weak_cookies[:5])),
            suggested_fix=get_fix("cookie_flags"),
        )
    )

    mixed_content = "http://" in response.text.lower() and parsed.scheme == "https"
    results.append(
        TestResult(
            category="security",
            name="Mixed content",
            status="pass" if not mixed_content else "warn",
            severity="medium",
            details=(
                "No obvious mixed-content references found."
                if not mixed_content
                else "Potential mixed-content references found."
            ),
            evidence=Evidence(url=url),
            suggested_fix=get_fix("mixed_content"),
        )
    )

    base = f"{parsed.scheme}://{parsed.netloc}"
    try:
        robots_status = httpx.get(f"{base}/robots.txt", timeout=8).status_code
    except httpx.HTTPError:
        robots_status = 0
    try:
        sitemap_status = httpx.get(f"{base}/sitemap.xml", timeout=8).status_code
    except httpx.HTTPError:
        sitemap_status = 0
    robots_ok = robots_status < 400 or sitemap_status < 400
    results.append(
        TestResult(
            category="security",
            name="robots.txt / sitemap.xml",
            status="pass" if robots_ok else "warn",
            severity="low",
            details=f"robots.txt={robots_status}, sitemap.xml={sitemap_status}",
            evidence=Evidence(url=base),
            suggested_fix=get_fix("robots_or_sitemap"),
        )
    )

    for sensitive_path in ["/.git/config", "/.env", "/server-status", "/phpinfo.php"]:
        target = f"{base}{sensitive_path}"
        try:
            code = httpx.get(target, timeout=8).status_code
        except httpx.HTTPError:
            code = 0
        exposed = 200 <= code < 300
        results.append(
            TestResult(
                category="security",
                name=f"Exposed path {sensitive_path}",
                status="fail" if exposed else "pass",
                severity="high",
                details=f"HTTP status: {code}",
                evidence=Evidence(url=target),
                suggested_fix=get_fix("exposed_path"),
            )
        )

    try:
        soup = BeautifulSoup(response.text, "html.parser")
        probes = {"xss": "e2e_probe_xss", "sqli": "e2e_probe_sql"}
        for form in soup.find_all("form"):
            if (form.get("method", "get").lower() or "get") != "get":
                continue
            action = form.get("action") or url
            action_url = action if action.startswith("http") else f"{base}/{action.lstrip('/')}"
            parsed_action = urlparse(action_url)
            query = parse_qs(parsed_action.query)
            if not query:
                inputs = [i.get("name") for i in form.find_all("input") if i.get("name")]
                if inputs:
                    query[inputs[0]] = ["placeholder"]
            for probe_type, payload in probes.items():
                if not query:
                    continue
                q = {k: payload for k in query}
                target = urlunparse(parsed_action._replace(query=urlencode(q, doseq=True)))
                reflected = False
                try:
                    probe_resp = httpx.get(target, timeout=8)
                    reflected = payload in probe_resp.text
                except httpx.HTTPError:
                    reflected = False
                results.append(
                    TestResult(
                        category="security",
                        name=f"{probe_type.upper()} reflection probe",
                        status="warn" if reflected else "pass",
                        severity="medium",
                        details=(
                            "Probe payload reflected in response."
                            if reflected
                            else "No direct reflection observed."
                        ),
                        evidence=Evidence(url=target),
                        suggested_fix=get_fix(
                            "xss_probe_reflection" if probe_type == "xss" else "sqli_probe_reflection"
                        ),
                    )
                )
            break
    except Exception:
        pass

    zap_url = os.getenv("ZAP_API_URL", "").strip()
    if zap_url:
        try:
            zap_resp = httpx.get(f"{zap_url.rstrip('/')}/JSON/core/view/version/", timeout=8)
            zap_ok = zap_resp.status_code < 400
            details = "Connected to ZAP API endpoint." if zap_ok else f"ZAP API returned {zap_resp.status_code}."
            status = "info" if zap_ok else "warn"
        except httpx.HTTPError as exc:
            status = "warn"
            details = f"Unable to reach ZAP API: {exc}"
        results.append(
            TestResult(
                category="security",
                name="OWASP ZAP baseline connectivity",
                status=status,
                severity="low",
                details=details,
                evidence=Evidence(url=zap_url),
                suggested_fix="Provide a reachable ZAP_API_URL and run zap-baseline.py separately for deeper checks.",
            )
        )

    return results
