"""Configuration loading from environment variables and optional local .env."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(raw: str | None, default: int, minimum: int = 0) -> int:
    if raw is None or raw.strip() == "":
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


def _parse_float(raw: str | None, default: float) -> float:
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw.strip())
    except ValueError:
        return default


def _parse_csv(raw: str | None) -> tuple[str, ...]:
    if not raw or not raw.strip():
        return ()
    return tuple(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class MinerConfig:
    wq_email: str
    wq_password: str
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    api_base_url: str = "https://api.worldquantbrain.com"
    daily_submit_target: int = 2
    max_simulations_per_run: int = 24
    max_concurrent_sims: int = 3
    enable_auto_submit: bool = False
    min_sharpe: float = 1.25
    min_fitness: float = 1.0
    min_turnover: float = 0.01
    max_turnover: float = 0.70
    max_self_corr: float = 0.70
    require_zero_unit_warnings: bool = True
    max_drawdown_soft: float = 0.15
    focus_clusters: tuple[str, ...] = ()
    region: str = "USA"
    delay: int = 1
    truncation: float = 0.08
    state_dir: Path = field(default_factory=lambda: Path("state"))
    playbook_path: Path = field(default_factory=lambda: Path("WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md"))
    request_timeout_sec: int = 60
    max_poll_wait_sec: int = 420
    batch_size: int = 6

    @property
    def history_path(self) -> Path:
        return self.state_dir / "alpha_history.json"

    @property
    def registry_path(self) -> Path:
        return self.state_dir / "orthogonality_registry.json"


def load_config(
    *,
    env_file: Path | str | None = ".env",
    overrides: dict[str, object] | None = None,
) -> MinerConfig:
    """Load config from `.env` (if present locally) and environment variables.

    Supports both `WQ_EMAIL`/`WQ_PASSWORD` (GitHub Actions secrets) and
    `username`/`password` (matching the user's local `.env`).
    """
    if env_file is not None and Path(env_file).is_file():
        load_dotenv(dotenv_path=env_file, override=False)

    email = (
        os.getenv("WQ_EMAIL")
        or os.getenv("BRAIN_EMAIL")
        or os.getenv("username")
        or ""
    ).strip()
    password = (
        os.getenv("WQ_PASSWORD")
        or os.getenv("BRAIN_PASSWORD")
        or os.getenv("password")
        or ""
    ).strip()
    gemini_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or ""
    ).strip()

    cfg_kwargs: dict[str, object] = {
        "wq_email": email,
        "wq_password": password,
        "gemini_api_key": gemini_key,
        "gemini_model": (os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip(),
        "api_base_url": (os.getenv("WQ_API_BASE_URL") or "https://api.worldquantbrain.com").rstrip("/"),
        "daily_submit_target": _parse_int(os.getenv("DAILY_SUBMIT_TARGET"), 2, minimum=1),
        "max_simulations_per_run": _parse_int(os.getenv("MAX_SIMULATIONS_PER_RUN"), 24, minimum=1),
        "max_concurrent_sims": min(3, _parse_int(os.getenv("MAX_CONCURRENT_SIMS"), 3, minimum=1)),
        "enable_auto_submit": _parse_bool(os.getenv("ENABLE_AUTO_SUBMIT"), default=False),
        "min_sharpe": _parse_float(os.getenv("MIN_SHARPE"), 1.25),
        "min_fitness": _parse_float(os.getenv("MIN_FITNESS"), 1.0),
        "min_turnover": _parse_float(os.getenv("MIN_TURNOVER"), 0.01),
        "max_turnover": _parse_float(os.getenv("MAX_TURNOVER"), 0.70),
        "max_self_corr": _parse_float(os.getenv("MAX_SELF_CORR"), 0.70),
        "require_zero_unit_warnings": _parse_bool(os.getenv("REQUIRE_ZERO_UNIT_WARNINGS"), default=True),
        "max_drawdown_soft": _parse_float(os.getenv("MAX_DRAWDOWN_SOFT"), 0.15),
        "focus_clusters": _parse_csv(os.getenv("FOCUS_CLUSTERS")),
        "region": (os.getenv("WQ_REGION") or "USA").strip().upper(),
        "delay": _parse_int(os.getenv("WQ_DELAY"), 1, minimum=0),
        "truncation": _parse_float(os.getenv("WQ_TRUNCATION"), 0.08),
        "state_dir": Path(os.getenv("STATE_DIR") or "state"),
        "playbook_path": Path(os.getenv("PLAYBOOK_PATH") or "WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md"),
        "request_timeout_sec": _parse_int(os.getenv("REQUEST_TIMEOUT_SEC"), 60, minimum=10),
        "max_poll_wait_sec": _parse_int(os.getenv("MAX_POLL_WAIT_SEC"), 420, minimum=30),
        "batch_size": _parse_int(os.getenv("BATCH_SIZE"), 6, minimum=1),
    }

    if overrides:
        for k, v in overrides.items():
            if v is not None and k in cfg_kwargs:
                cfg_kwargs[k] = v

    return MinerConfig(**cfg_kwargs)  # type: ignore[arg-type]
