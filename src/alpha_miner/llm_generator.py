"""Google Gemini (google-genai) hypothesis generator and diagnostic refiner."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from .brain_client import SimulationCandidate
from .config import MinerConfig
from .guards import BASE_OPERATORS

logger = logging.getLogger(__name__)

# Compact verified field catalog embedded in the LLM prompt so Gemini never hallucinates fields
VERIFIED_FIELDS_SUMMARY = """
Verified USA Delay-1 fields (ONLY use these exact IDs):
- pv1 (Matrix): open, high, low, close, vwap, volume, adv20, returns, cap, sharesout, dividend, split, adjfactor
- pv1 (Group): market, sector, industry, subindustry, country, currency, exchange
- model16 (Matrix, 0-quota underutilized! Note: inverted sign works better!): analyst_revision_rank_derivative, cashflow_efficiency_rank_derivative, composite_factor_score_derivative, earnings_certainty_rank_derivative, growth_potential_rank_derivative, multi_factor_acceleration_score_derivative, multi_factor_static_score_derivative, relative_valuation_rank_derivative, fscore_bfl_growth, fscore_bfl_momentum, fscore_bfl_profitability, fscore_bfl_quality, fscore_bfl_value, fscore_bfl_surface, fscore_bfl_surface_accel, fscore_bfl_total
- model51 (Matrix): beta_last_30_days_spy, beta_last_60_days_spy, beta_last_90_days_spy, beta_last_360_days_spy, correlation_last_30_days_spy, correlation_last_60_days_spy, correlation_last_90_days_spy, correlation_last_360_days_spy, systematic_risk_last_60_days, unsystematic_risk_last_60_days
- fundamental2 (Footnotes Matrix, use ts_backfill(..., 252)): common_stock_shares_outstanding_count, allocated_sbp_expense_total, net_deferred_tax_assets_liabilities_2, income_tax_expense_total_3, deferred_tax_liabilities_total_4, unrecognized_compensation_cost_nonvested_awards, deferred_tax_assets_net_value, income_taxes_paid_total, operating_leases_minimum_payments_due_year2, ppe_gross_value, share_award_expense_total, income_tax_expense_total, net_interest_paid, debt_repayments_total_2, future_minimum_operating_lease_payments, comprehensive_income_net_tax, deferred_tax_assets_loss_carryforward
- fundamental6 (Matrix, use ts_backfill(..., 120)): revenue, sales, sales_growth, cogs, fnd6_newa1v1300_gp, operating_expense, sga_expense, rd_expense, ebitda, ebit, depre_amort, interest_expense, pretax_income, income_tax, income, cashflow, cashflow_invst, cashflow_fin, cashflow_dividends, capex, fnd6_aqc, assets, assets_curr, cash, cash_st, receivable, inventory, inventory_turnover, ppent, goodwill, fnd6_intan, working_capital, invested_capital, liabilities, liabilities_curr, fnd6_drc, fnd6_drlt, debt, debt_lt, debt_st, equity, retained_earnings, bookvalue_ps, return_assets, return_equity, employee
- analyst4 (Matrix — AVOID anl4_dez1* and anl4_fs_detail_estimates_advanced_af_nd_grossincome_mean!): actual_eps_value_quarterly, actual_sales_value_annual, ebitda_reported_value, anl4_qfv4_median_eps, anl4_afv4_median_eps, earnings_per_share_standard_deviation, sales_estimate_average_annual, sales_estimate_median_quarterly, sales_estimate_dispersion, ebit_avg, ebit_stddev, sales_max_guidance_quarterly, sales_min_guidance_quarterly, operating_profit_max_guidance_qtr, max_free_cashflow_guidance, min_free_cashflow_guidance
- analyst4 (Vector — wrap in vec_avg/vec_sum): sales_estimate_value, sales_previous_estimate_value, anl4_fs_detail_rec_v4_nd_estimate
- news18 (Matrix, use ts_backfill(..., 20/60)): mean_event_novelty_score, mean_earnings_evaluation_sentiment, mean_merger_acquisition_sentiment, mean_news_impact_projection, mean_composite_sentiment_score, mean_equity_sentiment_score, mean_editorial_commentary_sentiment, mean_corporate_action_sentiment, mean_event_sentiment_score, mean_entity_relevance_score
- socialmedia12 (Matrix): scl12_buzz, scl12_sentiment, snt_buzz, snt_buzz_bfl, snt_buzz_ret, snt_value
- socialmedia8 (Matrix): snt_social_value, snt_social_volume
- pv13 (Group — wrap in densify()): pv13_h_min2_3000_sector, pv13_r2_min2_3000_sector, pv13_r2_min20_3000_sector, pv13_h_min2_focused_pureplay_3000_sector
- pv13 (Matrix — exact spellings!): rel_num_all, rel_ret_comp, pv13_custretsig_retsig, pv13_com_rk_au, pv13_ompetitorgraphrank_hub_rank, pv13_com_page_rank, rel_num_comp, pv13_ustomergraphrank_auth_rank, pv13_ustomergraphrank_hub_rank, pv13_ustomergraphrank_page_rank, rel_num_part
- option8 (Matrix — AVOID pairing with pcr_oi_*!): historical_volatility_30, historical_volatility_60, parkinson_volatility_30, parkinson_volatility_60, implied_volatility_mean_30, implied_volatility_mean_60, implied_volatility_mean_180, implied_volatility_mean_skew_60
- option9 (Matrix — AVOID pairing with implied_volatility_call_*!): forward_price_60, forward_price_90, call_breakeven_60, put_breakeven_60, pcr_vol_all
""".strip()

_ALLOWED_UNIVERSES = {"TOP3000", "TOP2000", "TOP1000", "TOP500", "TOP200", "TOPSP500"}
_ALLOWED_NEUTS = {"NONE", "MARKET", "SECTOR", "INDUSTRY", "SUBINDUSTRY"}
_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    raw = (text or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [x for x in parsed if isinstance(x, dict)]
    except json.JSONDecodeError:
        pass
    match = _JSON_ARRAY_RE.search(raw)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, list):
                return [x for x in parsed if isinstance(x, dict)]
        except json.JSONDecodeError:
            pass
    return []


def _build_prompt(
    cfg: MinerConfig,
    *,
    count: int,
    recent_trials: list[dict[str, Any]],
    submitted_summaries: list[dict[str, Any]],
) -> str:
    ops_csv = ", ".join(sorted(BASE_OPERATORS))
    submitted_text = "\n".join(
        f"- {s.get('alpha_id')} ({s.get('universe')}, {s.get('cluster')}): {str(s.get('expression') or '')[:180]}"
        for s in submitted_summaries[-20:]
    ) or "- (none)"

    recent_text = "\n".join(
        f"- [{t.get('cluster')}] {t.get('name')} ({t.get('universe')}/{t.get('neutralization')}/d={t.get('decay')}): "
        f"Sharpe={t.get('sharpe')}, Fit={t.get('fitness')}, TO={t.get('turnover')}, "
        f"DD={t.get('drawdown')}, SelfCorr={t.get('self_corr')}, Diag={t.get('diagnostics')}"
        for t in recent_trials[-12:]
    ) or "- (no prior trials yet)"

    focus_line = (
        f"Focus clusters: {', '.join(cfg.focus_clusters)}."
        if cfg.focus_clusters
        else "Prioritize untouched orthogonal families: model16 (0-quota), model51, fundamental2 footnotes, fundamental6 working capital/Novy-Marx/buyback, news18, socialmedia8/12, pv13 competitor/graph, pv1 non-intraday Spearman."
    )

    return f"""You are a quantitative researcher following Igor Tulchinsky's book *Finding Alphas* (Ch. 1-34) for WorldQuant BRAIN (USA, Delay 1, Equity, Fast Expression, Base tier).

Task: Propose exactly {count} ORIGINAL, ORTHOGONAL, non-overfitted Fast Expression alpha candidates that can PASS all BRAIN gates:
- Sharpe >= {cfg.min_sharpe}, Fitness >= {cfg.min_fitness}, 1% < Turnover < 70% (sweet spot 10%-18%), Weight < 10%, Sub-Universe PASS, 0 UNITS warnings, and SELF_CORRELATION < {cfg.max_self_corr}.

Strict rules:
1. ONLY use these 66 base operators: {ops_csv}
2. NEVER use ts_min, ts_max, ts_ir, ts_skewness, group_median, vector_neut, regression_neut, vec_max, vec_min, vec_count, decay_linear, stddev, correlation, delay, delta, or IndNeutralize.
3. NEVER add scalar epsilon (+ 0.0001 / - 0.0001). Divide cleanly (x / y).
4. NEVER use hump=0.01 on TOP3000/TOP2000. Control turnover via Decay (4-12) or ts_decay_linear.
5. Wrap returns and rel_ret_* in zscore() inside ts_regression().
6. Combine partial-coverage signals centered around 0 (e.g., ts_rank(...) - 0.5) using add(a, b, ..., filter=true) to preserve full cross-sectional breadth!
7. Prefer own-history changes (ts_rank(..., 252), ts_zscore(..., 60), ts_delta(..., 252)) over static fundamental levels.
8. Use ONLY clean round lookbacks (5, 10, 20, 60, 120, 252) and clean conviction transforms (quantile, signed_power(..., 2), signed_power(..., 3)). Zero magic decimals!
9. STRICT UNIQUENESS: DO NOT use close/open, horro, pcr_oi_* + implied_volatility_call_*, anl4_dez1*, or anl4_fs_detail_estimates_advanced_af_nd_grossincome_mean.

{VERIFIED_FIELDS_SUMMARY}

{focus_line}

Existing SUBMITTED alphas to AVOID overlapping:
{submitted_text}

Recent simulation diagnostics (learn from failures and improve promising leads!):
{recent_text}

Output ONLY a JSON array of {count} objects with exact keys:
- "cluster": short uppercase tag (e.g., "CL-9_MODEL16_OPT")
- "name": short snake_case name
- "hypothesis": 1-sentence economic intuition grounded in Finding Alphas
- "universe": one of "TOP3000", "TOP2000", "TOP1000", "TOP500"
- "neutralization": one of "MARKET", "SECTOR", "INDUSTRY", "SUBINDUSTRY", "NONE"
- "decay": integer 0..12
- "expression": valid multi-line or single-line Fast Expression (statements separated by `;`, final line is output expression)
"""


def generate_gemini_candidates(
    cfg: MinerConfig,
    *,
    count: int = 6,
    recent_trials: list[dict[str, Any]] | None = None,
    submitted_summaries: list[dict[str, Any]] | None = None,
) -> list[SimulationCandidate]:
    """Call Google Gemini API (`google-genai`) to generate fresh orthogonal alphas."""
    if not cfg.gemini_api_key:
        logger.info("GEMINI_API_KEY not set; skipping LLM generation and using curated seed bank.")
        return []

    try:
        from google import genai
    except ImportError:
        logger.warning("google-genai package is not installed; skipping LLM generation.")
        return []

    prompt = _build_prompt(
        cfg,
        count=count,
        recent_trials=recent_trials or [],
        submitted_summaries=submitted_summaries or [],
    )

    try:
        client = genai.Client(api_key=cfg.gemini_api_key)
        response = client.models.generate_content(
            model=cfg.gemini_model,
            contents=prompt,
        )
        raw_items = _extract_json_array(getattr(response, "text", "") or "")
    except Exception as exc:
        logger.warning("Gemini generation failed (%s); falling back to curated seed bank.", exc)
        return []

    candidates: list[SimulationCandidate] = []
    for item in raw_items:
        expr = str(item.get("expression") or "").strip()
        if not expr:
            continue
        universe = str(item.get("universe") or "TOP3000").strip().upper()
        if universe not in _ALLOWED_UNIVERSES:
            universe = "TOP3000"
        neut = str(item.get("neutralization") or "SUBINDUSTRY").strip().upper()
        if neut not in _ALLOWED_NEUTS:
            neut = "SUBINDUSTRY"
        try:
            decay = max(0, min(20, int(item.get("decay", 6))))
        except (TypeError, ValueError):
            decay = 6

        candidates.append(
            SimulationCandidate(
                cluster=str(item.get("cluster") or "CL-GEMINI").strip().upper()[:40],
                name=str(item.get("name") or "gemini_candidate").strip()[:60],
                hypothesis=str(item.get("hypothesis") or "LLM-generated orthogonal hypothesis.").strip()[:240],
                expression=expr,
                universe=universe,
                neutralization=neut,
                decay=decay,
                truncation=cfg.truncation,
                delay=cfg.delay,
                region=cfg.region,
                source=f"gemini:{cfg.gemini_model}",
            )
        )

    logger.info("Gemini returned %d structured candidate(s).", len(candidates))
    return candidates


def mutate_promising_candidates(
    cfg: MinerConfig,
    promising_trials: list[dict[str, Any]],
) -> list[SimulationCandidate]:
    """Deterministic Finding-Alphas refinements (sign flip, tail conviction, decay, TOP1000)."""
    mutations: list[SimulationCandidate] = []
    for trial in promising_trials[:3]:
        expr = str(trial.get("expression") or "").strip()
        if not expr:
            continue
        sharpe = float(trial.get("sharpe") or 0.0)
        turnover = float(trial.get("turnover") or 0.0)
        decay = int(trial.get("decay") or 6)
        universe = str(trial.get("universe") or "TOP3000")
        neut = str(trial.get("neutralization") or "SUBINDUSTRY")
        cluster = str(trial.get("cluster") or "CL-REFINE")
        name = str(trial.get("name") or "cand")

        lines = [ln.strip() for ln in expr.split(";") if ln.strip()]
        if not lines:
            continue
        prefix = ";\n".join(lines[:-1])
        last = lines[-1]

        def _wrap(new_last: str) -> str:
            return f"{prefix};\n{new_last}" if prefix else new_last

        # 1. Strong negative Sharpe -> test clean sign flip
        if sharpe < -0.7:
            mutations.append(
                SimulationCandidate(
                    cluster=cluster,
                    name=f"{name}_neg",
                    hypothesis="Sign-flip of strongly negative orthogonal signal.",
                    expression=_wrap(f"-({last})"),
                    universe=universe,
                    neutralization=neut,
                    decay=decay,
                    truncation=cfg.truncation,
                    delay=cfg.delay,
                    region=cfg.region,
                    source="mutation:sign_flip",
                )
            )
            continue

        # 2. High turnover -> increase Decay
        if turnover > 0.25 and decay < 12:
            mutations.append(
                SimulationCandidate(
                    cluster=cluster,
                    name=f"{name}_d{min(12, decay + 4)}",
                    hypothesis="Smooth turnover into 10%-18% Fitness sweet spot via higher Decay.",
                    expression=expr,
                    universe=universe,
                    neutralization=neut,
                    decay=min(12, decay + 4),
                    truncation=cfg.truncation,
                    delay=cfg.delay,
                    region=cfg.region,
                    source="mutation:decay_up",
                )
            )

        # 3. Good Sharpe (>= 0.8) but low Returns/Fitness -> quadratic conviction
        if sharpe >= 0.8 and "signed_power(" not in last:
            mutations.append(
                SimulationCandidate(
                    cluster=cluster,
                    name=f"{name}_quad",
                    hypothesis="Ch. 13 smooth quadratic tail conviction to lift Returns & Fitness.",
                    expression=_wrap(f"signed_power(quantile({last}), 2)"),
                    universe=universe,
                    neutralization=neut,
                    decay=max(4, min(12, decay + 2)),
                    truncation=cfg.truncation,
                    delay=cfg.delay,
                    region=cfg.region,
                    source="mutation:quad_conviction",
                )
            )

        # 4. Test TOP1000 liquid edition + Industry neutralization switch
        alt_univ = "TOP1000" if universe == "TOP3000" else "TOP3000"
        alt_neut = "INDUSTRY" if neut == "SUBINDUSTRY" else "SUBINDUSTRY"
        mutations.append(
            SimulationCandidate(
                cluster=cluster,
                name=f"{name}_{alt_univ.lower()}",
                hypothesis=f"Test robustness on {alt_univ} with {alt_neut} neutralization (Ch. 16).",
                expression=expr,
                universe=alt_univ,
                neutralization=alt_neut,
                decay=decay,
                truncation=cfg.truncation,
                delay=cfg.delay,
                region=cfg.region,
                source="mutation:universe_neut",
            )
        )
    return mutations
