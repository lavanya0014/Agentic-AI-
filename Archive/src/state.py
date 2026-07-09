"""Typed shared state and structured report models for the Launch War Room.

Every specialist agent returns a Pydantic model (typed I/O), and the graph
carries them in a single ``WarRoomState`` TypedDict that the Supervisor reads
to decide what to do next.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field
from typing_extensions import TypedDict


# --------------------------------------------------------------------------- #
# Competitor Recon
# --------------------------------------------------------------------------- #
class ReconInsight(BaseModel):
    competitor: str = Field(description="Name of the competing brand/product.")
    angle: str = Field(description="The core marketing angle they lead with.")
    hook: str = Field(description="A representative hook or headline.")
    offer: str = Field(default="", description="Any promo/offer, if visible.")
    common_claims: List[str] = Field(
        default_factory=list, description="Claims they repeatedly make."
    )
    source_url: str = Field(default="", description="Where this was found.")


class ReconReport(BaseModel):
    insights: List[ReconInsight] = Field(default_factory=list)
    positioning_gaps: List[str] = Field(
        default_factory=list,
        description="White-space angles competitors are NOT using.",
    )


# --------------------------------------------------------------------------- #
# Trend Scout
# --------------------------------------------------------------------------- #
class Trend(BaseModel):
    theme: str = Field(description="The trend/theme name.")
    why_now: str = Field(description="Why it is relevant right now.")
    format: str = Field(description="Best content format (Reel, carousel, ...).")
    hashtags: List[str] = Field(default_factory=list)


class TrendReport(BaseModel):
    trends: List[Trend] = Field(default_factory=list)
    dated: bool = Field(
        default=True, description="Whether the trends reflect current data."
    )


# --------------------------------------------------------------------------- #
# Copywriter
# --------------------------------------------------------------------------- #
class CopyVariant(BaseModel):
    headline: str
    primary_text: str
    cta: str


class CopyDraft(BaseModel):
    variants: List[CopyVariant] = Field(default_factory=list)
    channel: str = Field(default="Instagram")


# --------------------------------------------------------------------------- #
# Compliance (the gate)
# --------------------------------------------------------------------------- #
class ComplianceIssue(BaseModel):
    span: str = Field(description="The exact offending phrase from the copy.")
    rule_cited: str = Field(description="Which rule this violates (with source).")
    severity: str = Field(description="OK | RISKY | PROHIBITED")
    suggested_fix: str = Field(description="A compliant rewrite of the span.")


class VariantCompliance(BaseModel):
    variant_index: int
    issues: List[ComplianceIssue] = Field(default_factory=list)


class ComplianceReport(BaseModel):
    per_variant: List[VariantCompliance] = Field(default_factory=list)
    verdict: str = Field(description="PASS | FAIL")
    summary: str = Field(default="", description="One-line reviewer summary.")


# --------------------------------------------------------------------------- #
# Supervisor routing decision
# --------------------------------------------------------------------------- #
class RouteDecision(BaseModel):
    next: str = Field(
        description="One of: recon, trend, copywriter, compliance, packager, FINISH"
    )
    rationale: str = Field(default="", description="Why this route was chosen.")


# --------------------------------------------------------------------------- #
# Graph state
# --------------------------------------------------------------------------- #
class WarRoomState(TypedDict, total=False):
    brief: dict
    recon_report: Optional[ReconReport]
    trend_report: Optional[TrendReport]
    draft: Optional[CopyDraft]
    compliance_report: Optional[ComplianceReport]
    revision_count: int
    max_revisions: int
    log: List[str]
    next: Optional[str]
    final_brief: Optional[str]
