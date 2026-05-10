from __future__ import annotations

import json
import logging
from collections.abc import Callable
from pathlib import Path

from app.auth import attempt_login
from app.models import ScanReport, ScanRequest, TestResult
from app.report import write_report_artifacts
from app.testers import (
    run_compatibility_tests,
    run_forms_tests,
    run_functionality_tests,
    run_links_tests,
    run_security_tests,
    run_unit_tests,
    run_usability_tests,
)
from app.utils import ensure_dir, utcnow

logger = logging.getLogger(__name__)

TesterFunc = Callable[[ScanRequest, str], list[TestResult]]

TESTER_MAP: dict[str, tuple[str, TesterFunc]] = {
    "functionality": ("Functionality testing", run_functionality_tests),
    "usability": ("Usability testing", run_usability_tests),
    "security": ("Security testing", run_security_tests),
    "compatibility": ("Compatibility testing", run_compatibility_tests),
    "links": ("Links testing", run_links_tests),
    "forms": ("Forms testing", run_forms_tests),
    "unit": ("Unit testing", run_unit_tests),
}


def execute_scan(
    run_id: str,
    request: ScanRequest,
    reports_root: Path,
    templates_dir: Path,
    update_status: Callable[..., None],
) -> None:
    run_dir = reports_root / run_id
    ensure_dir(run_dir)

    report = ScanReport(
        run_id=run_id,
        application_url=str(request.application_url),
        started_at=utcnow(),
        categories_run=request.categories,
        results=[],
    )

    status_file = run_dir / "status.json"

    try:
        login_note = attempt_login(request)
        logger.info("Run %s auth note: %s", run_id, login_note)

        total_steps = max(len(request.categories), 1)
        for idx, category in enumerate(request.categories, start=1):
            step_name, tester = TESTER_MAP[category]
            percent = int(((idx - 1) / total_steps) * 100)
            update_status(run_id, status="running", current_step=step_name, percent=percent)
            report.results.extend(tester(request, str(run_dir)))
            status_file.write_text(
                json.dumps(
                    {"status": "running", "current_step": step_name, "percent": percent}, indent=2
                ),
                encoding="utf-8",
            )

        report.finished_at = utcnow()
        write_report_artifacts(report, run_dir=run_dir, templates_dir=templates_dir)
        update_status(
            run_id,
            status="completed",
            current_step="Completed",
            percent=100,
            finished_at=report.finished_at,
        )
        status_file.write_text(
            json.dumps({"status": "completed", "current_step": "Completed", "percent": 100}, indent=2),
            encoding="utf-8",
        )
    except Exception as exc:
        logger.exception("Scan %s failed", run_id)
        report.finished_at = utcnow()
        write_report_artifacts(report, run_dir=run_dir, templates_dir=templates_dir)
        update_status(
            run_id,
            status="failed",
            current_step="Failed",
            percent=100,
            finished_at=report.finished_at,
            error=str(exc),
        )
        status_file.write_text(
            json.dumps(
                {"status": "failed", "current_step": "Failed", "percent": 100, "error": str(exc)},
                indent=2,
            ),
            encoding="utf-8",
        )
