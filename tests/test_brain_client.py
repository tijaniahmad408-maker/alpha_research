from unittest.mock import MagicMock

import pytest

from alpha_miner.brain_client import BrainAuthBlockedError, BrainClient, SimulationCandidate


def _mock_resp(status_code: int, *, json_data=None, headers=None, text=""):
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = headers or {}
    resp.text = text if text else ("" if json_data is None else "{}")
    resp.json.return_value = json_data if json_data is not None else {}
    return resp


def test_authenticate_raises_on_persona_challenge():
    sess = MagicMock()
    sess.post.return_value = _mock_resp(
        401,
        headers={"WWW-Authenticate": "persona"},
        text='{"inquiry": "id_123"}',
    )
    client = BrainClient("u@example.com", "pw", session=sess)
    with pytest.raises(BrainAuthBlockedError):
        client.authenticate()


def test_simulation_payload_format():
    cand = SimulationCandidate(
        cluster="CL-9",
        name="t1",
        hypothesis="h",
        expression="rank(close)",
        universe="TOP1000",
        neutralization="industry",
        decay=6,
    )
    payload = cand.to_payload()
    assert payload["type"] == "REGULAR"
    assert payload["regular"] == "rank(close)"
    assert payload["settings"]["universe"] == "TOP1000"
    assert payload["settings"]["neutralization"] == "INDUSTRY"
    assert payload["settings"]["unitHandling"] == "VERIFY"
    assert payload["settings"]["nanHandling"] == "OFF"
    assert payload["settings"]["pasteurization"] == "ON"
    assert payload["settings"]["language"] == "FASTEXPR"


def test_check_alpha_handles_http_date_retry_after(monkeypatch):
    monkeypatch.setattr("alpha_miner.brain_client.time.sleep", lambda _s: None)
    sess = MagicMock()
    sess.request.side_effect = [
        _mock_resp(200, headers={"Retry-After": "Sun, 27 Dec 2026 14:00:00 GMT"}, text=""),
        _mock_resp(200, json_data={"is": {"checks": [{"name": "SELF_CORRELATION", "result": "PASS", "value": 0.25}]}}, text='{"ok":true}'),
    ]
    client = BrainClient("u@example.com", "pw", session=sess)
    out = client.check_alpha("a1")
    assert out["is"]["checks"][0]["result"] == "PASS"
