from __future__ import annotations

FIXES: dict[str, str] = {
    "page_load": "Ensure server availability and reduce heavy blocking resources to improve load reliability.",
    "console_errors": "Review browser console stack traces and fix failing scripts, missing assets, or CORS errors.",
    "navigation": "Ensure internal links route correctly and return successful responses without client-side errors.",
    "safe_form_submission": "Implement clear success/error feedback for non-destructive form submissions and preserve validation messaging.",
    "title_missing": "Add a descriptive <title> element in the page head.",
    "meta_description_missing": "Add a concise meta description to improve accessibility and SEO context.",
    "image_alt_missing": "Add meaningful alt attributes for all informative images.",
    "heading_hierarchy": "Use one <h1> and avoid skipping heading levels to keep semantic structure.",
    "mobile_overflow": "Update responsive CSS to prevent horizontal overflow on mobile viewports.",
    "tap_target_small": "Increase interactive element size to at least 44x44px for touch usability.",
    "https_required": "Redirect HTTP traffic to HTTPS and enable TLS certificates for all endpoints.",
    "missing_security_header": "Configure missing security headers at the app or reverse-proxy layer.",
    "cookie_flags": "Set Secure, HttpOnly, and SameSite attributes on session cookies.",
    "mixed_content": "Serve all subresources over HTTPS to eliminate mixed-content warnings.",
    "robots_or_sitemap": "Expose robots.txt and sitemap.xml for crawler and indexing clarity.",
    "exposed_path": "Block public access to sensitive files/paths via server config.",
    "xss_probe_reflection": "Sanitize and encode reflected user input before rendering responses.",
    "sqli_probe_reflection": "Use parameterized queries and avoid building SQL with user-controlled strings.",
    "browser_render": "Review cross-browser compatibility issues and adjust standards-compliant HTML/CSS/JS.",
    "broken_link": "Update or remove the broken link target and add monitor checks to prevent regressions.",
    "form_csrf": "Add CSRF tokens to state-changing forms and validate tokens server-side.",
    "form_method": "Define explicit form method/action attributes and avoid implicit browser defaults.",
    "password_autocomplete": "Use appropriate password autocomplete attributes (current-password/new-password).",
    "required_validation": "Mark required inputs with the required attribute and server-side validation.",
    "unit_tests": "Fix failing unit tests and maintain stable test coverage for core components.",
    "default": "Review the failed check and implement remediation based on best practices for this category.",
}


def get_fix(check_id: str) -> str:
    return FIXES.get(check_id, FIXES["default"])
