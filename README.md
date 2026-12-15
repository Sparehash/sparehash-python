# sparehash (Python)

```sh
pip install sparehash
```

Python client for the SpareHash API. Standard library only, Python 3.9+.

```python
import os
from sparehash import SpareHash

sh = SpareHash(api_key=os.environ["SPAREHASH_API_KEY"])

account = sh.get_account()
print(account["availableUsd"], account["payoutSymbol"])

for d in sh.list_devices():
    print(d["name"], d["status"], d["hashrateKhs"])

sh.pause_device("dev-123")             # full-access key
print(sh.get_earnings(days=7)["totalNetUsd"])
sh.request_payout(5)                    # moves funds
```

Create a key in **Dashboard → Settings → API keys**. `read` keys can call everything that only reads; `full` keys can also change things. Each key may make 120 requests a minute; the client waits and retries on `429` (`max_retries=0` turns that off). Errors are `SpareHashError` with `.status`.

Methods mirror the operation ids of the OpenAPI 3.1 document served at `https://sparehash.com/openapi.json`, in snake_case.

Use `sh.get_device_activity(device_id, hours=24)` for UTC hourly buckets (1–168 hours; default 24). `get_ledger(limit=..., offset=...)` and `list_notifications(limit=..., offset=...)` return lists; `get_ledger_page` and `list_notifications_page` return the full response with pagination metadata. Use `sh.request_payout(5, idempotency_key="unique-key")` to safely repeat a payout request.

## Safety defaults

* `base_url` must be `https://` (plain `http://` only for localhost); redirects are never followed, so the key cannot be replayed to another host.
* `request_payout` always sends an `Idempotency-Key` (random unless you pass yours) and reuses it for automatic retries. Store your own key to retry safely across calls or restarts; the server replays the first payout, or answers 409 if the request differs.
* A POST without a key is only repeated after a 429. A `Retry-After` longer than 30 s is not slept through: `SpareHashError.retry_after` carries it.
* Branch on `error.kind` (`network`, `timeout`, `auth`, `forbidden`, `not_found`, `conflict`, `rate_limited`, `server`, `invalid`, `config`), not on the message.

## Changing the payout destination

`setPayoutCoin` / `set_payout_coin` only *requests* a change: the account holder must follow the confirmation link emailed to them (24 hours) before payouts use it. The answer's `coinId`/`address` stay the confirmed destination and `pendingDestination` describes the request; `getAccount` / `get_account` shows the same field. Payouts always go to the confirmed destination (a `coinId`/`address` that differs is refused with code `destination_not_saved`).

Errors carry the API's stable machine-readable `code` (`SpareHashError.code`), for example `destination_not_saved` or `rate_limited`; branch on it, not on the message.

## Links

* Docs: <https://sparehash.com/docs/sdks>
* TypeScript SDK: [`@sparehash/sdk`](https://www.npmjs.com/package/@sparehash/sdk) · MCP server: [`@sparehash/mcp`](https://www.npmjs.com/package/@sparehash/mcp)
* Issues: <https://github.com/Sparehash/sparehash-python/issues> or support@sparehash.com

MIT licensed.
