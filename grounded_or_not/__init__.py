"""Grounded or Not: deterministic claim-level grounding checker."""

from .claims import split_claims
from .verifier import ClaimResult, Verdict, VerificationReport, verify_answer

__all__ = [
    "ClaimResult",
    "Verdict",
    "VerificationReport",
    "split_claims",
    "verify_answer",
]
