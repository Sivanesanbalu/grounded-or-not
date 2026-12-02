# Grounded or Not

A lightweight, deterministic Python tool that checks whether individual claims in an AI-generated answer are supported by a reference document—with **no external LLM APIs or paid services**.

## Features
- Splits an AI-generated answer into individual claims (handling sentences, semicolons, bullet lists, abbreviations, and decimals).
- Classifies each claim as `SUPPORTED`, `NOT_SUPPORTED`, or `UNCERTAIN`.
- Provides a short, transparent explanation and best-matching reference sentence for every verdict.
- Includes three built-in examples (`supported`, `unsupported`, and `partially_supported`).
- Zero external runtime dependencies (Python 3.10+ standard library only).

## Installation

Clone or navigate to the project directory:

```bash
cd grounded-or-not
```

Optional: install in editable mode with `pytest` for development:

```bash
python3 -m pip install -e ".[dev]"
```

> **Note:** No installation is required to run the tool directly with `python3 -m grounded_or_not`.

## Usage (One Command)

Run all three built-in examples (`supported`, `unsupported`, `partially_supported`) with one command:

```bash
python3 -m grounded_or_not
```

Run a specific built-in example:

```bash
python3 -m grounded_or_not --example partially_supported
```

Verify custom inline text:

```bash
python3 -m grounded_or_not \
  --ref-text "Python 3.10 was released in 2021 and introduced structural pattern matching." \
  --answer-text "Python 3.10 launched in 2021. It also added built-in static type compilation."
```

Verify from files (and optionally output JSON):

```bash
python3 -m grounded_or_not --ref reference.txt --answer answer.txt --json
```

Run the automated test suite:

```bash
pytest -v
```

## Example Output

Running `python3 -m grounded_or_not --example partially_supported`:

```text
=== Example: partially_supported ===
Overall: PARTIALLY_GROUNDED (1 supported, 1 not supported, 1 uncertain, 3 total)

[1] SUPPORTED (confidence: 0.98)
    Claim:       Aurora Electric released the Model R2 commuter bike in 2024.
    Explanation: High lexical overlap (100%) with reference (matched: 2024, aurora, bike, commuter, electric (+3 more)).
    Reference:   Aurora Electric released the Model R2 commuter bike in 2024.

[2] UNCERTAIN (confidence: 0.40)
    Claim:       The bike weighs 16.5 kg and features a carbon-fiber frame with hydraulic disc brakes.
    Explanation: Partial overlap (40%): matched 16.5, bike, kg, weigh, but could not confirm brak, carbon-fiber, disc, featur, frame (+1 more).
    Reference:   The bike weighs 16.5 kg and uses a removable 48V lithium-ion battery.

[3] NOT_SUPPORTED (confidence: 0.85)
    Claim:       Standard charging from empty to full takes 2 hours.
    Explanation: Numeric mismatch: claim states 2, whereas closest reference states 4.
    Reference:   Standard charging from empty to full takes 4 hours.
    Note: Mix of supported, uncertain, and unsupported claims.
```

## How It Works

1. **Claim Splitting (`grounded_or_not/claims.py`)**: Splits the answer into atomic claim strings on sentence boundaries, semicolons, and list items while protecting decimals (`99.95%`) and common abbreviations (`e.g.`, `U.S.`, `Dr.`).
2. **Feature Extraction (`grounded_or_not/verifier.py`)**: Normalizes words into content tokens (lowercasing, stopword removal, lightweight suffix stripping), extracts numeric literals, and detects negation cues (`not`, `never`, `without`, etc.).
3. **Deterministic Classification**:
   - **Negation conflict**: High lexical overlap with opposite negation polarity -> `NOT_SUPPORTED`.
   - **Numeric conflict**: Matching topic terms with conflicting numbers -> `NOT_SUPPORTED` (or `UNCERTAIN` if reference lacks numbers on that topic).
   - **High coverage (`>= 68%`)**: Strong token overlap with consistent numbers and polarity -> `SUPPORTED`.
   - **Moderate coverage (`35% - 67%`)**: Partial overlap -> `UNCERTAIN`.
   - **Low coverage (`< 35%`)**: Insufficient evidence in reference -> `NOT_SUPPORTED`.

## Honest Limitations

This project intentionally uses simple, transparent deterministic heuristics rather than an LLM or neural NLI model. Because of that, it has real limitations:

- **Synonyms and paraphrasing**: Lexical overlap can miss valid paraphrases (e.g., *"automobile"* vs. *"car"*, or *"doubles every year"* vs. *"100% annual growth"*) and mark them `UNCERTAIN` or `NOT_SUPPORTED`.
- **Multi-sentence synthesis**: Each claim is scored against the single best-matching reference sentence. A claim that combines facts from two separate reference sentences may score as `UNCERTAIN`.
- **Word order and role reversal**: Bag-of-words token overlap cannot distinguish *"Alice acquired Bob"* from *"Bob acquired Alice"*.
- **Subtle scope or quantifier shifts**: Words like *"always"*, *"sometimes"*, *"only"*, or *"most"* are not deeply reasoned about semantically.
- **No world knowledge**: Verification is strictly closed-world against the provided reference text.
