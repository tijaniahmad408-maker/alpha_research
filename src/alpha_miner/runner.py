"""Main daily orchestrator: mine, guard, simulate, check self-corr, and submit up to 2 unique alphas."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any

from .brain_client import (
    BrainAPIError,
    BrainAuthBlockedError,
    BrainClient,
    BrainQuotaExhaustedError,
    SimulationCandidate,
)
from .config import MinerConfig, load_config
from .evaluator import evaluate_alpha
from .guards import normalize_expression, validate_expression
from .llm_generator import generate_gemini_candidates, mutate_promising_candidates
from .memory import MinerMemory, count_submitted_today_ny, now_ny
from .seed_bank import build_seed_candidates

logger = logging.getLogger(__name__)


def _write_github_summary(markdown: str) -> None:
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(markdown + "\n")
    except OSError as exc:
        logger.warning("Could not write GITHUB_STEP_SUMMARY: %s", exc)


def _format_summary_md(run_report: dict[str, Any]) -> str:
    lines = [
        "## Daily WorldQuant BRAIN Alpha Miner Report",
        f"- **Date (NY/EST):** `{run_report['date_ny']}`",
        f"- **Mode:** `{'AUTO-SUBMIT' if run_report['auto_submit'] else 'DRY-RUN (no submissions)'}`",
        f"- **Submitted Today (before run -> after run):** `{run_report['submitted_before']}` -> `{run_report['submitted_after']}` / `{run_report['target']}`",
        f"- **Simulations Executed This Run:** `{run_report['simulations_run']}`",
        f"- **Stop Reason:** {run_report['stop_reason']}",
    ]
    if run_report.get("submitted_this_run"):
        lines.append("\n### Newly Submitted Alphas")
        lines.append("| Alpha ID | Name | Cluster | Univ / Neut / Decay | Sharpe | Fitness | TO | Self-Corr |")
        lines.append("|---|---|---|---|---:|---:|---:|---:|")
        for s in run_report["submitted_this_run"]:
            sc = f"{s['self_corr']:.2f}" if s.get("self_corr") is not None else "PASS"
            lines.append(
                f"| `{s['alpha_id']}` | `{s['name']}` | `{s['cluster']}` | "
                f"{s['universe']}/{s['neutralization']}/{s['decay']} | "
                f"{s['sharpe']:.2f} | {s['fitness']:.2f} | {s['turnover']:.2%} | {sc} |"
            )
    if run_report.get("top_candidates"):
        lines.append("\n### Top Simulated Candidates This Run")
        lines.append("| Alpha ID | Name | Cluster | Sharpe | Fitness | TO | Self-Corr | Pre-Check | Notes |")
        lines.append("|---|---|---|---:|---:|---:|---:|---|---|")
        for t in run_report["top_candidates"][:10]:
            sc = f"{t['self_corr']:.2f}" if t.get("self_corr") is not None else "-"
            notes = "; ".join(t.get("diagnostics") or [])[:120]
            lines.append(
                f"| `{t['alpha_id']}` | `{t['name']}` | `{t['cluster']}` | "
                f"{t['sharpe']:.2f} | {t['fitness']:.2f} | {t['turnover']:.2%} | {sc} | "
                f"{'PASS' if t['passes_pre_check'] else 'FAIL'} | {notes} |"
            )
    return "\n".join(lines)


def _select_valid_batch(
    pool: list[SimulationCandidate],
    *,
    batch_size: int,
    universe_default: str,
    existing_exprs: set[str],
    submitted_exprs: list[str],
) -> list[SimulationCandidate]:
    selected: list[SimulationCandidate] = []
    seen_now: set[str] = set()
    for cand in pool:
        if len(selected) >= batch_size:
            break
        guard = validate_expression(
            cand.expression,
            universe=cand.universe or universe_default,
            existing_expressions=existing_exprs | seen_now,
            submitted_expressions=submitted_exprs,
        )
        if not guard.valid:
            logger.info("Guard rejected '%s' (%s): %s", cand.name, cand.cluster, "; ".join(guard.reasons))
            continue
        selected.append(cand)
        seen_now.add(guard.normalized_expression)
    return selected


def run_daily_miner(
    cfg: MinerConfig,
    *,
    client: BrainClient | None = None,
    llm_generator=generate_gemini_candidates,
) -> dict[str, Any]:
    """Execute the daily generate -> guard -> simulate -> check -> submit loop."""
    today_ny = now_ny().strftime("%Y-%m-%d")
    memory = MinerMemory.load(cfg.history_path, cfg.registry_path)

    api = client or BrainClient(
        cfg.wq_email,
        cfg.wq_password,
        base_url=cfg.api_base_url,
        timeout_sec=cfg.request_timeout_sec,
        max_poll_wait_sec=cfg.max_poll_wait_sec,
    )

    api.authenticate()
    os_alphas = api.list_os_alphas()
    newly_synced = memory.sync_live_submitted(os_alphas)
    submitted_before = count_submitted_today_ny(os_alphas, today_ny=today_ny)
    logger.info(
        "Synced %d new OS alpha(s). Submitted today (%s NY): %d / %d.",
        newly_synced,
        today_ny,
        submitted_before,
        cfg.daily_submit_target,
    )

    report: dict[str, Any] = {
        "date_ny": today_ny,
        "auto_submit": cfg.enable_auto_submit,
        "target": cfg.daily_submit_target,
        "submitted_before": submitted_before,
        "submitted_after": submitted_before,
        "simulations_run": 0,
        "submitted_this_run": [],
        "top_candidates": [],
        "stop_reason": "",
    }

    if submitted_before >= cfg.daily_submit_target:
        report["stop_reason"] = f"Daily target already met ({submitted_before}/{cfg.daily_submit_target})."
        memory.record_run(report)
        memory.save()
        _write_github_summary(_format_summary_md(report))
        return report

    seed_queue = build_seed_candidates(
        region=cfg.region,
        delay=cfg.delay,
        truncation=cfg.truncation,
        focus_clusters=cfg.focus_clusters,
    )
    run_trials: list[dict[str, Any]] = []
    submitted_now = submitted_before
    sims_run = 0
    stop_reason = "Reached max simulations budget."

    while submitted_now < cfg.daily_submit_target and sims_run < cfg.max_simulations_per_run:
        remaining_budget = cfg.max_simulations_per_run - sims_run
        batch_cap = min(cfg.batch_size, remaining_budget)
        existing_exprs = memory.known_expressions()
        submitted_exprs = memory.submitted_expressions()

        # Build candidate pool: deterministic mutations of promising trials + remaining seeds + Gemini LLM
        promising = sorted(
            [t for t in run_trials if (t.get("sharpe") or 0.0) >= 0.7 or (t.get("sharpe") or 0.0) <= -0.7],
            key=lambda x: abs(float(x.get("sharpe") or 0.0)),
            reverse=True,
        )
        pool: list[SimulationCandidate] = []
        pool.extend(mutate_promising_candidates(cfg, promising))
        pool.extend(seed_queue)

        selected = _select_valid_batch(
            pool,
            batch_size=batch_cap,
            universe_default="TOP3000",
            existing_exprs=existing_exprs,
            submitted_exprs=submitted_exprs,
        )

        # Top up (or explore fresh hypotheses) via Google Gemini API when available
        if len(selected) < batch_cap and cfg.gemini_api_key:
            need = max(batch_cap - len(selected), min(4, remaining_budget))
            llm_cands = llm_generator(
                cfg,
                count=need,
                recent_trials=memory.recent_lessons(12),
                submitted_summaries=memory.registry.get("submitted", []),
            )
            extra = _select_valid_batch(
                llm_cands,
                batch_size=batch_cap - len(selected),
                universe_default="TOP3000",
                existing_exprs=existing_exprs | {normalize_expression(c.expression) for c in selected},
                submitted_exprs=submitted_exprs,
            )
            selected.extend(extra)

        if not selected:
            stop_reason = "No new valid unique candidates available (add GEMINI_API_KEY or expand seed bank)."
            break

        logger.info("Running simulation batch of %d candidate(s) (budget used: %d/%d).", len(selected), sims_run, cfg.max_simulations_per_run)
        try:
            sim_outcomes = api.run_simulations_batch(selected, max_concurrent=cfg.max_concurrent_sims)
        except BrainQuotaExhaustedError as exc:
            stop_reason = str(exc)
            logger.warning("%s", exc)
            break

        for cand, sim_data, sim_err in sim_outcomes:
            sims_run += 1
            if sim_err or not sim_data:
                err_entry = {
                    "alpha_id": "",
                    "name": cand.name,
                    "cluster": cand.cluster,
                    "source": cand.source,
                    "universe": cand.universe,
                    "neutralization": cand.neutralization,
                    "decay": cand.decay,
                    "expression": cand.expression,
                    "status": "ERROR",
                    "sharpe": 0.0,
                    "fitness": 0.0,
                    "turnover": 0.0,
                    "drawdown": 0.0,
                    "self_corr": None,
                    "passes_pre_check": False,
                    "diagnostics": [sim_err or "Unknown simulation error"],
                }
                memory.record_trial(err_entry)
                run_trials.append(err_entry)
                continue

            alpha_id = str(sim_data["alpha"])
            alpha_data = api.get_alpha(alpha_id)
            yearly_data = api.get_yearly_stats(alpha_id)
            ev = evaluate_alpha(alpha_data, cfg, yearly_payload=yearly_data)

            check_payload = None
            if ev.passes_pre_check:
                logger.info(
                    "Candidate %s (%s) passed IS pre-check (Sharpe=%.2f, Fitness=%.2f, TO=%.2f%%); running /check.",
                    alpha_id,
                    cand.name,
                    ev.sharpe,
                    ev.fitness,
                    ev.turnover * 100,
                )
                try:
                    check_payload = api.check_alpha(alpha_id)
                    ev = evaluate_alpha(
                        alpha_data,
                        cfg,
                        check_payload=check_payload,
                        yearly_payload=yearly_data,
                    )
                except BrainAPIError as exc:
                    ev.diagnostics.append(f"CHECK_ERROR: {exc}")

            status = "SIMULATED"
            if ev.passes_submission:
                if cfg.enable_auto_submit and submitted_now < cfg.daily_submit_target:
                    ok, msg = api.submit_alpha(alpha_id)
                    if ok:
                        status = "SUBMITTED"
                        submitted_now += 1
                        sub_entry = {
                            "alpha_id": alpha_id,
                            "name": cand.name,
                            "cluster": cand.cluster,
                            "hypothesis": cand.hypothesis,
                            "universe": cand.universe,
                            "neutralization": cand.neutralization,
                            "decay": cand.decay,
                            "date_submitted_ny": today_ny,
                            "sharpe": ev.sharpe,
                            "fitness": ev.fitness,
                            "turnover": ev.turnover,
                            "returns": ev.returns,
                            "drawdown": ev.drawdown,
                            "margin": ev.margin,
                            "self_corr": ev.self_correlation,
                            "expression": cand.expression,
                            "source": cand.source,
                        }
                        memory.record_submission(sub_entry)
                        report["submitted_this_run"].append(sub_entry)
                        logger.info("SUBMITTED %s (%d/%d today)!", alpha_id, submitted_now, cfg.daily_submit_target)
                    else:
                        status = "SUBMIT_REJECTED"
                        ev.diagnostics.append(msg)
                        logger.warning("Submit rejected for %s: %s", alpha_id, msg)
                else:
                    status = "READY_TO_SUBMIT"

            trial_entry = {
                "alpha_id": alpha_id,
                "name": cand.name,
                "cluster": cand.cluster,
                "source": cand.source,
                "universe": cand.universe,
                "neutralization": cand.neutralization,
                "decay": cand.decay,
                "expression": cand.expression,
                "status": status,
                "rating": ev.rating,
                "sharpe": ev.sharpe,
                "fitness": ev.fitness,
                "turnover": ev.turnover,
                "returns": ev.returns,
                "drawdown": ev.drawdown,
                "margin": ev.margin,
                "yearly_sharpes": ev.yearly_sharpes,
                "self_corr": ev.self_correlation,
                "passes_pre_check": ev.passes_pre_check,
                "passes_submission": ev.passes_submission,
                "composite_score": ev.composite_score,
                "diagnostics": ev.diagnostics,
            }
            memory.record_trial(trial_entry)
            run_trials.append(trial_entry)
            memory.save()

            if submitted_now >= cfg.daily_submit_target:
                stop_reason = f"Daily target achieved ({submitted_now}/{cfg.daily_submit_target} submitted)."
                break

    report["submitted_after"] = submitted_now
    report["simulations_run"] = sims_run
    report["stop_reason"] = stop_reason
    report["top_candidates"] = sorted(
        [t for t in run_trials if t.get("alpha_id")],
        key=lambda x: float(x.get("composite_score") or -999.0),
        reverse=True,
    )[:10]

    memory.record_run(
        {
            "date_ny": today_ny,
            "auto_submit": cfg.enable_auto_submit,
            "submitted_before": submitted_before,
            "submitted_after": submitted_now,
            "simulations_run": sims_run,
            "stop_reason": stop_reason,
            "submitted_ids": [s["alpha_id"] for s in report["submitted_this_run"]],
        }
    )
    memory.save()
    _write_github_summary(_format_summary_md(report))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Daily WorldQuant BRAIN orthogonal alpha miner.")
    parser.add_argument("--dry-run", action="store_true", help="Never submit alphas (simulate & check only).")
    parser.add_argument("--auto-submit", action="store_true", help="Allow submitting up to target passing unique alphas.")
    parser.add_argument("--target", type=int, default=None, help="Daily submission target (default: 2).")
    parser.add_argument("--max-sims", type=int, default=None, help="Max simulations per run.")
    parser.add_argument("--focus", type=str, default=None, help="Comma-separated focus cluster filter.")
    parser.add_argument("--env-file", type=str, default=".env", help="Path to optional local .env file.")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    overrides: dict[str, object] = {}
    if args.dry_run:
        overrides["enable_auto_submit"] = False
    elif args.auto_submit:
        overrides["enable_auto_submit"] = True
    if args.target is not None:
        overrides["daily_submit_target"] = max(1, args.target)
    if args.max_sims is not None:
        overrides["max_simulations_per_run"] = max(1, args.max_sims)
    if args.focus:
        overrides["focus_clusters"] = tuple(c.strip() for c in args.focus.split(",") if c.strip())

    cfg = load_config(env_file=Path(args.env_file) if args.env_file else None, overrides=overrides)

    try:
        report = run_daily_miner(cfg)
    except BrainAuthBlockedError as exc:
        logger.error("AUTH BLOCKED: %s", exc)
        _write_github_summary(f"## Daily Alpha Miner Blocked\n- **Reason:** {exc}")
        return 2
    except BrainAPIError as exc:
        logger.error("BRAIN API ERROR: %s", exc)
        _write_github_summary(f"## Daily Alpha Miner Error\n- **Error:** {exc}")
        return 1

    print(_format_summary_md(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
