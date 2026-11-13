"""
AmanLink Engine - Shared Models & Threat Classification

Every scan endpoint returns a ScanResponse with:
  - threat_level: "potential_threat" | "use_caution" | "no_warning"
  - summary: human-readable summary
  - indicators: list of specific findings
  - details: dict of raw/structured data for the frontend
"""
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
from core.provenance import analysis_provenance


class ThreatLevel(str, Enum):
    POTENTIAL_THREAT = "potential_threat"
    USE_CAUTION = "use_caution"
    NO_WARNING = "no_warning"


class Indicator(BaseModel):
    label: str
    detail: str
    severity: ThreatLevel = ThreatLevel.USE_CAUTION
    flagged_keywords: list[str] = []


class ScanResponse(BaseModel):
    analysis: dict[str, Any] = Field(default_factory=analysis_provenance)
    scan_type: str
    threat_level: ThreatLevel
    summary: str
    indicators: list[Indicator] = []
    details: dict[str, Any] = {}


def build_response(
    scan_type: str,
    threat_level: ThreatLevel,
    summary: str,
    indicators: list[Indicator] | None = None,
    details: dict[str, Any] | None = None,
) -> dict:
    """Build a standardized JSON-serializable response dict."""
    return ScanResponse(
        scan_type=scan_type,
        threat_level=threat_level,
        summary=summary,
        indicators=indicators or [],
        details=details or {},
    ).model_dump(mode="json")


# --- Helper: aggregate threat level from multiple indicators ---
def aggregate_threat(indicators: list[Indicator]) -> ThreatLevel:
    """Return the highest severity among indicators."""
    has_red = any(i.severity == ThreatLevel.POTENTIAL_THREAT for i in indicators)
    has_yellow = any(i.severity == ThreatLevel.USE_CAUTION for i in indicators)
    if has_red:
        return ThreatLevel.POTENTIAL_THREAT
    if has_yellow:
        return ThreatLevel.USE_CAUTION
    return ThreatLevel.NO_WARNING
