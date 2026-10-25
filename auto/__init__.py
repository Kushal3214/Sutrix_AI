"""Auto Solver: pattern detection and per-sutra applicability assessment.

Pure Python (no Streamlit). It reuses the existing solvers and applicability
checks and never performs sutra mathematics of its own.
"""

from .engine import analyze
from .models import (
    AnalysisResult,
    Assessment,
    AutoContext,
    DetectionResult,
    Pattern,
    PatternKind,
    SolverRequest,
    Status,
)

__all__ = [
    "AnalysisResult",
    "Assessment",
    "AutoContext",
    "DetectionResult",
    "Pattern",
    "PatternKind",
    "SolverRequest",
    "Status",
    "analyze",
]
