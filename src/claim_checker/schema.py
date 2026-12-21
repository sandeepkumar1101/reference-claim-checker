"""Validated JSON contract; source offsets count Python characters."""
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Verdict = Literal["SUPPORTED", "CONTRADICTED", "NOT_MENTIONED"]
Reason = Literal[
    "EXACT_MATCH", "NEGATION_CONFLICT", "NO_EVIDENCE", "AMBIGUOUS_SCOPE",
    "MISSING_CONDITION", "CONFLICTING_EVIDENCE", "INSUFFICIENT_EVIDENCE",
]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class CheckInput(Record):
    reference: str
    answer: str


class Span(Record):
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: str

    @model_validator(mode="after")
    def validate_length(self) -> Self:
        if self.end - self.start != len(self.text):
            raise ValueError("span offsets must match text length")
        return self


class Evidence(Span):
    sentence_id: int = Field(ge=1)


class Claim(Record):
    id: str
    claim: str
    answer_span: Span
    verdict: Verdict
    reason_code: Reason
    explanation: str
    review_required: bool
    evidence: list[Evidence]


class Summary(Record):
    SUPPORTED: int = Field(ge=0)
    CONTRADICTED: int = Field(ge=0)
    NOT_MENTIONED: int = Field(ge=0)
    total_claims: int = Field(ge=0)
    support_rate: float | None


class Metadata(Record):
    schema_version: str = "1.0"
    rule_version: str = "1.0.0"
    policy: Literal["strict"] = "strict"
    model_revisions: dict[str, str] = Field(default_factory=dict)
    engine: Literal["rules"] = "rules"


class Report(Record):
    metadata: Metadata
    claims: list[Claim]
    summary: Summary

    @model_validator(mode="after")
    def validate_summary(self) -> Self:
        for verdict in ("SUPPORTED", "CONTRADICTED", "NOT_MENTIONED"):
            if getattr(self.summary, verdict) != sum(c.verdict == verdict for c in self.claims):
                raise ValueError("verdict count does not match claims")
        total = len(self.claims)
        rate = self.summary.SUPPORTED / total if total else None
        if self.summary.total_claims != total or self.summary.support_rate != rate:
            raise ValueError("summary does not match claims")
        if [c.id for c in self.claims] != [f"C{i}" for i in range(1, total + 1)]:
            raise ValueError("claim IDs must follow answer order")
        return self
