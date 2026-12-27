"""Curated zero-overlap orthogonal seed alphas grounded in Finding Alphas.

Every seed avoids the user's saturated submitted families (options pcr_oi+iv,
intraday close/open horro, returns 2d reversion, and anl4_dez1/QPNmGGXG core)
and uses only verified 66 base-tier operators and exact USA Delay-1 field IDs.
"""

from __future__ import annotations

from .brain_client import SimulationCandidate


def build_seed_candidates(
    *,
    region: str = "USA",
    delay: int = 1,
    truncation: float = 0.08,
    focus_clusters: tuple[str, ...] = (),
) -> list[SimulationCandidate]:
    seeds = [
        # CL-9/10: Zero-quota model16 style acceleration + beta-bucket neutralization
        SimulationCandidate(
            cluster="CL-9_MODEL16_BETA",
            name="m16_beta_bucket_neut",
            hypothesis="Inverted own-history model16 style rank derivatives neutralized within SPY beta deciles to remove 2020 style crash.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=4,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "m1 = -ts_rank(multi_factor_static_score_derivative, 120) + 0.5;\n"
                "m2 = -ts_rank(relative_valuation_rank_derivative, 120) + 0.5;\n"
                "m3 = -ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5;\n"
                "m4 = -ts_rank(earnings_certainty_rank_derivative, 120) + 0.5;\n"
                "raw = quantile(add(m1, m2, m3, m4, filter=true));\n"
                'group_neutralize(raw, densify(bucket(rank(beta_last_60_days_spy), range="0, 1, 0.1")))'
            ),
        ),
        # CL-9/10: model16 (0-quota, +2019/2021/2022) + model51 (+2020/2023)
        SimulationCandidate(
            cluster="CL-9_MODEL16_MODEL51",
            name="m16_plus_m51_decouple",
            hypothesis="Combine model16 own-history style ranks with model51 SPY beta/correlation decoupling and idiosyncratic variance share.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "msig = quantile(add(-ts_rank(multi_factor_static_score_derivative, 120) + 0.5, "
                "-ts_rank(relative_valuation_rank_derivative, 120) + 0.5, "
                "-ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5, "
                "-ts_rank(earnings_certainty_rank_derivative, 120) + 0.5, filter=true));\n"
                "rsig = quantile(add(-ts_rank(beta_last_60_days_spy, 252) + 0.5, "
                "-ts_rank(correlation_last_60_days_spy, 252) + 0.5, "
                "rank(unsystematic_risk_last_60_days) - 0.5, filter=true));\n"
                "quantile(add(msig, rsig, filter=true))"
            ),
        ),
        # CL-4/5: Pure fundamental6 unused (Novy-Marx, WC, buyback, asset growth) + fundamental2 footnotes
        SimulationCandidate(
            cluster="CL-4_5_FORENSIC_WC",
            name="fnd2_wc_novymarx_buyback",
            hypothesis="Abarbanell-Bushee working capital, Novy-Marx gross profitability, share buyback, asset growth, and footnote tax/SBC discipline.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "gp_a = ts_rank((ts_backfill(sales, 120) - ts_backfill(cogs, 120)) / ts_backfill(assets, 120), 252) - 0.5;\n"
                "inv = -ts_rank(ts_backfill(inventory, 120) / ts_backfill(sales, 120), 252) + 0.5;\n"
                "rec = -ts_rank(ts_backfill(receivable, 120) / ts_backfill(sales, 120), 252) + 0.5;\n"
                "drc = ts_rank(ts_backfill(fnd6_drc, 120) / ts_backfill(sales, 120), 252) - 0.5;\n"
                "bb = -ts_rank(ts_delta(sharesout, 252) / ts_delay(sharesout, 252), 252) + 0.5;\n"
                "ag = -ts_rank(ts_delta(ts_backfill(assets, 120), 252) / ts_delay(ts_backfill(assets, 120), 252), 252) + 0.5;\n"
                "fn_tax = ts_rank(ts_backfill(income_taxes_paid_total, 252) / abs(ts_backfill(income_tax_expense_total, 252)), 252) - 0.5;\n"
                "fn_sbc = -ts_rank(ts_backfill(unrecognized_compensation_cost_nonvested_awards, 252) / ts_backfill(ppe_gross_value, 252), 252) + 0.5;\n"
                "quantile(group_zscore(add(gp_a, inv, rec, drc, bb, ag, fn_tax, fn_sbc, filter=true), industry))"
            ),
        ),
        # 4-way untouched orthogonal super-signal
        SimulationCandidate(
            cluster="CL-UNTOUCHED_4WAY",
            name="m16_m51_fnd2_wc_4way",
            hypothesis="Orthogonal boosting of 4 completely untouched families: model16 style ranks + model51 beta/idio + fundamental2 footnotes + fnd6 WC.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "msig = quantile(add(-ts_rank(multi_factor_static_score_derivative, 120) + 0.5, "
                "-ts_rank(relative_valuation_rank_derivative, 120) + 0.5, "
                "-ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5, "
                "-ts_rank(earnings_certainty_rank_derivative, 120) + 0.5, filter=true));\n"
                "rsig = quantile(add(-ts_rank(beta_last_60_days_spy, 252) + 0.5, "
                "-ts_rank(correlation_last_60_days_spy, 252) + 0.5, "
                "rank(unsystematic_risk_last_60_days) - 0.5, filter=true));\n"
                "fn = quantile(group_zscore(add("
                "ts_rank(ts_backfill(income_taxes_paid_total, 252) / abs(ts_backfill(income_tax_expense_total, 252)), 252) - 0.5, "
                "ts_rank(ts_backfill(comprehensive_income_net_tax, 252) / ts_backfill(ppe_gross_value, 252), 252) - 0.5, "
                "-ts_rank(ts_backfill(unrecognized_compensation_cost_nonvested_awards, 252) / ts_backfill(ppe_gross_value, 252), 252) + 0.5, "
                "-ts_rank(ts_backfill(deferred_tax_liabilities_total_4, 252) / ts_backfill(ppe_gross_value, 252), 252) + 0.5, "
                "filter=true), industry));\n"
                "wc = quantile(group_zscore(add("
                "ts_rank((ts_backfill(sales, 120) - ts_backfill(cogs, 120)) / ts_backfill(sales, 120), 252) - 0.5, "
                "-ts_rank(ts_backfill(inventory, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "-ts_rank(ts_backfill(receivable, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "-ts_rank(ts_backfill(sga_expense, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "ts_rank(ts_backfill(fnd6_drc, 120) / ts_backfill(sales, 120), 252) - 0.5, "
                "filter=true), industry));\n"
                "quantile(add(msig, rsig, fn, wc, filter=true))"
            ),
        ),
        # 5-way untouched super-signal adding calm socialmedia + RavenPack news
        SimulationCandidate(
            cluster="CL-UNTOUCHED_5WAY",
            name="m16_m51_fnd2_wc_soc_5way",
            hypothesis="Add calm social attention and backfilled RavenPack composite sentiment onto the 4-way untouched composite.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=8,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "msig = quantile(add(-ts_rank(multi_factor_static_score_derivative, 120) + 0.5, "
                "-ts_rank(relative_valuation_rank_derivative, 120) + 0.5, "
                "-ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5, "
                "-ts_rank(earnings_certainty_rank_derivative, 120) + 0.5, filter=true));\n"
                "rsig = quantile(add(-ts_rank(beta_last_60_days_spy, 252) + 0.5, "
                "-ts_rank(correlation_last_60_days_spy, 252) + 0.5, "
                "rank(unsystematic_risk_last_60_days) - 0.5, filter=true));\n"
                "fn = quantile(group_zscore(add("
                "ts_rank(ts_backfill(income_taxes_paid_total, 252) / abs(ts_backfill(income_tax_expense_total, 252)), 252) - 0.5, "
                "ts_rank(ts_backfill(comprehensive_income_net_tax, 252) / ts_backfill(ppe_gross_value, 252), 252) - 0.5, "
                "-ts_rank(ts_backfill(unrecognized_compensation_cost_nonvested_awards, 252) / ts_backfill(ppe_gross_value, 252), 252) + 0.5, "
                "-ts_rank(ts_backfill(deferred_tax_liabilities_total_4, 252) / ts_backfill(ppe_gross_value, 252), 252) + 0.5, "
                "filter=true), industry));\n"
                "wc = quantile(group_zscore(add("
                "ts_rank((ts_backfill(sales, 120) - ts_backfill(cogs, 120)) / ts_backfill(sales, 120), 252) - 0.5, "
                "-ts_rank(ts_backfill(inventory, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "-ts_rank(ts_backfill(receivable, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "-ts_rank(ts_backfill(sga_expense, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "ts_rank(ts_backfill(fnd6_drc, 120) / ts_backfill(sales, 120), 252) - 0.5, "
                "filter=true), industry));\n"
                "soc = quantile(add(-rank(ts_std_dev(scl12_buzz, 20)) + 0.5, "
                "-rank(ts_zscore(snt_social_volume, 60)) + 0.5, "
                "rank(ts_mean(snt_social_value, 20)) - 0.5, "
                "rank(ts_decay_linear(ts_backfill(mean_composite_sentiment_score, 20), 20)) - 0.5, filter=true));\n"
                "quantile(add(msig, rsig, fn, wc, soc, filter=true))"
            ),
        ),
        # CL-12/13 + pv1 Spearman (zero fundamental, zero option, zero intraday close/open)
        SimulationCandidate(
            cluster="CL-12_13_SOC_PV",
            name="spearman_vwap_calm_social_news",
            hypothesis="Spearman VWAP-volume divergence + VWAP mean reversion + calm social buzz + RavenPack composite sentiment.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "pv_corr = -quantile(ts_corr(rank(vwap), rank(volume), 10));\n"
                "vwap_d = quantile(ts_decay_linear((vwap - close) / close, 5));\n"
                "calm = -quantile(ts_std_dev(scl12_buzz, 20));\n"
                "soc_t = quantile(ts_mean(snt_social_value, 20));\n"
                "news_c = quantile(ts_decay_linear(ts_backfill(mean_composite_sentiment_score, 20), 20));\n"
                "quantile(add(pv_corr, vwap_d, 0.5 * calm, 0.5 * soc_t, 0.5 * news_c, filter=true))"
            ),
        ),
        # CL-12/13 + pv1 Spearman Quadratic (higher returns/fitness push)
        SimulationCandidate(
            cluster="CL-12_13_SOC_PV",
            name="spearman_vwap_calm_social_quad",
            hypothesis="Quadratic conviction version of Spearman VWAP-volume + calm social attention + RavenPack news.",
            universe="TOP3000",
            neutralization="INDUSTRY",
            decay=8,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "pv_corr = -quantile(ts_corr(rank(vwap), rank(volume), 10));\n"
                "vwap_d = quantile(ts_decay_linear((vwap - close) / close, 5));\n"
                "calm = -quantile(ts_std_dev(scl12_buzz, 20));\n"
                "soc_t = quantile(ts_mean(snt_social_value, 20));\n"
                "news_c = quantile(ts_decay_linear(ts_backfill(mean_composite_sentiment_score, 20), 20));\n"
                "signed_power(quantile(add(pv_corr, vwap_d, 0.5 * calm, 0.5 * soc_t, 0.5 * news_c, filter=true)), 2)"
            ),
        ),
        # TOP1000 liquid edition of untouched multi-family
        SimulationCandidate(
            cluster="CL-UNTOUCHED_TOP1000",
            name="top1000_m16_m51_wc_buyback",
            hypothesis="Liquid TOP1000 edition combining model16 style acceleration, model51 decoupling, working capital, and share buybacks.",
            universe="TOP1000",
            neutralization="SUBINDUSTRY",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "msig = quantile(add(-ts_rank(multi_factor_static_score_derivative, 120) + 0.5, "
                "-ts_rank(relative_valuation_rank_derivative, 120) + 0.5, "
                "-ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5, "
                "-ts_rank(earnings_certainty_rank_derivative, 120) + 0.5, filter=true));\n"
                "rsig = quantile(add(-ts_rank(beta_last_60_days_spy, 252) + 0.5, "
                "-ts_rank(correlation_last_60_days_spy, 252) + 0.5, "
                "rank(unsystematic_risk_last_60_days) - 0.5, filter=true));\n"
                "wc = quantile(group_zscore(add("
                "ts_rank((ts_backfill(sales, 120) - ts_backfill(cogs, 120)) / ts_backfill(sales, 120), 252) - 0.5, "
                "-ts_rank(ts_backfill(inventory, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "-ts_rank(ts_backfill(receivable, 120) / ts_backfill(sales, 120), 252) + 0.5, "
                "ts_rank(ts_backfill(fnd6_drc, 120) / ts_backfill(sales, 120), 252) - 0.5, "
                "-ts_rank(ts_delta(sharesout, 252) / ts_delay(sharesout, 252), 252) + 0.5, "
                "filter=true), industry));\n"
                "quantile(add(msig, rsig, wc, filter=true))"
            ),
        ),
        # Pure pv1 non-intraday + buyback
        SimulationCandidate(
            cluster="CL-PV1_LOWVOL_BB",
            name="pv1_spearman_lowvol_buyback",
            hypothesis="Non-intraday Spearman VWAP-volume, low volatility, volume exhaustion, and YoY share buyback.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=8,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "pv_sp = -quantile(ts_corr(rank(vwap), rank(volume), 20));\n"
                "lv = -quantile(ts_std_dev(returns, 60));\n"
                "vol_ex = -quantile(ts_mean(volume / adv20, 5));\n"
                "bb = -quantile(ts_delta(sharesout, 252) / ts_delay(sharesout, 252));\n"
                "quantile(add(pv_sp, lv, vol_ex, bb, filter=true))"
            ),
        ),
        # Pure model16 all-8 rank derivatives (0 quota)
        SimulationCandidate(
            cluster="CL-9_MODEL16_ALL8",
            name="m16_all8_tsrank120",
            hypothesis="All 8 100%-coverage model16 style rank derivatives evaluated via own-history 120d ts_rank (0 daily quota).",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=4,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "m1 = -ts_rank(multi_factor_static_score_derivative, 120) + 0.5;\n"
                "m2 = -ts_rank(relative_valuation_rank_derivative, 120) + 0.5;\n"
                "m3 = -ts_rank(cashflow_efficiency_rank_derivative, 120) + 0.5;\n"
                "m4 = -ts_rank(earnings_certainty_rank_derivative, 120) + 0.5;\n"
                "m5 = -ts_rank(analyst_revision_rank_derivative, 120) + 0.5;\n"
                "m6 = -ts_rank(composite_factor_score_derivative, 120) + 0.5;\n"
                "m7 = -ts_rank(growth_potential_rank_derivative, 120) + 0.5;\n"
                "m8 = -ts_rank(multi_factor_acceleration_score_derivative, 120) + 0.5;\n"
                "quantile(add(m1, m2, m3, m4, m5, m6, m7, m8, filter=true))"
            ),
        ),
        # CL-11: pv13 competitor + customer divergence (pure single-dataset, NO rel_ret_all)
        SimulationCandidate(
            cluster="CL-11_PV13_GRAPH",
            name="pv13_comp_rev_cust_graph",
            hypothesis="Competitor-return residual reversion with customer PageRank centrality inside pv13_r2_min2_3000_sector.",
            universe="TOP3000",
            neutralization="NONE",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "comp_res = -quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_comp), 20, lag=0, rettype=0), 5));\n"
                "cust_auth = quantile(pv13_ustomergraphrank_page_rank) - quantile(pv13_com_page_rank);\n"
                "group_neutralize(quantile(add(comp_res, 0.35 * cust_auth, filter=true)), densify(pv13_r2_min2_3000_sector))"
            ),
        ),
        # CL-6/10: option8 volatility ratio normalized in beta deciles (no pcr_oi / iv_call)
        SimulationCandidate(
            cluster="CL-6_OPT8_VRP_BETA",
            name="opt8_parkinson_ratio_skew_beta",
            hypothesis="Parkinson-to-close volatility ratio + IV term structure slope neutralized in SPY beta buckets (no pcr_oi/iv_call).",
            universe="TOP1000",
            neutralization="SECTOR",
            decay=6,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "pk_r = -ts_zscore(parkinson_volatility_30 / historical_volatility_30, 60);\n"
                "term = ts_zscore(implied_volatility_mean_180 / implied_volatility_mean_30, 60);\n"
                "skw = -ts_zscore(implied_volatility_mean_skew_60 / implied_volatility_mean_60, 60);\n"
                "sig = quantile(add(rank(pk_r) - 0.5, rank(term) - 0.5, rank(skw) - 0.5, filter=true));\n"
                'group_neutralize(sig, densify(bucket(rank(beta_last_60_days_spy), range="0, 1, 0.1")))'
            ),
        ),
        # CL-12: news18 novelty-gated earnings/corporate action + socialmedia8 calm volume
        SimulationCandidate(
            cluster="CL-12_NEWS18_SOC8",
            name="news18_calm_soc8_fnd6_wc",
            hypothesis="Combine RavenPack earnings/corporate-action tone and calm Twitter volume with working-capital quality.",
            universe="TOP3000",
            neutralization="SUBINDUSTRY",
            decay=8,
            truncation=truncation,
            delay=delay,
            region=region,
            expression=(
                "n_earn = rank(ts_decay_linear(ts_backfill(mean_earnings_evaluation_sentiment, 60), 20)) - 0.5;\n"
                "n_ca = rank(ts_decay_linear(ts_backfill(mean_corporate_action_sentiment, 60), 20)) - 0.5;\n"
                "calm = -rank(ts_zscore(snt_social_volume, 60)) + 0.5;\n"
                "pv_c = -rank(ts_corr(rank(vwap), rank(volume), 10)) + 0.5;\n"
                "wc = group_rank(ts_rank((ts_backfill(sales, 120) - ts_backfill(cogs, 120)) / ts_backfill(sales, 120), 252), industry) - 0.5;\n"
                "quantile(add(n_earn, n_ca, calm, pv_c, wc, filter=true))"
            ),
        ),
    ]

    if focus_clusters:
        wanted = {c.upper() for c in focus_clusters}
        filtered = [s for s in seeds if any(w in s.cluster.upper() for w in wanted)]
        if filtered:
            return filtered
    return seeds
