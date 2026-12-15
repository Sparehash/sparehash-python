"""Python client for the SpareHash API (standard library only)."""
from .client import DEFAULT_BASE_URL, SpareHash, SpareHashError

__all__ = ["SpareHash", "SpareHashError", "DEFAULT_BASE_URL"]
__version__ = "1.0.0"
