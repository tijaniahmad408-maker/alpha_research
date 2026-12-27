from pathlib import Path

from alpha_miner.config import MinerConfig
from alpha_miner.runner import run_daily_miner


class FakeBrainClient:
    def __init__(self, *, already_today=0, self_corr_map=None):
        self.already_today = already_today
        self.self_corr_map = self_corr_map or {}
        self.submitted_ids = []
        self._counter = 0

    def authenticate(self):
        return {"user": "ok"}

    def list_os_alphas(self):
        from alpha_miner.memory import now_ny

        today = now_ny().isoformat(timespec="seconds")
        return [
            {
                "id": f"OLD{i}",
                "name": f"old_{i}",
                "dateSubmitted": today,
                "settings": {"universe": "TOP3000", "neutralization": "INDUSTRY", "decay": 6},
                "is": {"sharpe": 1.8, "fitness": 1.5},
                "regular": {"code": "intra = close / open - 1; intra"},
            }
            for i in range(self.already_today)
        ]

    def run_simulations_batch(self, candidates, *, max_concurrent=3):
        out = []
        for c in candidates:
            self._counter += 1
            out.append((c, {"alpha": f"SIM{self._counter}", "status": "COMPLETE"}, None))
        return out

    def get_alpha(self, alpha_id):
        return {
            "id": alpha_id,
            "grade": "GOOD",
            "is": {
                "sharpe": 1.88,
                "fitness": 1.65,
                "turnover": 0.14,
                "returns": 0.12,
                "drawdown": 0.05,
                "margin": 0.0017,
                "longCount": 1400,
                "shortCount": 1400,
                "checks": [
                    {"name": "LOW_SHARPE", "result": "PASS", "value": 1.88, "limit": 1.25},
                    {"name": "LOW_FITNESS", "result": "PASS", "value": 1.65, "limit": 1.0},
                    {"name": "LOW_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.01},
                    {"name": "HIGH_TURNOVER", "result": "PASS", "value": 0.14, "limit": 0.70},
                    {"name": "CONCENTRATED_WEIGHT", "result": "PASS"},
                    {"name": "LOW_SUB_UNIVERSE_SHARPE", "result": "PASS", "value": 1.2, "limit": 0.8},
                    {"name": "SELF_CORRELATION", "result": "PENDING"},
                ],
            },
        }

    def get_yearly_stats(self, alpha_id):
        return {
            "schema": {"properties": [{"name": "year"}, {"name": "sharpe"}]},
            "records": [[2019, 1.5], [2020, 2.0], [2021, 1.9], [2022, 1.6], [2023, 1.3]],
        }

    def check_alpha(self, alpha_id):
        corr = self.self_corr_map.get(alpha_id, 0.30)
        passed = corr < 0.70
        return {
            "is": {
                "checks": [
                    {"name": "LOW_SHARPE", "result": "PASS"},
                    {"name": "LOW_FITNESS", "result": "PASS"},
                    {"name": "LOW_TURNOVER", "result": "PASS"},
                    {"name": "HIGH_TURNOVER", "result": "PASS"},
                    {"name": "CONCENTRATED_WEIGHT", "result": "PASS"},
                    {"name": "LOW_SUB_UNIVERSE_SHARPE", "result": "PASS"},
                    {
                        "name": "SELF_CORRELATION",
                        "result": "PASS" if passed else "FAIL",
                        "value": corr,
                        "limit": 0.70,
                    },
                ]
            }
        }

    def submit_alpha(self, alpha_id):
        self.submitted_ids.append(alpha_id)
        return True, f"Submitted {alpha_id}"


def test_runner_submits_two_unique_and_skips_high_self_corr(tmp_path: Path):
    cfg = MinerConfig(
        wq_email="u@example.com",
        wq_password="pw",
        daily_submit_target=2,
        max_simulations_per_run=6,
        enable_auto_submit=True,
        state_dir=tmp_path,
    )
    fake = FakeBrainClient(self_corr_map={"SIM1": 0.85, "SIM2": 0.25, "SIM3": 0.40})
    report = run_daily_miner(cfg, client=fake)
    assert report["submitted_after"] == 2
    assert fake.submitted_ids == ["SIM2", "SIM3"]


def test_runner_exits_early_when_daily_target_met(tmp_path: Path):
    cfg = MinerConfig(
        wq_email="u@example.com",
        wq_password="pw",
        daily_submit_target=2,
        enable_auto_submit=True,
        state_dir=tmp_path,
    )
    fake = FakeBrainClient(already_today=2)
    report = run_daily_miner(cfg, client=fake)
    assert report["simulations_run"] == 0
    assert fake.submitted_ids == []


def test_runner_dry_run_never_submits(tmp_path: Path):
    cfg = MinerConfig(
        wq_email="u@example.com",
        wq_password="pw",
        daily_submit_target=2,
        max_simulations_per_run=3,
        enable_auto_submit=False,
        state_dir=tmp_path,
    )
    fake = FakeBrainClient()
    report = run_daily_miner(cfg, client=fake)
    assert report["submitted_after"] == 0
    assert fake.submitted_ids == []
    assert report["simulations_run"] == 3
