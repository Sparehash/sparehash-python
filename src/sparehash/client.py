"""The SpareHash API client. Methods mirror the SpareHash OpenAPI document (snake_case operation ids)."""
from __future__ import annotations

import email.utils
import http.client
import json
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from importlib.metadata import PackageNotFoundError, version as _version
from typing import Any, Callable, Dict, List, Optional

DEFAULT_BASE_URL = "https://sparehash.com/api/pool"

JSON = Dict[str, Any]


_MAX_RESPONSE_BYTES = 4 << 20
_MAX_AUTO_WAIT_S = 30.0
try:
    _USER_AGENT = "sparehash-python/" + _version("sparehash")
except PackageNotFoundError:
    _USER_AGENT = "sparehash-python"
_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _kind(status: int) -> str:
    return {0: "network", 401: "auth", 403: "forbidden", 404: "not_found", 409: "conflict", 429: "rate_limited"}.get(
        status, "server" if status >= 500 else "invalid"
    )


class SpareHashError(Exception):
    """Every non-2xx answer (and network failures, status 0).

    Branch on ``kind`` ("network", "timeout", "auth", "forbidden", "not_found", "conflict",
    "rate_limited", "server", "invalid", "config"), not on the message text.
    """

    def __init__(self, message: str, status: int = 0, retry_after: Optional[float] = None, kind: Optional[str] = None, code: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.kind = kind or _kind(status)
        #: Stable machine-readable code from the API ("destination_not_saved", "rate_limited", ...); empty for
        #: network and configuration errors. Branch on this rather than on the message text.
        self.code = code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would replay the Authorization header to the redirect target; refuse instead."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


def _check_base_url(raw: str) -> str:
    u = urllib.parse.urlsplit(raw)
    if u.username or u.password:
        raise SpareHashError("base_url must not contain credentials", kind="config")
    if not (u.scheme == "https" or (u.scheme == "http" and (u.hostname or "") in _LOOPBACK)):
        raise SpareHashError("base_url must be https:// (http is only allowed for localhost)", kind="config")
    return raw.rstrip("/")


class SpareHash:
    """Client for the key-authenticated API.

    >>> sh = SpareHash(api_key="shk_...")
    >>> sh.get_account()["availableUsd"]
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        *,
        max_retries: int = 2,
        timeout: float = 15.0,
        opener: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = _check_base_url(base_url)
        self.max_retries = max_retries
        self.timeout = timeout
        self._open = opener or urllib.request.build_opener(_NoRedirect()).open

    # ---- status ----
    def get_health(self) -> JSON:
        return self._request("GET", "/healthz", auth=False)

    # ---- account ----
    def get_account(self) -> JSON:
        return self._request("GET", "/v1/me/account")

    # ---- devices ----
    def list_devices(self) -> List[JSON]:
        """Return devices with heartbeat, share counts and attributed earnings history."""
        return self._request("GET", "/v1/me/devices")["devices"]

    def get_device(self, device_id: str) -> JSON:
        return self._request("GET", f"/v1/me/devices/{_q(device_id)}")

    def get_device_activity(self, device_id: str, hours: Optional[int] = None) -> JSON:
        return self._request("GET", f"/v1/me/devices/{_q(device_id)}/activity", query={"hours": hours})

    def pause_device(self, device_id: str) -> JSON:
        return self._request("POST", f"/v1/me/devices/{_q(device_id)}/pause")

    def resume_device(self, device_id: str) -> JSON:
        return self._request("POST", f"/v1/me/devices/{_q(device_id)}/resume")

    def set_device_cap(self, device_id: str, cpu_cap_pct: int) -> JSON:
        return self._request("POST", f"/v1/me/devices/{_q(device_id)}/cap", body={"cpuCapPct": cpu_cap_pct})

    def rename_device(self, device_id: str, name: str) -> JSON:
        return self._request("POST", f"/v1/me/devices/{_q(device_id)}/rename", body={"name": name})

    def remove_device(self, device_id: str) -> JSON:
        """Remove a computer from the account (full-access key); it never mines again. Idempotent."""
        return self._request("POST", f"/v1/me/devices/{_q(device_id)}/remove")

    def create_pair_code(self) -> JSON:
        """A one-time code (15 minutes) to pair a new computer."""
        return self._request("POST", "/v1/me/pair-code")

    def get_auto_withdraw(self) -> JSON:
        return self._request("GET", "/v1/me/auto-withdraw")

    def set_auto_withdraw(self, enabled: bool, coin_id: str, address: str, confirm: bool) -> JSON:
        return self._request("POST", "/v1/me/auto-withdraw", body={"enabled": enabled, "coinId": coin_id, "address": address, "confirm": confirm})

    def get_ledger(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[JSON]:
        return self.get_ledger_page(limit, offset)["entries"]

    def get_ledger_page(self, limit: Optional[int] = None, offset: Optional[int] = None) -> JSON:
        return self._request("GET", "/v1/me/ledger", query={"limit": limit, "offset": offset})

    def get_referrals(self) -> JSON:
        return self._request("GET", "/v1/me/referrals")

    def get_status(self) -> JSON:
        return self._request("GET", "/v1/status", auth=False)

    def list_notifications(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[JSON]:
        return self.list_notifications_page(limit, offset)["notifications"]

    def list_notifications_page(self, limit: Optional[int] = None, offset: Optional[int] = None) -> JSON:
        return self._request("GET", "/v1/me/notifications", query={"limit": limit, "offset": offset})

    def get_notification_preferences(self) -> JSON:
        return self._request("GET", "/v1/me/notifications/preferences")

    def set_notification_preferences(self, preferences: JSON) -> JSON:
        return self._request("POST", "/v1/me/notifications/preferences", body=preferences)

    def mark_all_notifications_read(self) -> JSON:
        return self._request("POST", "/v1/me/notifications/read-all", body={})

    def mark_notification_read(self, notification_id: str) -> JSON:
        return self._request("POST", "/v1/me/notifications/read", body={"id": notification_id})

    # ---- payouts ----
    def list_payouts(self) -> List[JSON]:
        """Return payout records, including destination, status, transaction and any failure reason."""
        return self._request("GET", "/v1/me/payouts")["payouts"]

    def request_payout(self, amount_usd: float, coin_id: Optional[str] = None, address: Optional[str] = None, *, method: Optional[str] = None, idempotency_key: Optional[str] = None) -> JSON:
        """Moves funds (in XMR; the answer says ``dryRun`` on a simulated backend). Needs a full-access key.

        The payout always goes to the coin and address saved on the account. coin_id and address are only an
        echo of what you are showing: a different value is refused (400 destination_not_saved); save the new
        destination with set_payout_coin first.

        ``method`` is ``"xmr"`` (the default and the only one: any other value is refused with 400
        payout_method_unsupported).

        Always sent with an Idempotency-Key (a fresh random one unless you pass yours); automatic retries reuse
        it. To make a retry safe across calls (a timeout, a crash), generate the key yourself, store it and pass
        the same one again: the server replays the first payout, or answers 409 if the request differs.
        """
        if idempotency_key is None:
            idempotency_key = str(uuid.uuid4())
        body: JSON = {"amountUsd": amount_usd}
        if method:
            body["method"] = method
        if coin_id:
            body["coinId"] = coin_id
        if address:
            body["address"] = address
        return self._request("POST", "/v1/me/payouts", body=body, idempotency_key=idempotency_key)["payout"]

    def list_coins(self) -> List[JSON]:
        return self._request("GET", "/v1/me/coins")["coins"]

    def set_payout_address(self, address: str) -> JSON:
        """Ask to change the Monero payout address (payouts are in XMR only; see set_payout_coin)."""
        return self._request("POST", "/v1/me/coin", body={"coinId": "xmr", "address": address})

    def set_payout_coin(self, coin_id: str = "xmr", address: Optional[str] = None) -> JSON:
        """Ask to change the payout address. Payouts are in XMR only: ``coin_id`` must be ``"xmr"``
        (anything else is refused with 400 ``unknown_coin``).

        The change is PENDING until the account holder follows the confirmation link emailed to them (24
        hours). In the answer ``coinId``/``address`` are still the confirmed destination that payouts use,
        and ``pendingDestination`` ({coinId, address, since, expiresAt}) is the request waiting for
        confirmation (``None`` when nothing is pending). The account (``get_account``) shows the same
        ``pendingDestination``.
        """
        body: JSON = {"coinId": coin_id}
        if address:
            body["address"] = address
        return self._request("POST", "/v1/me/coin", body=body)

    # ---- earnings ----
    def get_earnings(self, days: Optional[int] = None) -> JSON:
        return self._request("GET", "/v1/me/earnings", query={"days": days})

    # ---- keys ----
    def revoke_current_key(self) -> JSON:
        """Ends the key used for this call."""
        return self._request("POST", "/v1/me/key/revoke")

    # ---- plumbing ----
    def _request(
        self,
        method: str,
        path: str,
        *,
        body: Optional[JSON] = None,
        query: Optional[Dict[str, Any]] = None,
        auth: bool = True,
        idempotency_key: Optional[str] = None,
    ) -> Any:
        if auth and not self.api_key:
            raise SpareHashError("an api_key is required for this call")
        url = self.base_url + path
        if query:
            qs = urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
            if qs:
                url += "?" + qs
        # urllib's own "Python-urllib/3.x" is refused by Cloudflare's browser check (403, error code 1010).
        headers = {"Accept": "application/json", "User-Agent": _USER_AGENT}
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        if auth:
            headers["Authorization"] = f"Bearer {self.api_key}"
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        # GETs are safe to repeat; a POST only after a 429 (refused before acting) or with an Idempotency-Key.
        repeatable = method == "GET" or idempotency_key is not None
        attempt = 0
        while True:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with self._open(req, timeout=self.timeout) as res:
                    raw = res.read(_MAX_RESPONSE_BYTES + 1)
                    # A bounded read() returns short instead of raising when the connection breaks off.
                    if len(raw) <= _MAX_RESPONSE_BYTES and getattr(res, "length", None):
                        raise http.client.IncompleteRead(raw, res.length)
                    return _decode(raw)
            except urllib.error.HTTPError as err:
                try:
                    payload = _decode(err.read(_MAX_RESPONSE_BYTES + 1))
                except (http.client.HTTPException, OSError):
                    payload = {}  # the status line is what counts
                if err.code == 429:
                    wait = _retry_after(err.headers.get("Retry-After"))
                    if attempt < self.max_retries and wait <= _MAX_AUTO_WAIT_S:
                        attempt += 1
                        time.sleep(wait)
                        continue
                    raise SpareHashError(str(payload.get("error", "rate limited")), 429, wait, code=str(payload.get("code", "rate_limited"))) from None
                if repeatable and attempt < self.max_retries and err.code in (502, 503, 504):
                    attempt += 1
                    time.sleep(min(0.25 * 2 ** attempt, 2.0))
                    continue
                # A 3xx surfaces here (redirects are refused) with no body worth showing.
                raise SpareHashError(str(payload.get("error", f"HTTP {err.code}")), err.code, code=str(payload.get("code", ""))) from None
            except (urllib.error.URLError, http.client.HTTPException, OSError) as err:
                timed_out = isinstance(err, TimeoutError) or isinstance(getattr(err, "reason", None), TimeoutError)
                if repeatable and attempt < self.max_retries:
                    attempt += 1
                    time.sleep(min(0.25 * 2 ** attempt, 2.0))
                    continue
                reason = getattr(err, "reason", err)
                raise SpareHashError(f"could not reach the SpareHash API: {reason}", kind="timeout" if timed_out else "network") from None


def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def _retry_after(v: Optional[str]) -> float:
    """Retry-After is delay-seconds or an HTTP-date (RFC 9110)."""
    if not v:
        return 1.0
    try:
        n = float(v)
        return n if n >= 0 else 1.0
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(v).timestamp()
    except (TypeError, ValueError):
        return 1.0
    return max(0.0, when - time.time())


def _decode(raw: bytes) -> Any:
    if len(raw) > _MAX_RESPONSE_BYTES:
        return {}
    try:
        out = json.loads(raw or b"{}")
    except ValueError:
        return {}
    return out if isinstance(out, dict) else {}


