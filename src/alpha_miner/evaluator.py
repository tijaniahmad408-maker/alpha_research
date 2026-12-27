"""Alpha evaluation, IS gate checking, self-correlation check, and diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .config import MinerConfig

HARD_REQUIRED_PASS_CHECKS: frozenset[str] = frozenset(
    {
        "LOW_SHARPE",
        "LOW_FITNESS",
        "LOW_TURNOVER",
        "HIGH_TURNOVER",
        "CONCENTRATED_WEIGHT",
        "LOW_SUB_UNIVERSE_SHARPE",
        "SELF_CORRELATION",
    }
)


@dataclass
class CheckResult:
    name: str
    result: str
    value: float | None = None
    limit: float | None = None
    message: str = ""


@dataclass
class AlphaEvaluation:
    alpha_id: str
    sharpe: float
    fitness: float
    turnover: float
    returns: float
    drawdown: float
    margin: float
    long_count: int
    short_count: int
    rating: str
    is_checks: list[CheckResult] = field(default_factory=list)
    yearly_sharpes: dict[str, float] = field(default_factory=dict)
    self_correlation: float | None = None
    unit_warnings: list[str] = field(default_factory=list)
    failing_checks: list[str] = field(default_factory=list)
    pending_checks: list[str] = field(default_factory=list)
    passes_pre_check: bool = False
    passes_submission: bool = False
    composite_score: float = 0.0
    diagnostics: list[str] = field(default_factory=list)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_opt_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_checks(raw_checks: list[dict[str, Any]] | None) -> list[CheckResult]:
    parsed: list[CheckResult] = []
    for item in raw_checks or []:
        if not isinstance(item, dict):
            continue
        parsed.append(
            CheckResult(
                name=str(item.get("name") or "").upper(),
                result=str(item.get("result") or "").upper(),
                value=_safe_opt_float(item.get("value")),
                limit=_safe_opt_float(item.get("limit")),
                message=str(item.get("message") or ""),
            )
        )
    return parsed


def extract_yearly_sharpes(yearly_payload: dict[str, Any] | None) -> dict[str, float]:
    """Parse `/alphas/{id}/recordsets/yearly-stats` response cleanly."""
    if not isinstance(yearly_payload, dict):
        return {}
    schema = yearly_payload.get("schema", {})
    props = schema.get("properties", []) if isinstance(schema, dict) else []
    records = yearly_payload.get("records", [])
    if not props or not records:
        return {}

    names = [str(p.get("name", "")).lower() for p in props]
    try:
        year_idx = names.index("year")
        sharpe_idx = names.index("sharpe")
    except ValueError:
        return {}

    out: dict[str, float] = {}
    for row in records:
        if isinstance(row, list) and len(row) > max(year_idx, sharpe_idx):
            yr = str(row[year_idx])
            val = _safe_opt_float(row[sharpe_idx])
            if val is not None:
                out[yr] = round(val, 2)
    return out


def compute_rating(fitness: float, delay: int = 1) -> str:
    mult = 1.0 if delay == 1 else 1.3
    if fitness > 2.5 * mult:
        return "Spectacular"
    if fitness > 2.0 * mult:
        return "Excellent"
    if fitness > 1.5 * mult:
        return "Good"
    if fitness > 1.0 * mult:
        return "Average"
    return "Needs Improvement"


def evaluate_alpha(
    alpha_data: dict[str, Any],
    cfg: MinerConfig,
    *,
    check_payload: dict[str, Any] | None = None,
    yearly_payload: dict[str, Any] | None = None,
    self_corr_override: float | None = None,
) -> AlphaEvaluation:
    """Evaluate a simulated alpha against BRAIN gates and research quality standards."""
    alpha_id = str(alpha_data.get("id") or "")
    is_block = alpha_data.get("is") or {}

    sharpe = _safe_float(is_block.get("sharpe"))
    fitness = _safe_float(is_block.get("fitness"))
    turnover = _safe_float(is_block.get("turnover"))
    returns = _safe_float(is_block.get("returns"))
    drawdown = _safe_float(is_block.get("drawdown"))
    margin = _safe_float(is_block.get("margin"))
    long_count = int(_safe_float(is_block.get("longCount")))
    short_count = int(_safe_float(is_block.get("shortCount")))
    rating = str(alpha_data.get("grade") or compute_rating(fitness, cfg.delay))

    # Prefer /check payload checks if present, as they contain finalized SELF_CORRELATION
    raw_checks = None
    if isinstance(check_payload, dict):
        if isinstance(check_payload.get("is"), dict) and check_payload["is"].get("checks"):
            raw_checks = check_payload["is"]["checks"]
        elif check_payload.get("checks"):
            raw_checks = check_payload["checks"]
    if raw_checks is None:
        raw_checks = is_block.get("checks") or []

    checks = parse_checks(raw_checks)
    yearly_sharpes = extract_yearly_sharpes(yearly_payload)

    unit_warnings: list[str] = []
    failing_checks: list[str] = []
    pending_checks: list[str] = []
    self_corr: float | None = self_corr_override
    self_corr_passed = False

    for c in checks:
        if c.name == "UNITS" and c.result in {"WARNING", "FAIL"}:
            unit_warnings.append(c.message or f"UNITS {c.result}")
        elif c.result == "FAIL":
            failing_checks.append(f"{c.name} (value={c.value}, limit={c.limit})")
        elif c.result == "PENDING":
            pending_checks.append(c.name)

        if c.name == "SELF_CORRELATION":
            if c.value is not None and self_corr is None:
                self_corr = c.value
            if c.result == "PASS":
                self_corr_passed = True

    diagnostics: list[str] = []
    if sharpe < cfg.min_sharpe:
        diagnostics.append(
            f"LOW_SHARPE: {sharpe:.2f} < {cfg.min_sharpe:.2f}. "
            + ("Signal may be sign-inverted!" if sharpe < -0.5 else "Try combining orthogonal pillar or own-history ts_rank.")
        )
    if fitness < cfg.min_fitness:
        diagnostics.append(
            f"LOW_FITNESS: {fitness:.2f} < {cfg.min_fitness:.2f}. "
            "Check Turnover sweet spot (10%-18% via Decay) and Returns (quantile or signed_power(..., 2/3))."
        )
    if turnover < cfg.min_turnover:
        diagnostics.append(
            f"LOW_TURNOVER: {turnover:.2%} < {cfg.min_turnover:.2%}. Shorten ts_rank/ts_decay window or reduce Decay."
        )
    if turnover > cfg.max_turnover:
        diagnostics.append(
            f"HIGH_TURNOVER: {turnover:.2%} > {cfg.max_turnover:.2%}. Increase Decay (6-12) or add ts_decay_linear."
        )
    if unit_warnings:
        diagnostics.append("UNIT_WARNING: Remove scalar +0.0001 or wrap cross-unit inputs in zscore()/rank().")
    if self_corr is not None and self_corr >= cfg.max_self_corr and not self_corr_passed:
        diagnostics.append(
            f"HIGH_SELF_CORRELATION: {self_corr:.2f} >= {cfg.max_self_corr:.2f}. "
            "Switch dataset, horizon, neutralization, or bucket-neutralize against overlapping factor."
        )
    if yearly_sharpes:
        neg_years = [yr for yr, s in yearly_sharpes.items() if s < 0]
        if neg_years:
            diagnostics.append(f"NEGATIVE_YEARS: {neg_years} ({yearly_sharpes}).")

    # Pre-check gate (run BEFORE calling expensive /check endpoint)
    pre_fails = [f for f in failing_checks if not f.startswith("SELF_CORRELATION")]
    passes_pre_check = (
        sharpe >= cfg.min_sharpe
        and fitness >= cfg.min_fitness
        and cfg.min_turnover < turnover < cfg.max_turnover
        and not pre_fails
        and (not cfg.require_zero_unit_warnings or not unit_warnings)
    )

    # Full submission gate (requires finalized check_payload with zero hard FAILs)
    passes_submission = (
        passes_pre_check
        and not failing_checks
        and not any(p in HARD_REQUIRED_PASS_CHECKS for p in pending_checks)
        and (
            self_corr_passed
            or (self_corr is not None and self_corr < cfg.max_self_corr)
        )
    )

    # Ranking score for feedback/refinement prioritization
    consistency_bonus = 0.0
    if yearly_sharpes:
        pos_ratio = sum(1 for v in yearly_sharpes.values() if v > 0) / len(yearly_sharpes)
        consistency_bonus = 0.35 * pos_ratio
    dd_penalty = max(0.0, drawdown - cfg.max_drawdown_soft) * 2.0
    unit_penalty = 0.25 * len(unit_warnings)
    composite_score = round(fitness + 0.35 * sharpe + consistency_bonus - dd_penalty - unit_penalty, 4)

    return AlphaEvaluation(
        alpha_id=alpha_id,
        sharpe=sharpe,
        fitness=fitness,
        turnover=turnover,
        returns=returns,
        drawdown=drawdown,
        margin=margin,
        long_count=long_count,
        short_count=short_count,
        rating=rating,
        is_checks=checks,
        yearly_sharpes=yearly_sharpes,
        self_correlation=self_corr,
        unit_warnings=unit_warnings,
        failing_checks=failing_checks,
        pending_checks=pending_checks,
        passes_pre_check=passes_pre_check,
        passes_submission=passes_submission,
        composite_score=composite_score,
        diagnostics=diagnostics,
    )
