# Web E2E Tester

Web E2E Tester is a FastAPI + Playwright application that runs multi-category end-to-end checks against a target web app and produces downloadable reports.

> ⚠️ **Security disclaimer:** Run scans only against applications you own or have explicit permission to test.

## Features

- FastAPI backend + static SPA frontend
- Background scan execution with status polling
- UI inputs:
  - Application URL (required)
  - Optional credentials + login selectors
  - Optional app metadata (app type, crawl depth, max pages, browsers, viewports, skip paths, categories)
- Test categories:
  - Functionality
  - Usability
  - Security
  - Compatibility
  - Links
  - Forms
  - Unit tests (tool self-check)
- Report outputs per run:
  - `report.json`
  - `report.html`
  - `test-cases.csv`
  - `test-cases.json`
- Suggested fixes via centralized `app/fixes.py`

## Test categories implemented

- **Functionality:** page load, JS console errors, safe internal navigation sampling, safe non-destructive form feedback checks
- **Usability:** title/meta checks, image alt checks, heading hierarchy, mobile overflow, tap target sizing
- **Security:** HTTPS, security headers, cookie flags, mixed content detection, robots/sitemap, exposed paths, lightweight XSS/SQLi reflection probes, optional ZAP connectivity
- **Compatibility:** selected browsers + selected viewports with screenshots under `reports/<run_id>/screenshots/`
- **Links:** bounded crawl, internal/external classification, status class and broken link reporting with source URL
- **Forms:** method/action, CSRF token heuristic, password autocomplete, required-field checks, destructive form skipping
- **Unit:** self `pytest` execution via scan category and `/api/run-unit-tests`

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install
uvicorn app.main:app --reload
```

Open `http://localhost:8000`.

## API

- `GET /` - UI
- `POST /api/scan` - start scan
- `GET /api/scan/{run_id}/status` - scan status
- `GET /api/scan/{run_id}/report.json`
- `GET /api/scan/{run_id}/report.html`
- `GET /api/scan/{run_id}/test-cases.csv`
- `GET /api/scan/{run_id}/test-cases.json`
- `GET /api/run-unit-tests`
- `GET /api/health`

## Scan safety behavior

- Destructive forms are never submitted (heuristics: `delete`, `logout`, `pay`, `checkout` in action/text).
- Timeouts are applied to HTTP and browser operations.
- Optional ZAP connectivity check only runs if `ZAP_API_URL` is configured.

## Configuration

Use `.env.example` as reference:

- `ZAP_API_URL` (optional)

## Testing & linting

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

## Docker

```bash
docker compose up --build
```

## Repository structure

```text
app/
  main.py               # FastAPI app + endpoints
  orchestrator.py       # category orchestration + status updates
  models.py             # Pydantic models
  report.py             # report generators
  fixes.py              # suggested fix map
  test_cases.py         # downloadable test case catalog
  crawler.py            # bounded crawler
  testers/              # category testers
  static/               # SPA assets
  templates/            # report template
tests/                  # pytest suite
```

## Extending

1. Add a new tester module under `app/testers/` returning `list[TestResult]`.
2. Register it in `app/orchestrator.py::TESTER_MAP`.
3. Add fix mappings in `app/fixes.py`.
4. Add/adjust downloadable entries in `app/test_cases.py`.
5. Add unit tests in `tests/`.
