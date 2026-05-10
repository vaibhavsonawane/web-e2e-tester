from __future__ import annotations

from pathlib import Path

from app.models import ScanReport, TestResult
from app.report import write_report_artifacts
from app.utils import utcnow


def test_write_report_artifacts(tmp_path: Path):
    report = ScanReport(
        run_id="run123",
        application_url="https://example.com",
        started_at=utcnow(),
        finished_at=utcnow(),
        categories_run=["security", "links"],
        results=[
            TestResult(
                category="security",
                name="HTTPS",
                status="pass",
                severity="critical",
                details="ok",
                suggested_fix="n/a",
            )
        ],
    )

    templates_dir = Path("app/templates")
    write_report_artifacts(report, tmp_path, templates_dir)

    assert (tmp_path / "report.json").exists()
    assert (tmp_path / "report.html").exists()
    assert (tmp_path / "test-cases.csv").exists()
    assert (tmp_path / "test-cases.json").exists()
