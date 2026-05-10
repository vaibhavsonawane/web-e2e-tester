from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, Field

StatusLiteral = Literal["pass", "fail", "warn", "info"]
SeverityLiteral = Literal["low", "medium", "high", "critical"]
CategoryLiteral = Literal[
    "functionality",
    "usability",
    "security",
    "compatibility",
    "links",
    "forms",
    "unit",
]


class LoginConfig(BaseModel):
    login_url: AnyHttpUrl | None = None
    username_selector: str = "input[name='username'], input[type='email']"
    password_selector: str = "input[name='password'], input[type='password']"
    submit_selector: str = "button[type='submit'], input[type='submit']"


class ScanRequest(BaseModel):
    application_url: AnyHttpUrl
    username: str | None = None
    password: str | None = None
    login: LoginConfig | None = None
    app_name: str | None = None
    app_type: Literal["SPA", "MPA", "API"] | None = None
    crawl_depth: int = Field(default=2, ge=0, le=5)
    max_pages: int = Field(default=25, ge=1, le=200)
    browsers: list[Literal["chromium", "firefox", "webkit"]] = Field(
        default_factory=lambda: ["chromium", "firefox", "webkit"]
    )
    viewports: list[Literal["desktop", "tablet", "mobile"]] = Field(
        default_factory=lambda: ["desktop", "tablet", "mobile"]
    )
    paths_to_skip: list[str] = Field(default_factory=list)
    categories: list[CategoryLiteral] = Field(
        default_factory=lambda: [
            "functionality",
            "usability",
            "security",
            "compatibility",
            "links",
            "forms",
            "unit",
        ]
    )


class Evidence(BaseModel):
    url: str | None = None
    snippet: str | None = None
    screenshot_path: str | None = None


class TestResult(BaseModel):
    category: CategoryLiteral
    name: str
    status: StatusLiteral
    severity: SeverityLiteral
    details: str
    evidence: Evidence = Field(default_factory=Evidence)
    suggested_fix: str

    __test__ = False


class ScanReport(BaseModel):
    run_id: str
    application_url: str
    started_at: datetime
    finished_at: datetime | None = None
    categories_run: list[CategoryLiteral]
    results: list[TestResult] = Field(default_factory=list)


class ScanStatus(BaseModel):
    status: Literal["queued", "running", "completed", "failed"]
    current_step: str
    percent: int = Field(default=0, ge=0, le=100)
    started_at: datetime
    finished_at: datetime | None = None
    error: str | None = None
