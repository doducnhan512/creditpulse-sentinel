"""Pydantic contracts between agents. extra='forbid': unknown fields are errors, not silently ignored."""
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Label(str, Enum):
    NOISE = "NOISE"
    UNCONFIRMED_RUMOR = "UNCONFIRMED_RUMOR"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFIRMED_RISK = "CONFIRMED_RISK"
    CONTRADICTION_ALERT = "CONTRADICTION_ALERT"


class Mapping(Strict):
    borrower_ids: list[str] = []
    node_ids: list[str] = []
    relevance: float = Field(ge=0, le=1)
    rationale: str


class Claim(Strict):
    text: str
    quote: str
    source_id: str
    timestamp: str
    valid: bool | None = None  # set by the citation verifier, never by the LLM


class Verdict(Strict):
    label: Label
    evidence_score: float = Field(ge=0, le=1)
    claims: list[Claim] = []
    contradictions: list[str] = []
    rationale: str


ACTION_MENU = ("suspend undrawn availability", "request additional collateral", "trigger special-inspection clause",
               "urgent credit review meeting with management", "raise monitoring frequency", "escalate to Head of Risk")


class Playbook(Strict):
    level: str
    actions: list[str]
    narrative: str
    citations: list[int] = []
    narrative_source: str = "template"  # template | llm (llm only if number provenance passes)
