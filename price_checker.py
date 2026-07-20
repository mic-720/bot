"""Future tracker orchestration; deliberately independent from scheduling."""
from __future__ import annotations

class PriceCheckingNotAvailableError(RuntimeError):
    """Raised until platform fetchers are implemented."""

