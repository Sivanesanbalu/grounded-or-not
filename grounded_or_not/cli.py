"""Command-line interface for Grounded or Not."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .examples import EXAMPLES
from .verifier import VerificationReport, verify_answer


def _format_report(title: str, report: VerificationReport) -> str:
    """Format a VerificationReport for human-readable terminal output."""
    lines = [
        f"=== {title} ===",
        (
            f"Overall: {report.overall_status} "
            f"({report.supported_count} supported, "
            f"{report.not_supported_count} not supported, "
            f"{report.uncertain_count} uncertain, "
            f"{report.total_claims} total)"
        ),
    ]
    for idx, item in enumerate(report.results, start=1):
        lines.append(f"\n[{idx}] {item.verdict.value} (confidence: {item.confidence:.2f})")
        lines.append(f"    Claim:       {item.claim}")
        lines.append(f"    Explanation: {item.explanation}")
        if item.matched_reference:
            lines.append(f"    Reference:   {item.matched_reference}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="grounded-or-not",
        description="Check whether claims in an AI-generated answer are grounded in a reference document.",
    )
    parser.add_argument("--ref", type=Path, help="Path to reference document text file.")
    parser.add_argument("--answer", type=Path, help="Path to AI-generated answer text file.")
    parser.add_argument("--ref-text", type=str, help="Inline reference text.")
    parser.add_argument("--answer-text", type=str, help="Inline AI-generated answer text.")
    parser.add_argument(
        "--example",
        choices=[*EXAMPLES.keys(), "all"],
        help="Run a built-in example (defaults to 'all' when no input is provided).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    has_ref = args.ref is not None or args.ref_text is not None
    has_answer = args.answer is not None or args.answer_text is not None

    if has_ref != has_answer:
        parser.error("Provide both reference (--ref/--ref-text) and answer (--answer/--answer-text).")

    if has_ref and has_answer:
        ref_text = args.ref.read_text(encoding="utf-8") if args.ref else args.ref_text
        answer_text = args.answer.read_text(encoding="utf-8") if args.answer else args.answer_text
        report = verify_answer(ref_text, answer_text)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(_format_report("Custom Verification", report))
        return 0

    selected = args.example or "all"
    keys = list(EXAMPLES.keys()) if selected == "all" else [selected]

    if args.json:
        payload = {
            key: {
                "description": EXAMPLES[key].description,
                **verify_answer(EXAMPLES[key].reference, EXAMPLES[key].answer).to_dict(),
            }
            for key in keys
        }
        print(json.dumps(payload, indent=2))
        return 0

    blocks = []
    for key in keys:
        example = EXAMPLES[key]
        report = verify_answer(example.reference, example.answer)
        blocks.append(f"{_format_report(f'Example: {example.name}', report)}\n    Note: {example.description}")
    print("\n\n".join(blocks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
