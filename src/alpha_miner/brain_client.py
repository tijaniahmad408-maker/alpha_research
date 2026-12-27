"""Official WorldQuant BRAIN REST API client with Retry-After and safe error handling."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import requests

logger = logging.getLogger(__name__)


class BrainAPIError(RuntimeError):
    """Generic WorldQuant BRAIN API error."""


class BrainAuthBlockedError(BrainAPIError):
    """Raised when BRAIN requires interactive verification (persona/biometrics/CAPTCHA)."""


class BrainQuotaExhaustedError(BrainAPIError):
    """Raised when daily simulation or submission quota is exhausted."""


@dataclass(frozen=True)
class SimulationCandidate:
    cluster: str
    name: str
    hypothesis: str
    expression: str
    universe: str = "TOP3000"
    neutralization: str = "SUBINDUSTRY"
    decay: int = 6
    truncation: float = 0.08
    delay: int = 1
    region: str = "USA"
    source: str = "seed"

    def to_payload(self) -> dict[str, Any]:
        return {
            "type": "REGULAR",
            "settings": {
                "instrumentType": "EQUITY",
                "region": self.region.upper(),
                "universe": self.universe.upper(),
                "delay": int(self.delay),
                "decay": int(self.decay),
                "neutralization": self.neutralization.upper(),
                "truncation": float(self.truncation),
                "pasteurization": "ON",
                "unitHandling": "VERIFY",
                "nanHandling": "OFF",
                "language": "FASTEXPR",
                "visualization": False,
            },
            "regular": self.expression,
        }


def _retry_after_seconds(resp: requests.Response, default: float = 5.0) -> float:
    raw = resp.headers.get("Retry-After")
    if not raw:
        return default
    try:
        return max(1.0, min(60.0, float(raw)))
    except ValueError:
        return default


def _full_url(base_url: str, location: str) -> str:
    if location.startswith("http://") or location.startswith("https://"):
        return location
    return f"{base_url.rstrip('/')}/{location.lstrip('/')}"


class BrainClient:
    """Thin, reliable wrapper around `https://api.worldquantbrain.com`."""

    def __init__(
        self,
        email: str,
        password: str,
        *,
        base_url: str = "https://api.worldquantbrain.com",
        timeout_sec: int = 60,
        max_poll_wait_sec: int = 420,
        session: requests.Session | None = None,
    ) -> None:
        self.email = email
        self.password = password
        self.base_url = base_url.rstrip("/")
        self.timeout_sec = timeout_sec
        self.max_poll_wait_sec = max_poll_wait_sec
        self.session = session or requests.Session()
        self._authenticated = False

    def authenticate(self) -> dict[str, Any]:
        """Authenticate via POST /authentication using HTTP Basic Auth."""
        if not self.email or not self.password:
            raise BrainAPIError(
                "Missing WorldQuant BRAIN credentials. Set WQ_EMAIL and WQ_PASSWORD "
                "(or local .env username / password)."
            )

        url = f"{self.base_url}/authentication"
        resp = self.session.post(url, auth=(self.email, self.password), timeout=self.timeout_sec)

        if resp.status_code in {200, 201}:
            self._authenticated = True
            logger.info("Authenticated with WorldQuant BRAIN API.")
            try:
                return resp.json()
            except ValueError:
                return {"status": resp.status_code}

        www_auth = resp.headers.get("WWW-Authenticate", "")
        body_lower = (resp.text or "").lower()
        if resp.status_code == 401 and (
            "persona" in www_auth.lower()
            or "inquiry" in body_lower
            or "biometric" in body_lower
            or "captcha" in body_lower
        ):
            raise BrainAuthBlockedError(
                "WorldQuant BRAIN requested interactive identity/biometrics/CAPTCHA verification. "
                "Complete verification manually in the browser; automated run aborted cleanly."
            )

        raise BrainAPIError(f"Authentication failed (HTTP {resp.status_code}).")

    def _request(self, method: str, url: str, *, _reauthed: bool = False, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout_sec)
        resp = self.session.request(method, url, **kwargs)
        if resp.status_code == 401 and not _reauthed and self.email and self.password:
            logger.info("Session expired (401); re-authenticating once.")
            self.authenticate()
            return self._request(method, url, _reauthed=True, **kwargs)
        return resp

    def list_os_alphas(self, *, page_size: int = 100, max_pages: int = 20) -> list[dict[str, Any]]:
        """Retrieve all submitted/OS alphas for the authenticated user."""
        results: list[dict[str, Any]] = []
        offset = 0
        for _ in range(max_pages):
            url = f"{self.base_url}/users/self/alphas"
            resp = self._request(
                "GET",
                url,
                params={"stage": "OS", "limit": page_size, "offset": offset, "order": "-dateSubmitted"},
            )
            if resp.status_code == 429:
                time.sleep(_retry_after_seconds(resp, 10.0))
                continue
            if resp.status_code != 200:
                raise BrainAPIError(f"Failed listing OS alphas (HTTP {resp.status_code}): {resp.text[:300]}")
            data = resp.json()
            batch = data.get("results") or []
            results.extend(batch)
            total = int(data.get("count") or len(results))
            offset += len(batch)
            if not batch or offset >= total:
                break
        return results

    def start_simulation(self, candidate: SimulationCandidate) -> str:
        """Start a single simulation; returns polling Location URL."""
        url = f"{self.base_url}/simulations"
        payload = candidate.to_payload()
        for attempt in range(5):
            resp = self._request("POST", url, json=payload)
            if resp.status_code == 201:
                location = resp.headers.get("Location")
                if not location:
                    raise BrainAPIError("Simulation created (201) without Location header.")
                return _full_url(self.base_url, location)
            if resp.status_code == 429:
                body_l = (resp.text or "").lower()
                if "daily" in body_l and "limit" in body_l:
                    raise BrainQuotaExhaustedError("Daily simulation quota reached on BRAIN.")
                wait = _retry_after_seconds(resp, 12.0 * (attempt + 1))
                logger.warning("HTTP 429 starting simulation (%s); sleeping %.1fs.", candidate.name, wait)
                time.sleep(wait)
                continue
            if resp.status_code == 400:
                raise BrainAPIError(f"Simulation rejected (HTTP 400): {resp.text[:400]}")
            raise BrainAPIError(f"Simulation start failed (HTTP {resp.status_code}): {resp.text[:400]}")
        raise BrainAPIError("Simulation start exceeded retry budget due to HTTP 429.")

    def poll_simulation(self, location_url: str) -> dict[str, Any]:
        """Poll a simulation URL until COMPLETE, ERROR, or WARNING (with alpha id)."""
        deadline = time.monotonic() + self.max_poll_wait_sec
        while time.monotonic() < deadline:
            resp = self._request("GET", location_url)
            if resp.status_code == 429:
                time.sleep(_retry_after_seconds(resp, 8.0))
                continue
            if resp.status_code not in {200, 201}:
                raise BrainAPIError(f"Polling simulation failed (HTTP {resp.status_code}): {resp.text[:300]}")
            data = resp.json() if resp.text.strip() else {}
            status = str(data.get("status") or "").upper()
            if status in {"COMPLETE", "WARNING"} and data.get("alpha"):
                return data
            if status in {"ERROR", "FAILED", "CANCELLED"}:
                raise BrainAPIError(f"Simulation {status}: {data.get('message') or data}")
            wait = _retry_after_seconds(resp, 4.0)
            time.sleep(wait)
        raise BrainAPIError(f"Simulation timed out after {self.max_poll_wait_sec}s.")

    def run_simulations_batch(
        self,
        candidates: list[SimulationCandidate],
        *,
        max_concurrent: int = 3,
    ) -> list[tuple[SimulationCandidate, dict[str, Any] | None, str | None]]:
        """Run a batch of candidates with at most `max_concurrent` active BRAIN simulations."""
        if not candidates:
            return []
        max_c = max(1, min(3, max_concurrent))
        queue = list(candidates)
        in_flight: list[tuple[SimulationCandidate, str, float]] = []
        results: list[tuple[SimulationCandidate, dict[str, Any] | None, str | None]] = []

        while queue or in_flight:
            while queue and len(in_flight) < max_c:
                cand = queue.pop(0)
                try:
                    loc = self.start_simulation(cand)
                    in_flight.append((cand, loc, time.monotonic() + self.max_poll_wait_sec))
                except BrainQuotaExhaustedError:
                    # Bubble quota exhaustion so the runner stops cleanly
                    raise
                except Exception as exc:
                    results.append((cand, None, str(exc)))

            if not in_flight:
                break

            still_running: list[tuple[SimulationCandidate, str, float]] = []
            sleep_for = 4.0
            for cand, loc, deadline in in_flight:
                if time.monotonic() >= deadline:
                    results.append((cand, None, f"Timed out after {self.max_poll_wait_sec}s"))
                    continue
                try:
                    resp = self._request("GET", loc)
                    if resp.status_code == 429:
                        sleep_for = max(sleep_for, _retry_after_seconds(resp, 8.0))
                        still_running.append((cand, loc, deadline))
                        continue
                    data = resp.json() if resp.text.strip() else {}
                    status = str(data.get("status") or "").upper()
                    if status in {"COMPLETE", "WARNING"} and data.get("alpha"):
                        results.append((cand, data, None))
                    elif status in {"ERROR", "FAILED", "CANCELLED"}:
                        results.append((cand, None, f"{status}: {data.get('message') or data}"))
                    else:
                        sleep_for = min(sleep_for, _retry_after_seconds(resp, 4.0))
                        still_running.append((cand, loc, deadline))
                except Exception as exc:
                    results.append((cand, None, str(exc)))

            in_flight = still_running
            if in_flight:
                time.sleep(max(1.5, min(30.0, sleep_for)))

        return results

    def get_alpha(self, alpha_id: str) -> dict[str, Any]:
        url = f"{self.base_url}/alphas/{alpha_id}"
        resp = self._request("GET", url)
        if resp.status_code != 200:
            raise BrainAPIError(f"Failed fetching alpha {alpha_id} (HTTP {resp.status_code}).")
        return resp.json()

    def get_yearly_stats(self, alpha_id: str) -> dict[str, Any] | None:
        url = f"{self.base_url}/alphas/{alpha_id}/recordsets/yearly-stats"
        resp = self._request("GET", url)
        if resp.status_code != 200 or not resp.text.strip():
            return None
        try:
            return resp.json()
        except ValueError:
            return None

    def check_alpha(self, alpha_id: str) -> dict[str, Any]:
        """Run and poll `/alphas/{alpha_id}/check` (computes SELF_CORRELATION & final gates)."""
        url = f"{self.base_url}/alphas/{alpha_id}/check"
        deadline = time.monotonic() + self.max_poll_wait_sec
        while time.monotonic() < deadline:
            resp = self._request("GET", url)
            if resp.status_code == 429:
                time.sleep(_retry_after_seconds(resp, 10.0))
                continue
            retry_after = resp.headers.get("Retry-After")
            if retry_after:
                wait = _retry_after_seconds(resp, 5.0)
                if not resp.text.strip():
                    time.sleep(wait)
                    continue
                try:
                    if float(retry_after) > 0:
                        time.sleep(wait)
                        continue
                except ValueError:
                    time.sleep(wait)
                    continue
            if resp.status_code == 200 and resp.text.strip():
                return resp.json()
            if resp.status_code not in {200, 202}:
                raise BrainAPIError(f"Alpha check failed for {alpha_id} (HTTP {resp.status_code}): {resp.text[:300]}")
            time.sleep(4.0)
        raise BrainAPIError(f"Alpha check timed out for {alpha_id}.")

    def submit_alpha(self, alpha_id: str) -> tuple[bool, str]:
        """Submit an alpha via POST /alphas/{alpha_id}/submit and poll until finalized."""
        url = f"{self.base_url}/alphas/{alpha_id}/submit"
        resp = self._request("POST", url)
        if resp.status_code == 200:
            return True, "Submitted (HTTP 200)."
        if resp.status_code == 403:
            return False, f"Submission rejected (HTTP 403): {resp.text[:400]}"
        if resp.status_code == 429:
            return False, f"Submission rate/quota limited (HTTP 429): {resp.text[:300]}"
        if resp.status_code != 201:
            return False, f"Submission failed (HTTP {resp.status_code}): {resp.text[:400]}"

        poll_url = _full_url(self.base_url, resp.headers.get("Location") or url)
        deadline = time.monotonic() + self.max_poll_wait_sec
        while time.monotonic() < deadline:
            wait = _retry_after_seconds(resp, 4.0)
            time.sleep(wait)
            resp = self._request("GET", poll_url)
            if resp.status_code == 429:
                continue
            if resp.status_code == 200 and not resp.headers.get("Retry-After"):
                return True, f"Submitted {alpha_id} (HTTP 200)."
            if resp.status_code == 403:
                return False, f"Submission rejected (HTTP 403): {resp.text[:400]}"
            if resp.status_code not in {200, 201, 202}:
                return False, f"Submission polling failed (HTTP {resp.status_code}): {resp.text[:400]}"
        return False, f"Submission polling timed out for {alpha_id}."
