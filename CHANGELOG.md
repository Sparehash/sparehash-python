# Changelog

All notable changes to this package. Releases: <https://github.com/Sparehash/sparehash-python/releases>.

## 1.0.5 - 2026-12-22

Requests identify themselves as `sparehash-python/<version>`; Python's default name is refused by Cloudflare. An answer that breaks off is a `SpareHashError` (`kind` "network") and is retried where that is safe.

## 1.0.4 - 2026-12-16

Payouts are Monero only: the cash payout option is removed from `request_payout` and its documentation.

## 1.0.3 - 2026-12-15

Package metadata: changelog link, classifiers, keywords and registry links in the README.

## 1.0.2 - 2026-12-15

`sparehash.__version__` now reports the installed package version.

## 1.0.1 - 2026-12-15

README rewrite with logo and badges.

## 1.0.0 - 2026-12-15

First public release: client for earnings, devices, payouts and notifications.
