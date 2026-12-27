from alpha_miner.guards import validate_expression
from alpha_miner.seed_bank import build_seed_candidates


def test_all_seed_candidates_pass_guards():
    seeds = build_seed_candidates()
    assert len(seeds) >= 10
    seen = set()
    for s in seeds:
        res = validate_expression(s.expression, universe=s.universe, existing_expressions=seen)
        assert res.valid, f"Seed {s.name} failed guards: {res.reasons}"
        seen.add(res.normalized_expression)


def test_blocks_non_base_operator():
    res = validate_expression("ts_ir(returns, 20)")
    assert not res.valid
    assert any("ts_ir" in r for r in res.reasons)


def test_blocks_scalar_epsilon():
    res = validate_expression("rank(close / (vwap + 0.0001))")
    assert not res.valid
    assert any("epsilon" in r.lower() for r in res.reasons)


def test_blocks_hump_freeze_on_top3000():
    res = validate_expression("hump(rank(close), hump=0.01)", universe="TOP3000")
    assert not res.valid
    assert any("hump=0.01" in r for r in res.reasons)


def test_blocks_saturated_submitted_families():
    assert not validate_expression("group_neutralize(trade_when(rank(ts_delta(pcr_oi_150, 3)) < 0.3, implied_volatility_call_150, -1), industry)").valid
    assert not validate_expression("intra = close / open - 1; quantile(intra)").valid
    assert not validate_expression("rank(vec_avg(anl4_dez1basicafv4_est))").valid


def test_blocks_raw_ts_regression_unit_mismatch():
    res = validate_expression("ts_regression(returns, rel_ret_all, 20, lag=0, rettype=0)")
    assert not res.valid
    assert any("zscore" in r for r in res.reasons)


def test_blocks_trailing_assignment():
    res = validate_expression("x = rank(close); y = rank(volume);")
    assert not res.valid
    assert any("Final statement" in r for r in res.reasons)


def test_allows_clean_novel_expression():
    expr = (
        "m1 = -ts_rank(multi_factor_static_score_derivative, 120) + 0.5;\n"
        "m2 = -ts_rank(beta_last_60_days_spy, 252) + 0.5;\n"
        "quantile(add(m1, m2, filter=true))"
    )
    res = validate_expression(expr, universe="TOP3000")
    assert res.valid
