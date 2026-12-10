#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Automated cross-document revision audit for academic Markdown drafts.

Checks supported:
  1. Verbatim reviewer/editor quote comparison (--ref-baseline & --ref-target)
  2. Superseded old-number residual scan (--old-numbers)
  3. Internal engineering tag / banned term leak scan (--banned-terms)
  4. Citation-after-punctuation detection (--check-citations)
  5. AI-style cliché & em-dash scan on non-quote author lines (--check-ai-style)
  6. Embedded figure path existence verification (--check-embedded-figs)
  7. Remaining ==**[HIGHLIGHT: ...]**== / ==**[PENDING ...]**== inventory
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_AI_CLICHES = [
    "delve",
    "delves",
    "delving",
    "underscore",
    "underscores",
    "underscoring",
    "meticulous",
    "meticulously",
    "pivotal",
    "tapestry",
    "paramount",
    "intricate",
    "testament",
    "realm",
]

QUOTE_PREFIX_RE = re.compile(r"^\s*>\s*\*\*(?:Reviewer|Referee|Editor|Comment)", re.IGNORECASE)
EMBED_FIG_RE = re.compile(r"\*\*\[EMBEDDED FIGURE:\s*([^|\]]+)")
HIGHLIGHT_RE = re.compile(r"==\*\*\[[^\]]+\]\*\*==")
POST_PUNCT_SUP_RE = re.compile(r"[.,;:]\s*(?:<sup>\s*[\d,\-\u2013\s]+</sup>|[⁰¹²³⁴⁵⁶⁷⁸⁹]+(?:[,–\-⁻][⁰¹²³⁴⁵⁶⁷⁸⁹]+)*)")


def load_terms(path_or_csv: str | None) -> list[str]:
    if not path_or_csv:
        return []
    p = Path(path_or_csv)
    if p.exists() and p.is_file():
        lines = []
        for raw in p.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if s and not s.startswith("#"):
                lines.append(s)
        return lines
    return [t.strip() for t in path_or_csv.split(",") if t.strip()]


def extract_reviewer_quotes(md_path: Path) -> list[tuple[int, str]]:
    quotes: list[tuple[int, str]] = []
    for idx, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), start=1):
        if QUOTE_PREFIX_RE.match(line):
            quotes.append((idx, line.rstrip()))
    return quotes


def audit_reviewer_quotes(baseline: Path, target: Path) -> int:
    q_base = extract_reviewer_quotes(baseline)
    q_targ = extract_reviewer_quotes(target)
    errors = 0
    print(f"\n[1] Verbatim Reviewer Quote Audit: {baseline.name} vs {target.name}")
    print(f"    Baseline quote lines: {len(q_base)} | Target quote lines: {len(q_targ)}")
    if len(q_base) != len(q_targ):
        print(f"    [FAIL] Count mismatch: baseline={len(q_base)}, target={len(q_targ)}")
        errors += 1
    for i, ((lb, tb), (lt, tt)) in enumerate(zip(q_base, q_targ), start=1):
        if tb != tt:
            print(f"    [FAIL] Quote #{i} differs (base L{lb} vs target L{lt}):")
            print(f"      BASE: {tb[:140]}")
            print(f"      TARG: {tt[:140]}")
            errors += 1
    if errors == 0:
        print(f"    [PASS] {len(q_base)}/{len(q_base)} reviewer quote lines match 100% verbatim.")
    return errors


def audit_file(
    md_path: Path,
    old_numbers: list[str],
    banned_terms: list[str],
    check_citations: bool,
    check_ai_style: bool,
    check_embedded_figs: bool,
    base_dir: Path,
) -> int:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    failures = 0
    print(f"\n=== Auditing: {md_path} ({len(lines)} lines) ===")

    # Highlight / Pending inventory (informational)
    highlights = []
    for idx, ln in enumerate(lines, start=1):
        for m in HIGHLIGHT_RE.finditer(ln):
            highlights.append((idx, m.group(0)))
    print(f"  [INFO] Highlight/Pending markers: {len(highlights)}")
    for idx, h in highlights[:10]:
        print(f"    L{idx}: {h}")
    if len(highlights) > 10:
        print(f"    ... and {len(highlights) - 10} more")

    # Old numbers residual scan (skipping reviewer quote lines)
    if old_numbers:
        hits = []
        for idx, ln in enumerate(lines, start=1):
            if QUOTE_PREFIX_RE.match(ln):
                continue
            for num in old_numbers:
                if re.search(rf"(?<![\w.]){re.escape(num)}(?![\w.])", ln):
                    hits.append((idx, num, ln.strip()[:120]))
        print(f"  [CHECK] Old-number residuals: {len(hits)}")
        for idx, num, snippet in hits[:20]:
            print(f"    [FAIL] L{idx} matched '{num}': {snippet}")
        failures += len(hits)

    # Banned internal terms scan
    if banned_terms:
        hits = []
        for idx, ln in enumerate(lines, start=1):
            if QUOTE_PREFIX_RE.match(ln):
                continue
            for term in banned_terms:
                if re.search(rf"(?i)(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])", ln):
                    hits.append((idx, term, ln.strip()[:120]))
        print(f"  [CHECK] Internal/banned term leaks: {len(hits)}")
        for idx, term, snippet in hits[:20]:
            print(f"    [FAIL] L{idx} matched '{term}': {snippet}")
        failures += len(hits)

    # Citation-after-punctuation check
    if check_citations:
        hits = []
        for idx, ln in enumerate(lines, start=1):
            if QUOTE_PREFIX_RE.match(ln):
                continue
            for m in POST_PUNCT_SUP_RE.finditer(ln):
                hits.append((idx, m.group(0), ln.strip()[:120]))
        print(f"  [CHECK] Post-punctuation superscript citations: {len(hits)}")
        for idx, tok, snippet in hits[:20]:
            print(f"    [FAIL] L{idx} '{tok}': {snippet}")
        failures += len(hits)

    # AI style & em-dash check (non-quote lines)
    if check_ai_style:
        em_hits = []
        cliche_hits = []
        cliche_re = re.compile(r"\b(" + "|".join(re.escape(w) for w in DEFAULT_AI_CLICHES) + r")\b", re.IGNORECASE)
        for idx, ln in enumerate(lines, start=1):
            s = ln.strip()
            if not s or QUOTE_PREFIX_RE.match(ln) or s.startswith(">") or s.startswith("#"):
                continue
            if "—" in ln:
                em_hits.append((idx, s[:120]))
            for m in cliche_re.finditer(ln):
                cliche_hits.append((idx, m.group(0), s[:120]))
        print(f"  [CHECK] Non-quote em-dashes ('—'): {len(em_hits)} | AI cliché words: {len(cliche_hits)}")
        for idx, snippet in em_hits[:10]:
            print(f"    [WARN] Em-dash L{idx}: {snippet}")
        for idx, word, snippet in cliche_hits[:10]:
            print(f"    [WARN] Cliché '{word}' L{idx}: {snippet}")

    # Embedded figures path check
    if check_embedded_figs:
        missing = []
        found = 0
        for idx, ln in enumerate(lines, start=1):
            m = EMBED_FIG_RE.search(ln)
            if m:
                rel = m.group(1).strip()
                fig_path = (base_dir / rel).resolve() if not Path(rel).is_absolute() else Path(rel)
                if fig_path.exists():
                    found += 1
                else:
                    missing.append((idx, rel))
        print(f"  [CHECK] Embedded figures: {found} found, {len(missing)} missing")
        for idx, rel in missing:
            print(f"    [FAIL] L{idx} missing figure: {rel}")
        failures += len(missing)

    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit academic Markdown revision drafts for consistency and hygiene.")
    parser.add_argument("--files", nargs="+", required=True, help="Markdown files to audit.")
    parser.add_argument("--ref-baseline", type=Path, help="Baseline Response MD for verbatim quote check.")
    parser.add_argument("--ref-target", type=Path, help="Revised Response MD for verbatim quote check.")
    parser.add_argument("--old-numbers", help="Path to file (one per line) or comma-separated superseded numbers.")
    parser.add_argument("--banned-terms", help="Path to file (one per line) or comma-separated internal/banned tags.")
    parser.add_argument("--check-citations", action="store_true", help="Flag superscript citations placed after punctuation.")
    parser.add_argument("--check-ai-style", action="store_true", help="Flag em-dashes and AI cliché words in author prose.")
    parser.add_argument("--check-embedded-figs", action="store_true", help="Verify all EMBEDDED FIGURE paths exist.")
    parser.add_argument("--base-dir", type=Path, default=Path("."), help="Base directory for resolving relative figure paths.")
    args = parser.parse_args()

    total_failures = 0
    if args.ref_baseline and args.ref_target:
        total_failures += audit_reviewer_quotes(args.ref_baseline, args.ref_target)

    old_numbers = load_terms(args.old_numbers)
    banned_terms = load_terms(args.banned_terms)

    for f in args.files:
        p = Path(f)
        if not p.exists():
            print(f"[FAIL] File not found: {p}")
            total_failures += 1
            continue
        total_failures += audit_file(
            p,
            old_numbers=old_numbers,
            banned_terms=banned_terms,
            check_citations=args.check_citations,
            check_ai_style=args.check_ai_style,
            check_embedded_figs=args.check_embedded_figs,
            base_dir=args.base_dir,
        )

    print(f"\nSUMMARY: total_failures={total_failures}")
    return 1 if total_failures > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
