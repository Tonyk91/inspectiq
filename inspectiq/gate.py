"""The validation gate - InspectIQ's trust boundary.

The model never gets the last word on anything consequential. Two checks:

  retrieval_gate  - if the best-matching context is too weak, we refuse to
                    answer and route the question to a human instead of letting
                    the model improvise.
  needs_review    - any anomaly or low-confidence extraction is flagged for
                    human approval. AI proposes, a human approves.
"""
from dataclasses import dataclass, field

from .config import MIN_SCORE


@dataclass
class GateResult:
    passed: bool
    best_score: float
    reason: str = ""


def retrieval_gate(hits, min_score: float = MIN_SCORE) -> GateResult:
    if not hits:
        return GateResult(False, 0.0, "Inga relevanta avsnitt hittades i dokumenten.")
    best = max(h.score for h in hits)
    if best < min_score:
        return GateResult(
            False, best,
            f"Bästa träff {best:.2f} under tröskel {min_score:.2f} - "
            f"otillräckligt underlag, kräver mänsklig granskning.",
        )
    return GateResult(True, best)


@dataclass
class Finding:
    """One anomaly proposed by the auditor. needs_review is always True:
    nothing here is auto-approved."""
    code: str
    severity: str          # "hög" | "medel" | "låg"
    message: str
    evidence: str = ""
    needs_review: bool = True
    detail: dict = field(default_factory=dict)
