"""Deterministic claim-level grounding verifier."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import re

from .claims import split_claims

_WORD_RE = re.compile(r"[a-z0-9]+(?:[.'’-][a-z0-9]+)*")
_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%?")

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "being",
        "by",
        "for",
        "from",
        "had",
        "has",
        "have",
        "he",
        "her",
        "his",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "our",
        "she",
        "that",
        "the",
        "their",
        "them",
        "there",
        "these",
        "they",
        "this",
        "those",
        "to",
        "was",
        "were",
        "which",
        "who",
        "will",
        "with",
        "would",
    }
)

_NEGATION_WORDS = frozenset(
    {
        "no",
        "not",
        "never",
        "none",
        "neither",
        "nor",
        "cannot",
        "cant",
        "can't",
        "wont",
        "won't",
        "dont",
        "don't",
        "didnt",
        "didn't",
        "doesnt",
        "doesn't",
        "isnt",
        "isn't",
        "arent",
        "aren't",
        "wasnt",
        "wasn't",
        "werent",
        "weren't",
        "without",
        "lack",
        "lacks",
        "lacking",
        "failed",
        "fails",
        "fail",
    }
)

# Thresholds for transparent classification.
HIGH_COVERAGE_THRESHOLD = 0.68
MODERATE_COVERAGE_THRESHOLD = 0.35
POLARITY_CONFLICT_MIN_COVERAGE = 0.45
NUMERIC_CONFLICT_MIN_COVERAGE = 0.40


class Verdict(str, Enum):
    """Classification verdict for an individual claim."""

    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    UNCERTAIN = "UNCERTAIN"


@dataclass(frozen=True)
class ClaimResult:
    """Verification outcome for a single claim."""

    claim: str
    verdict: Verdict
    confidence: float
    explanation: str
    matched_reference: str | None = None

    def to_dict(self) -> dict[str, object]:
        """Serialize the result into a JSON-friendly dictionary."""
        data = asdict(self)
        data["verdict"] = self.verdict.value
        return data


@dataclass(frozen=True)
class VerificationReport:
    """Full grounding report for an AI-generated answer."""

    results: list[ClaimResult]
    supported_count: int
    not_supported_count: int
    uncertain_count: int
    overall_status: str

    @property
    def total_claims(self) -> int:
        return len(self.results)

    def to_dict(self) -> dict[str, object]:
        """Serialize the full report into a JSON-friendly dictionary."""
        return {
            "overall_status": self.overall_status,
            "summary": {
                "total_claims": self.total_claims,
                "supported": self.supported_count,
                "not_supported": self.not_supported_count,
                "uncertain": self.uncertain_count,
            },
            "claims": [result.to_dict() for result in self.results],
        }


def _normalize_token(token: str) -> str:
    """Apply lightweight, deterministic suffix stripping for lexical matching."""
    cleaned = token.replace("’", "'")
    if len(cleaned) <= 4:
        return cleaned
    for suffix in ("ies", "ing", "ied", "ed", "es", "s"):
        if cleaned.endswith(suffix) and len(cleaned) - len(suffix) >= 3:
            if suffix == "ies":
                return cleaned[:-3] + "y"
            if suffix == "ied":
                return cleaned[:-3] + "y"
            return cleaned[: -len(suffix)]
    return cleaned


def _extract_features(text: str) -> tuple[set[str], set[str], bool]:
    """Extract normalized content tokens, numeric literals, and negation flag."""
    raw_tokens = _WORD_RE.findall(text.lower())
    has_negation = any(tok.replace("’", "'") in _NEGATION_WORDS for tok in raw_tokens)

    content_tokens = {
        _normalize_token(tok)
        for tok in raw_tokens
        if tok.replace("’", "'") not in _STOPWORDS and tok.replace("’", "'") not in _NEGATION_WORDS
    }
    numbers = set(_NUMBER_RE.findall(text.lower()))
    return content_tokens, numbers, has_negation


def _score_sentence_pair(
    claim_tokens: set[str],
    ref_tokens: set[str],
) -> tuple[float, set[str], set[str]]:
    """Compute claim token coverage against a reference sentence."""
    if not claim_tokens:
        return 0.0, set(), set()
    matched = claim_tokens & ref_tokens
    missing = claim_tokens - ref_tokens
    coverage = len(matched) / len(claim_tokens)
    return coverage, matched, missing


def _classify_claim(
    claim: str,
    ref_sentences: list[tuple[str, set[str], set[str], bool]],
) -> ClaimResult:
    """Classify a single claim against pre-extracted reference sentences."""
    if not ref_sentences:
        return ClaimResult(
            claim=claim,
            verdict=Verdict.UNCERTAIN,
            confidence=0.0,
            explanation="Reference document is empty, so the claim cannot be verified.",
            matched_reference=None,
        )

    claim_tokens, claim_numbers, claim_negated = _extract_features(claim)
    if not claim_tokens and not claim_numbers:
        return ClaimResult(
            claim=claim,
            verdict=Verdict.UNCERTAIN,
            confidence=0.0,
            explanation="Claim contains no substantive keywords or numbers to verify.",
            matched_reference=None,
        )

    best_ref_text: str | None = None
    best_coverage = -1.0
    best_matched: set[str] = set()
    best_missing: set[str] = set()
    best_ref_numbers: set[str] = set()
    best_ref_negated = False

    for ref_text, ref_tokens, ref_numbers, ref_negated in ref_sentences:
        coverage, matched, missing = _score_sentence_pair(claim_tokens, ref_tokens)
        if coverage > best_coverage:
            best_coverage = coverage
            best_ref_text = ref_text
            best_matched = matched
            best_missing = missing
            best_ref_numbers = ref_numbers
            best_ref_negated = ref_negated

    # Check direct negation polarity conflict on a topically matching sentence.
    if best_coverage >= POLARITY_CONFLICT_MIN_COVERAGE and claim_negated != best_ref_negated:
        return ClaimResult(
            claim=claim,
            verdict=Verdict.NOT_SUPPORTED,
            confidence=round(min(0.95, 0.55 + best_coverage * 0.4), 2),
            explanation=(
                "Negation conflict with the closest reference sentence "
                f"(shared terms: {_format_terms(best_matched)})."
            ),
            matched_reference=best_ref_text,
        )

    # Check numeric consistency when the claim asserts specific numbers.
    if claim_numbers:
        missing_numbers = claim_numbers - best_ref_numbers
        if missing_numbers:
            if best_coverage >= NUMERIC_CONFLICT_MIN_COVERAGE and best_ref_numbers:
                return ClaimResult(
                    claim=claim,
                    verdict=Verdict.NOT_SUPPORTED,
                    confidence=round(min(0.95, 0.55 + best_coverage * 0.35), 2),
                    explanation=(
                        f"Numeric mismatch: claim states {', '.join(sorted(missing_numbers))}, "
                        f"whereas closest reference states {', '.join(sorted(best_ref_numbers))}."
                    ),
                    matched_reference=best_ref_text,
                )
            if best_coverage >= MODERATE_COVERAGE_THRESHOLD:
                return ClaimResult(
                    claim=claim,
                    verdict=Verdict.UNCERTAIN,
                    confidence=round(best_coverage * 0.7, 2),
                    explanation=(
                        f"Topic terms match ({_format_terms(best_matched)}), but claim number(s) "
                        f"{', '.join(sorted(missing_numbers))} were not found in the matched reference."
                    ),
                    matched_reference=best_ref_text,
                )

    if best_coverage >= HIGH_COVERAGE_THRESHOLD:
        missing_note = (
            f" Unmatched terms: {_format_terms(best_missing)}." if best_missing else ""
        )
        return ClaimResult(
            claim=claim,
            verdict=Verdict.SUPPORTED,
            confidence=round(min(0.98, best_coverage), 2),
            explanation=(
                f"High lexical overlap ({best_coverage:.0%}) with reference "
                f"(matched: {_format_terms(best_matched)}).{missing_note}"
            ),
            matched_reference=best_ref_text,
        )

    if best_coverage >= MODERATE_COVERAGE_THRESHOLD:
        return ClaimResult(
            claim=claim,
            verdict=Verdict.UNCERTAIN,
            confidence=round(best_coverage, 2),
            explanation=(
                f"Partial overlap ({best_coverage:.0%}): matched {_format_terms(best_matched)}, "
                f"but could not confirm {_format_terms(best_missing)}."
            ),
            matched_reference=best_ref_text,
        )

    return ClaimResult(
        claim=claim,
        verdict=Verdict.NOT_SUPPORTED,
        confidence=round(1.0 - best_coverage, 2),
        explanation=(
            f"Low overlap ({best_coverage:.0%}) with reference; "
            f"unmatched terms: {_format_terms(best_missing)}."
        ),
        matched_reference=best_ref_text if best_coverage > 0 else None,
    )


def _format_terms(terms: set[str], limit: int = 5) -> str:
    """Format a set of normalized tokens concisely for explanations."""
    if not terms:
        return "none"
    ordered = sorted(terms)
    if len(ordered) <= limit:
        return ", ".join(ordered)
    return f"{', '.join(ordered[:limit])} (+{len(ordered) - limit} more)"


def verify_answer(reference_text: str, answer_text: str) -> VerificationReport:
    """Verify every claim in `answer_text` against `reference_text`."""
    claims = split_claims(answer_text)
    raw_ref_sentences = split_claims(reference_text)
    ref_features = [(sent, *_extract_features(sent)) for sent in raw_ref_sentences]

    results = [_classify_claim(claim, ref_features) for claim in claims]

    supported = sum(1 for r in results if r.verdict is Verdict.SUPPORTED)
    not_supported = sum(1 for r in results if r.verdict is Verdict.NOT_SUPPORTED)
    uncertain = sum(1 for r in results if r.verdict is Verdict.UNCERTAIN)

    if not results:
        overall = "NO_CLAIMS"
    elif supported == len(results):
        overall = "GROUNDED"
    elif supported == 0 and not_supported > 0:
        overall = "UNGROUNDED"
    else:
        overall = "PARTIALLY_GROUNDED"

    return VerificationReport(
        results=results,
        supported_count=supported,
        not_supported_count=not_supported,
        uncertain_count=uncertain,
        overall_status=overall,
    )
