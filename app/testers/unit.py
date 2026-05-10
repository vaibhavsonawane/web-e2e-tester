from __future__ import annotations

import subprocess

from app.fixes import get_fix
from app.models import Evidence, ScanRequest, TestResult


def run_unit_tests(request: ScanRequest, run_dir: str) -> list[TestResult]:
    del request, run_dir
    process = subprocess.run(
        ["python", "-m", "pytest", "-q"], capture_output=True, text=True, check=False
    )
    status = "pass" if process.returncode == 0 else "fail"
    details = process.stdout.strip() or process.stderr.strip() or "No output."
    return [
        TestResult(
            category="unit",
            name="Project unit tests",
            status=status,
            severity="medium",
            details=details[-3000:],
            evidence=Evidence(snippet=details[-500:]),
            suggested_fix=get_fix("unit_tests"),
        )
    ]
