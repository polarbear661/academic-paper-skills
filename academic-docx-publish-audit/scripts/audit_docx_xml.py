#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deep XML verification for exported academic Word (.docx) files.

Checks:
  - Raw Markdown / LaTeX / HTML syntax leakage ($, \frac{, <sup>, **, ==**, etc.)
  - Unconverted Unicode superscripts/subscripts (raw_uni_sup, raw_uni_sub)
  - Native Word XML superscript & subscript run counts
  - Yellow highlight placeholder counts & previews
  - Embedded image count and file size
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX

RAW_BAD_PATTERNS = ["$", r"\text{", r"\log_", r"\frac{", r"\sum", r"\sigma", "==**", "<sup>", "<sub>", "**", "~~"]
UNI_SUP_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]")
UNI_SUB_RE = re.compile(r"[₀₁₂₃₄₅₆₇₈₉₊₋]")


def audit_docx(docx_path: Path) -> int:
    doc = Document(docx_path)
    all_texts: list[str] = []
    n_sup = 0
    n_sub = 0
    highlights: list[str] = []

    def inspect_paragraph(p) -> None:
        nonlocal n_sup, n_sub
        all_texts.append(p.text)
        for r in p.runs:
            if r.font.superscript:
                n_sup += 1
            if r.font.subscript:
                n_sub += 1
            if r.font.highlight_color == WD_COLOR_INDEX.YELLOW and r.text.strip():
                highlights.append(r.text.strip())

    for p in doc.paragraphs:
        inspect_paragraph(p)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    inspect_paragraph(p)

    joined = "\n".join(all_texts)
    raw_syntax_hits = {bp: joined.count(bp) for bp in RAW_BAD_PATTERNS if joined.count(bp) > 0}
    raw_uni_sup = len(UNI_SUP_RE.findall(joined))
    raw_uni_sub = len(UNI_SUB_RE.findall(joined))

    with zipfile.ZipFile(docx_path, "r") as z:
        media_files = [n for n in z.namelist() if n.startswith("word/media/")]

    size_mb = docx_path.stat().st_size / (1024 * 1024)
    print(
        f"AUDIT {docx_path.name}: {len(doc.paragraphs)} paras, {len(doc.tables)} tables, "
        f"{len(media_files)} images, {size_mb:.2f} MB | "
        f"native_sup={n_sup}, native_sub={n_sub} | "
        f"raw_uni_sup={raw_uni_sup}, raw_uni_sub={raw_uni_sub} | "
        f"yellow_highlights={len(highlights)} | raw_syntax_hits={raw_syntax_hits}"
    )
    for h in highlights[:10]:
        print(f"  [HIGHLIGHT] {h[:120]}")

    failures = len(raw_syntax_hits) + (1 if raw_uni_sup > 0 else 0) + (1 if raw_uni_sub > 0 else 0)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify exported academic .docx XML formatting and hygiene.")
    parser.add_argument("files", nargs="+", type=Path, help="One or more .docx files to audit.")
    args = parser.parse_args()

    total_failures = 0
    for f in args.files:
        if not f.exists():
            print(f"[FAIL] File not found: {f}")
            total_failures += 1
            continue
        total_failures += audit_docx(f)

    print(f"\nSUMMARY: audited={len(args.files)}, failures={total_failures}")
    return 1 if total_failures > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
