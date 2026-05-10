from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.models import ScanRequest, ScanStatus
from app.orchestrator import execute_scan
from app.utils import ensure_dir, utcnow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
REPORTS_ROOT = PROJECT_ROOT / "reports"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

ensure_dir(REPORTS_ROOT)

app = FastAPI(title="Web E2E Tester", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_status_lock = Lock()
scan_status: dict[str, ScanStatus] = {}


def update_scan_status(run_id: str, **kwargs: object) -> None:
    with _status_lock:
        current = scan_status.get(
            run_id,
            ScanStatus(status="queued", current_step="Queued", percent=0, started_at=utcnow()),
        )
        scan_status[run_id] = current.model_copy(update=kwargs)


def resolve_run_dir(run_id: UUID) -> Path:
    run_id_str = str(run_id)
    for child in REPORTS_ROOT.iterdir():
        if child.is_dir() and child.name == run_id_str:
            return child
    raise HTTPException(status_code=404, detail="Run not found")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/scan")
def start_scan(payload: ScanRequest, background_tasks: BackgroundTasks) -> dict[str, str]:
    run_id = str(uuid4())
    with _status_lock:
        scan_status[run_id] = ScanStatus(
            status="queued",
            current_step="Queued",
            percent=0,
            started_at=utcnow(),
        )
    background_tasks.add_task(
        execute_scan,
        run_id,
        payload,
        REPORTS_ROOT,
        TEMPLATES_DIR,
        update_scan_status,
    )
    return {"run_id": run_id}


@app.get("/api/scan/{run_id}/status")
def get_scan_status(run_id: UUID) -> dict:
    run_id_str = str(run_id)
    with _status_lock:
        status = scan_status.get(run_id_str)
    if not status:
        raise HTTPException(status_code=404, detail="Run not found")
    return status.model_dump(mode="json")


@app.get("/api/scan/{run_id}/report.json")
def get_report_json(run_id: UUID) -> FileResponse:
    path = resolve_run_dir(run_id) / "report.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path)


@app.get("/api/scan/{run_id}/report.html")
def get_report_html(run_id: UUID) -> FileResponse:
    path = resolve_run_dir(run_id) / "report.html"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path)


@app.get("/api/scan/{run_id}/test-cases.csv")
def get_test_cases_csv(run_id: UUID) -> FileResponse:
    path = resolve_run_dir(run_id) / "test-cases.csv"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Test cases not found")
    return FileResponse(path)


@app.get("/api/scan/{run_id}/test-cases.json")
def get_test_cases_json(run_id: UUID) -> FileResponse:
    path = resolve_run_dir(run_id) / "test-cases.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Test cases not found")
    return FileResponse(path)


@app.get("/api/run-unit-tests")
def run_unit_tests_endpoint() -> dict[str, str | int]:
    process = subprocess.run(
        ["python", "-m", "pytest", "-q"], capture_output=True, text=True, check=False
    )
    output = process.stdout.strip() or process.stderr.strip()
    return {"return_code": process.returncode, "summary": output[-3000:]}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
