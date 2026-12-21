"""Reference-only, deterministic claim checking."""
from .checker import check
from .schema import Report

__all__ = ["check", "Report"]
