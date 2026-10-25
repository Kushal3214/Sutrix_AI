"""Adapter registry: Phase 1 arithmetic adapters plus Phase 2 algebraic adapters."""

from __future__ import annotations

from .adapters import ADAPTERS as ARITHMETIC_ADAPTERS
from .adapters import SPECIFICITY_ORDER as ARITHMETIC_ORDER
from .adapters_algebra import ALGEBRA_ADAPTERS

ADAPTERS = ARITHMETIC_ADAPTERS + ALGEBRA_ADAPTERS

# Narrow special-case sutras before general-purpose ones; it only orders sutras
# that are each independently valid for the same reading.
SPECIFICITY_ORDER = ARITHMETIC_ORDER + (
    "S06", "S08", "S07",
    "S09", "S10", "S11", "S13", "S16", "S17",
)
