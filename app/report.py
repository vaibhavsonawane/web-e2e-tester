from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.models import ScanReport
from app.test_cases import get_test_cases
from app.utils import ensure_dir


def summarize_counts(report: ScanReport) -> dict[str, int]:
    counter = Counter(result.status for result in report.results)
    return {
        "pass": counter.get("pass", 0),
        "warn": counter.get("warn", 0),
        "fail": counter.get("fail", 0),
        "info": counter.get("info", 0),
    }


def write_report_artifacts(report: ScanReport, run_dir: Path, templates_dir: Path) -> None:
    ensure_dir(run_dir)

    report_json_path = run_dir / "report.json"
    report_html_path = run_dir / "report.html"
    test_cases_json_path = run_dir / "test-cases.json"
    test_cases_csv_path = run_dir / "test-cases.csv"

    report_json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")

    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html.j2")
    html = template.render(report=report.model_dump(), summary=summarize_counts(report))
    report_html_path.write_text(html, encoding="utf-8")

    cases = get_test_cases(report.categories_run)
    test_cases_json_path.write_text(json.dumps(cases, indent=2), encoding="utf-8")

    with test_cases_csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["id", "category", "name", "steps", "expected_result", "severity"],
        )
        writer.writeheader()
        writer.writerows(cases)
