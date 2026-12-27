"""Persistent state, orthogonality registry, and daily EST submission counter."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .guards import normalize_expression

try:
    from zoneinfo import ZoneInfo

    _NY_TZ = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover - Windows fallback when tzdata is unavailable
    _NY_TZ = timezone(timedelta(hours=-5))  # type: ignore[assignment]


def now_ny() -> datetime:
    return datetime.now(tz=_NY_TZ)


def parse_iso_date_ny(timestamp: str | None) -> str | None:
    """Convert an ISO-8601 timestamp string to YYYY-MM-DD in America/New_York."""
    if not timestamp:
        return None
    raw = timestamp.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return raw[:10] if len(raw) >= 10 else None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_NY_TZ).strftime("%Y-%m-%d")


def count_submitted_today_ny(os_alphas: list[dict[str, Any]], today_ny: str | None = None) -> int:
    target = today_ny or now_ny().strftime("%Y-%m-%d")
    count = 0
    for alpha in os_alphas:
        ds = parse_iso_date_ny(alpha.get("dateSubmitted"))
        if ds == target:
            count += 1
    return count


@dataclass
class MinerMemory:
    history_path: Path
    registry_path: Path
    history: dict[str, Any] = field(default_factory=lambda: {"trials": [], "runs": []})
    registry: dict[str, Any] = field(default_factory=lambda: {"submitted": [], "blocked_clusters": []})

    @classmethod
    def load(cls, history_path: Path, registry_path: Path) -> "MinerMemory":
        history = {"trials": [], "runs": []}
        if history_path.is_file():
            try:
                loaded = json.loads(history_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    history = {
                        "trials": list(loaded.get("trials") or []),
                        "runs": list(loaded.get("runs") or []),
                    }
            except json.JSONDecodeError:
                pass

        registry = {"submitted": [], "blocked_clusters": []}
        if registry_path.is_file():
            try:
                loaded_reg = json.loads(registry_path.read_text(encoding="utf-8"))
                if isinstance(loaded_reg, dict):
                    registry = {
                        "submitted": list(loaded_reg.get("submitted") or []),
                        "blocked_clusters": list(loaded_reg.get("blocked_clusters") or []),
                    }
            except json.JSONDecodeError:
                pass

        return cls(
            history_path=history_path,
            registry_path=registry_path,
            history=history,
            registry=registry,
        )

    def save(self) -> None:
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.history_path.write_text(json.dumps(self.history, indent=2) + "\n", encoding="utf-8")
        self.registry_path.write_text(json.dumps(self.registry, indent=2) + "\n", encoding="utf-8")

    def known_expressions(self) -> set[str]:
        exprs: set[str] = set()
        for trial in self.history.get("trials", []):
            raw = trial.get("expression")
            if raw:
                exprs.add(normalize_expression(str(raw)))
        for sub in self.registry.get("submitted", []):
            raw = sub.get("expression")
            if raw:
                exprs.add(normalize_expression(str(raw)))
        return exprs

    def submitted_expressions(self) -> list[str]:
        return [str(s["expression"]) for s in self.registry.get("submitted", []) if s.get("expression")]

    def sync_live_submitted(self, os_alphas: list[dict[str, Any]]) -> int:
        """Merge live OS alphas from BRAIN API into the local orthogonality registry."""
        existing_ids = {str(item.get("alpha_id")) for item in self.registry.get("submitted", [])}
        added = 0
        for alpha in os_alphas:
            aid = str(alpha.get("id") or "")
            if not aid or aid in existing_ids:
                continue
            code = ""
            reg = alpha.get("regular")
            if isinstance(reg, dict):
                code = str(reg.get("code") or "")
            elif isinstance(reg, str):
                code = reg
            settings = alpha.get("settings") or {}
            is_data = alpha.get("is") or {}
            self.registry.setdefault("submitted", []).append(
                {
                    "alpha_id": aid,
                    "name": str(alpha.get("name") or "anonymous"),
                    "cluster": "LIVE_SYNC",
                    "universe": str(settings.get("universe") or "TOP3000"),
                    "neutralization": str(settings.get("neutralization") or ""),
                    "decay": settings.get("decay"),
                    "date_submitted_ny": parse_iso_date_ny(alpha.get("dateSubmitted")),
                    "sharpe": is_data.get("sharpe"),
                    "fitness": is_data.get("fitness"),
                    "expression": code,
                    "source": "brain_api",
                }
            )
            existing_ids.add(aid)
            added += 1
        return added

    def record_trial(self, entry: dict[str, Any]) -> None:
        record = dict(entry)
        record.setdefault("timestamp_ny", now_ny().isoformat(timespec="seconds"))
        self.history.setdefault("trials", []).append(record)
        # Keep history bounded so the JSON stays fast and readable in Git
        if len(self.history["trials"]) > 500:
            self.history["trials"] = self.history["trials"][-500:]

    def record_submission(self, entry: dict[str, Any]) -> None:
        aid = str(entry.get("alpha_id") or "")
        existing_ids = {str(item.get("alpha_id")) for item in self.registry.get("submitted", [])}
        if aid and aid not in existing_ids:
            record = dict(entry)
            record.setdefault("date_submitted_ny", now_ny().strftime("%Y-%m-%d"))
            self.registry.setdefault("submitted", []).append(record)

    def record_run(self, summary: dict[str, Any]) -> None:
        record = dict(summary)
        record.setdefault("timestamp_ny", now_ny().isoformat(timespec="seconds"))
        self.history.setdefault("runs", []).append(record)
        if len(self.history["runs"]) > 120:
            self.history["runs"] = self.history["runs"][-120:]

    def recent_lessons(self, limit: int = 12) -> list[dict[str, Any]]:
        trials = self.history.get("trials", [])
        return trials[-limit:]
