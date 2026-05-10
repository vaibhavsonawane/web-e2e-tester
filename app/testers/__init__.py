from __future__ import annotations

from app.testers.compatibility import run_compatibility_tests
from app.testers.forms import run_forms_tests
from app.testers.functionality import run_functionality_tests
from app.testers.links import run_links_tests
from app.testers.security import run_security_tests
from app.testers.unit import run_unit_tests
from app.testers.usability import run_usability_tests

__all__ = [
    "run_functionality_tests",
    "run_usability_tests",
    "run_security_tests",
    "run_compatibility_tests",
    "run_links_tests",
    "run_forms_tests",
    "run_unit_tests",
]
