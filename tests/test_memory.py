from pathlib import Path

from alpha_miner.memory import MinerMemory, count_submitted_today_ny, parse_iso_date_ny


def test_parse_iso_date_ny_handles_timezone_rollover():
    # 2026-12-27T02:00:00Z is still 2026-12-26 21:00 EST
    assert parse_iso_date_ny("2026-12-27T02:00:00Z") == "2026-12-26"
    assert parse_iso_date_ny("2026-12-27T14:00:00Z") == "2026-12-27"


def test_count_submitted_today_ny():
    os_alphas = [
        {"id": "1", "dateSubmitted": "2026-12-27T13:00:00Z"},
        {"id": "2", "dateSubmitted": "2026-12-27T03:00:00Z"},  # 2026-12-26 EST
        {"id": "3", "dateSubmitted": "2026-12-27T15:30:00Z"},
    ]
    assert count_submitted_today_ny(os_alphas, today_ny="2026-12-27") == 2


def test_memory_persists_and_syncs(tmp_path: Path):
    mem = MinerMemory.load(tmp_path / "hist.json", tmp_path / "reg.json")
    added = mem.sync_live_submitted(
        [
            {
                "id": "A1",
                "name": "live1",
                "dateSubmitted": "2026-12-27T14:00:00Z",
                "settings": {"universe": "TOP3000", "neutralization": "INDUSTRY", "decay": 6},
                "is": {"sharpe": 1.8, "fitness": 1.4},
                "regular": {"code": "rank(x)"},
            }
        ]
    )
    assert added == 1
    assert mem.sync_live_submitted([{"id": "A1"}]) == 0
    mem.save()

    reloaded = MinerMemory.load(tmp_path / "hist.json", tmp_path / "reg.json")
    assert "rank(x)" in reloaded.known_expressions()
    assert reloaded.submitted_expressions() == ["rank(x)"]
