# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Polite HTTP client: one request at a time, a pause between calls,
exponential back-off on HTTP 429/5xx, and a log of every fetch.

IEM throttles fast requests (CLAUDE.md "Network etiquette").
"""
from __future__ import annotations

import logging
import time

import requests

log = logging.getLogger(__name__)

USER_AGENT = "SquallNet-Live research project (student ISEF project)"


class PoliteClient:
    def __init__(self, pause_s: float = 2.0, max_retries: int = 5,
                 backoff_s: float = 30.0, timeout_s: float = 120.0,
                 session: requests.Session | None = None, sleep=time.sleep,
                 clock=time.monotonic):
        self.pause_s = pause_s
        self.max_retries = max_retries
        self.backoff_s = backoff_s
        self.timeout_s = timeout_s
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", USER_AGENT)
        self._sleep = sleep
        self._clock = clock
        self._last = None

    def _wait_turn(self):
        if self._last is not None:
            gap = self._clock() - self._last
            if gap < self.pause_s:
                self._sleep(self.pause_s - gap)

    def get(self, url: str, params: dict | None = None, **kw) -> requests.Response:
        """GET with pause and back-off. Raises after max_retries failures."""
        for attempt in range(self.max_retries + 1):
            self._wait_turn()
            self._last = self._clock()
            try:
                r = self.session.get(url, params=params, timeout=self.timeout_s, **kw)
            except requests.RequestException as e:
                status, err = None, e
            else:
                status, err = r.status_code, None
                # 200 OK; 206 Partial Content = answer to a byte-range request
                # (S3/HRRR); 204 No Content = valid empty answer (e.g. no METARs).
                if status in (200, 204, 206):
                    log.info("GET %s %s -> %d (%d bytes)", url, params, status, len(r.content))
                    return r
                if status not in (429, 500, 502, 503, 504):
                    r.raise_for_status()
            wait = self.backoff_s * (2 ** attempt)
            retry_after = None
            if status == 429 and err is None:
                retry_after = r.headers.get("Retry-After")
            if retry_after and str(retry_after).isdigit():
                wait = max(wait, float(retry_after))
            log.warning("GET %s -> %s (attempt %d); waiting %.0f s",
                        url, status or err, attempt + 1, wait)
            if attempt < self.max_retries:
                self._sleep(wait)
        raise RuntimeError(f"GET {url} failed after {self.max_retries + 1} attempts")
