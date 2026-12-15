"""Python client for the SpareHash API (standard library only)."""
from importlib.metadata import PackageNotFoundError, version as _version

from .client import DEFAULT_BASE_URL, SpareHash, SpareHashError

try:
    __version__ = _version("sparehash")
except PackageNotFoundError:  # running from a source checkout that is not installed
    __version__ = "0+unknown"

__all__ = ["SpareHash", "SpareHashError", "DEFAULT_BASE_URL"]
