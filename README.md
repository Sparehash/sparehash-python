<p align="center">
  <a href="https://sparehash.com"><img src="https://raw.githubusercontent.com/Sparehash/sparehash-python/main/.github/logo.png" alt="SpareHash" width="280"></a>
</p>

<p align="center"><strong>The official Python SDK for SpareHash.</strong></p>

<p align="center">
  <a href="https://pypi.org/project/sparehash/"><img src="https://img.shields.io/pypi/v/sparehash.svg" alt="PyPI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT"></a>
</p>

Check earnings, manage your computers and request payouts from your own code. Python 3.9+, standard library only.

## Install

Published on [PyPI](https://pypi.org/project/sparehash/).

```sh
pip install sparehash
```

## Authentication

Create an API key in **Dashboard → Settings → API keys**. A `read` key can call everything that only reads; a `full` key can also change things (pause devices, request payouts).

## Quick start

```python
import os
from sparehash import SpareHash

sh = SpareHash(api_key=os.environ["SPAREHASH_API_KEY"])

account = sh.get_account()
print(account["availableUsd"], account["payoutSymbol"])

for d in sh.list_devices():
    print(d["name"], d["status"], d["hashrateKhs"])

print(sh.get_earnings(days=7)["totalNetUsd"])
sh.pause_device("dev-123")   # full key
sh.request_payout(5)         # full key, moves funds
```

## Methods

| Area | Methods |
|---|---|
| Account | `get_account`, `get_earnings`, `get_ledger`, `get_referrals`, `get_status` |
| Devices | `list_devices`, `get_device`, `get_device_activity`, `pause_device`, `resume_device`, `set_device_cap`, `rename_device`, `remove_device`, `create_pair_code` |
| Payouts | `list_payouts`, `request_payout`, `list_coins`, `set_payout_coin`, `set_payout_address`, `get_auto_withdraw`, `set_auto_withdraw` |
| Notifications | `list_notifications`, `mark_notification_read`, `mark_all_notifications_read`, `get_notification_preferences`, `set_notification_preferences` |

Requests are limited to 120 per minute per key.

## Errors

Failures raise `SpareHashError` with `status`, `code` and `kind`. Branch on `code` or `kind`, not on the message.

## Links

- PyPI: <https://pypi.org/project/sparehash/>
- Releases: <https://github.com/Sparehash/sparehash-python/releases> · Changelog: [CHANGELOG.md](https://github.com/Sparehash/sparehash-python/blob/main/CHANGELOG.md)
- Docs: <https://sparehash.com/docs/sdks>
- Website: <https://sparehash.com>
- TypeScript SDK: [`@sparehash/sdk`](https://www.npmjs.com/package/@sparehash/sdk)
- MCP server: [`@sparehash/mcp`](https://www.npmjs.com/package/@sparehash/mcp)
- Headless miner: [`@sparehash/cli`](https://www.npmjs.com/package/@sparehash/cli) · [`sparehash-cli`](https://pypi.org/project/sparehash-cli/) · [repo](https://github.com/Sparehash/sparehash-cli)
- Issues: <https://github.com/Sparehash/sparehash-python/issues>
- Support: support@sparehash.com

## License

MIT © 2026 Kewlify LLC
