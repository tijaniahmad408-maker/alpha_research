from alpha_miner.config import MinerConfig
from alpha_miner.evaluator import evaluate_alpha


def _cfg(**overrides):
    base = dict(wq_email="u@example.com", wq_password="secret", enable_auto_submit=True)
    base.update(overrides)
    return MinerConfig(**base)


def test_passes_pre_check_and_submission_with_low_self_corr():
    alpha_data = {
        "id": "abc123",
        "grade": "GOOD",
        "is": {
            "sharpe": 1.85,
            "fitness": 1.62,
            "turnover": 0.14,
            "returns": 0.12,
            "drawdown": 0.05,
            "margin": 0.0017,
            "longCount": 1450,
            "shortCount": 1450,
            "checks": [
                {"name": "LOW_SHARPE", "result": "PASS", "value": 1.85, "limit": 1.25},
                {"name": "LOW_FITNESS", "result": "PASS", "value": 1.62, "limit": 1.0},
                {"name": "LOW_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.01},
                {"name": "HIGH_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.70},
                {"name": "CONCENTRATED_WEIGHT", "result": "PASS"},
                {"name": "LOW_SUB_UNIVERSE_SHARPE", "result": "PASS", "value": 1.3, "limit": 0.8},
                {"name": "SELF_CORRELATION", "result": "PENDING"},
            ],
        },
    }
    ev_pre = evaluate_alpha(alpha_data, _cfg())
    assert ev_pre.passes_pre_check
    assert not ev_pre.passes_submission

    check_payload = {
        "is": {
            "checks": [
                {"name": "LOW_SHARPE", "result": "PASS", "value": 1.85, "limit": 1.25},
                {"name": "LOW_FITNESS", "result": "PASS", "value": 1.62, "limit": 1.0},
                {"name": "LOW_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.01},
                {"name": "HIGH_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.70},
                {"name": "CONCENTRATED_WEIGHT", "result": "PASS"},
                {"name": "LOW_SUB_UNIVERSE_SHARPE", "result": "PASS", "value": 1.3, "limit": 0.8},
                {"name": "SELF_CORRELATION", "result": "PASS", "value": 0.34, "limit": 0.70},
            ]
        }
    }
    yearly_payload = {
        "schema": {"properties": [{"name": "year"}, {"name": "sharpe"}]},
        "records": [[2019, 1.4], [2020, 2.0], [2021, 1.9], [2022, 1.7], [2023, 1.3]],
    }
    ev_final = evaluate_alpha(alpha_data, _cfg(), check_payload=check_payload, yearly_payload=yearly_payload)
    assert ev_final.passes_submission
    assert ev_final.self_correlation == 0.34
    assert ev_final.yearly_sharpes["2020"] == 2.0


def test_blocks_high_self_correlation():
    alpha_data = {
        "id": "dup999",
        "is": {"sharpe": 1.9, "fitness": 1.5, "turnover": 0.15, "returns": 0.11, "drawdown": 0.06, "margin": 0.0014, "checks": []},
    }
    check_payload = {
        "is": {
            "checks": [
                {"name": "LOW_SHARPE", "result": "PASS"},
                {"name": "LOW_FITNESS", "result": "PASS"},
                {"name": "LOW_TURNOVER", "result": "PASS"},
                {"name": "HIGH_TURNOVER", "result": "PASS"},
                {"name": "CONCENTRATED_WEIGHT", "result": "PASS"},
                {"name": "LOW_SUB_UNIVERSE_SHARPE", "result": "PASS"},
                {"name": "SELF_CORRELATION", "result": "FAIL", "value": 0.82, "limit": 0.70},
            ]
        }
    }
    ev = evaluate_alpha(alpha_data, _cfg(), check_payload=check_payload)
    assert not ev.passes_submission
    assert any("HIGH_SELF_CORRELATION" in d for d in ev.diagnostics)


def test_blocks_unit_warnings_when_required():
    alpha_data = {
        "id": "warn1",
        "is": {
            "sharpe": 1.8,
            "fitness": 1.5,
            "turnover": 0.15,
            "returns": 0.11,
            "drawdown": 0.06,
            "margin": 0.0014,
            "checks": [
                {"name": "LOW_SHARPE", "result": "PASS"},
                {"name": "LOW_FITNESS", "result": "PASS"},
                {"name": "UNITS", "result": "WARNING", "message": "Incompatible unit"},
            ],
        },
    }
    assert not evaluate_alpha(alpha_data, _cfg(require_zero_unit_warnings=True)).passes_pre_check
    assert evaluate_alpha(alpha_data, _cfg(require_zero_unit_warnings=False)).passes_pre_check
