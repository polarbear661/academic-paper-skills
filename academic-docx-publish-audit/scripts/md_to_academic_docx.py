#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publication-grade Markdown to Word (.docx) converter for academic submissions.

Supports three modes:
  - manuscript : A4, 1.5 line spacing, Times New Roman + SimSun, three-line tables,
                 native XML superscripts/subscripts, LaTeX math cleanup.
  - si         : Supplementary Information with cover header and automatic
                 high-DPI size-controlled embedding of Supplementary Figures
                 matching '**Supplementary Fig. SX**: ...'.
  - response   : Point-by-point Response to Referees with shaded reviewer quote
                 callout boxes, Before/After ~~strikethrough~~ rendering, and
                 in-place embedding of '> **[EMBEDDED FIGURE: path | Label: ... | Caption: ...]**'.

Dependencies: python-docx, Pillow
"""
from __future__ import annotations

import argparse
import io
import mimetypes
import re
import sys
from pathlib import Path

mimetypes.inited = True

from PIL import Image
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

_SUP_TRANS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+−")
_SUB_TRANS = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋", "0123456789+−")
_UNI_SUP_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+(?:[,–\-⁻][⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+)*")
_UNI_SUB_RE = re.compile(r"[₀₁₂₃₄₅₆₇₈₉₊₋]+(?:\.[₀₁₂₃₄₅₆₇₈₉]+)*")

TOKEN_RE = re.compile(
    r"(==\*\*\[HIGHLIGHT:[^\]]+\]\*\*=="
    r"|==\*\*\[PENDING[^\]]*\]\*\*=="
    r"|~~[^~]+~~"
    r"|<sup>.*?</sup>"
    r"|<sub>.*?</sub>"
    r"|\*\*[^*]+\*\*"
    r"|\*[^*]+\*"
    r"|`[^`]+`)",
    re.S,
)

EMBED_FIG_RE = re.compile(
    r"^\s*>\s*\*\*\[EMBEDDED FIGURE:\s*([^|\]]+?)(?:\s*\|\s*Label:\s*([^|\]]+?))?(?:\s*\|\s*Caption:\s*([^\]]+?))?\]\*\*\s*$"
)
REVIEWER_QUOTE_RE = re.compile(r"^\s*>\s*\*\*(?:Reviewer|Referee|Editor|Comment)", re.IGNORECASE)


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_paragraph_shading(paragraph, fill_hex: str, border_hex: str | None = None) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
    p_pr.append(shd)
    if border_hex:
        p_bdr = parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="18" w:space="8" w:color="{border_hex}"/>'
            f"</w:pBdr>"
        )
        p_pr.append(p_bdr)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_three_line_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="1B365D"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1B365D"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r_num = p.add_run()
    r_num.font.name = "Times New Roman"
    r_num.font.size = Pt(9.5)
    r_num.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    r_num._r.append(fld_begin)
    r_num._r.append(instr)
    r_num._r.append(fld_sep)
    r_num._r.append(fld_end)


def configure_document(doc: Document, line_spacing: float = 1.5, author: str = "") -> None:
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(2.54)
        sec.right_margin = Cm(2.54)
        add_page_number_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    normal.paragraph_format.line_spacing = line_spacing
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.space_before = Pt(0)

    if author:
        doc.core_properties.author = author
        doc.core_properties.last_modified_by = author


def clean_latex_expr(expr: str) -> str:
    """Convert general LaTeX math into clean Unicode + inline <sub>/<sup>/<b> markup."""
    s = expr.strip()
    s = s.replace(r"\!", "").replace(r"\,", " ").replace(r"\left", "").replace(r"\right", "")
    s = s.replace(r"\quad", "  ").replace(r"\qquad", "    ")
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\operatorname\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\mathbf\{([^{}]*)\}", r"**\1**", s)
    s = re.sub(r"\\mathcal\{([^{}]*)\}", r"\1", s)
    # Simple \frac{a}{b} -> (a) / (b)
    for _ in range(3):
        s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1) / (\2)", s)
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
    s = s.replace(r"\hat{\mu}", "μ̂").replace(r"\hat{y}", "ŷ").replace(r"\bar{y}", "ȳ")
    for cmd, uni in [
        (r"\Delta", "Δ"),
        (r"\alpha", "α"),
        (r"\beta", "β"),
        (r"\gamma", "γ"),
        (r"\sigma", "σ"),
        (r"\mu", "μ"),
        (r"\rho", "ρ"),
        (r"\tau", "τ"),
        (r"\lambda", "λ"),
        (r"\varepsilon", "ε"),
        (r"\epsilon", "ε"),
        (r"\sum", "∑"),
        (r"\times", "×"),
        (r"\cdot", "·"),
        (r"\pm", "±"),
        (r"\ge", "≥"),
        (r"\le", "≤"),
        (r"\neq", "≠"),
        (r"\approx", "≈"),
        (r"\sim", "~"),
        (r"\in", "∈"),
        (r"\cap", "∩"),
        (r"\cup", "∪"),
        (r"\emptyset", "∅"),
        (r"\infty", "∞"),
        (r"\circ", "°"),
        (r"\log", "log"),
        (r"\ln", "ln"),
        (r"\exp", "exp"),
        (r"\min", "min"),
        (r"\max", "max"),
        (r"\{", "{"),
        (r"\}", "}"),
    ]:
        s = s.replace(cmd, uni)

    for _ in range(3):
        s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
        s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9°])", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", s)
    s = re.sub(r"<sup>°</sup>", "°", s)
    s = s.replace(" - ", " − ").replace("(-", "(−").replace("[-", "[−")
    if s.startswith("-"):
        s = "−" + s[1:]
    s = re.sub(r"\s{2,}", " ", s)
    return s


def normalize_unicode_and_plain_scripts(text: str) -> str:
    """Convert Unicode superscripts/subscripts and plain-text unit exponents to <sup>/<sub> tags."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
            continue
        s = _UNI_SUP_RE.sub(lambda m: f"<sup>{m.group(0).translate(_SUP_TRANS)}</sup>", part)
        s = _UNI_SUB_RE.sub(lambda m: f"<sub>{m.group(0).translate(_SUB_TRANS)}</sub>", s)
        s = re.sub(r"\bR\^2\b", "R<sup>2</sup>", s)
        s = re.sub(r"\blog10\b", "log<sub>10</sub>", s)
        s = re.sub(r"\b(mg kg|µg kg|ug kg|kg|yr|day|cap|ha|L|m|cm|km)-([123])\b", r"\1<sup>−\2</sup>", s)
        out.append(s)
    return "".join(out)


def preprocess_inline_math(text: str) -> str:
    text = re.sub(r"\$([^$\n]+)\$", lambda m: clean_latex_expr(m.group(1)), text)
    return normalize_unicode_and_plain_scripts(text)


def optimize_image_for_docx(
    img_path: Path,
    max_width_px: int = 2000,
    jpeg_quality: int = 90,
) -> tuple[io.BytesIO, tuple[int, int], str]:
    """In-memory high-DPI size-controlled image optimization (never modifies source file)."""
    with Image.open(img_path) as im:
        im.load()
        w, h = im.size
        if w > max_width_px:
            new_h = max(1, int(round(h * (max_width_px / w))))
            im = im.resize((max_width_px, new_h), Image.Resampling.LANCZOS)
            w, h = im.size

        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            rgb = bg
        else:
            rgb = im.convert("RGB")

        png_buf = io.BytesIO()
        rgb.save(png_buf, format="PNG", optimize=True)
        png_size = png_buf.tell()

        jpg_buf = io.BytesIO()
        rgb.save(jpg_buf, format="JPEG", quality=jpeg_quality, subsampling=0, optimize=True)
        jpg_size = jpg_buf.tell()

        if png_size <= 450_000 or png_size <= int(jpg_size * 1.45):
            png_buf.seek(0)
            return png_buf, (w, h), "PNG"
        jpg_buf.seek(0)
        return jpg_buf, (w, h), "JPEG"


def _style_run(
    run,
    size: float,
    bold: bool,
    italic: bool,
    color: RGBColor | None,
    strike: bool = False,
) -> None:
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.strike = strike
    if color:
        run.font.color.rgb = color


def add_code_runs(
    p,
    inner: str,
    base_size: float,
    base_bold: bool,
    base_italic: bool,
    base_color: RGBColor | None,
    base_strike: bool = False,
) -> None:
    s = _UNI_SUP_RE.sub(lambda m: f"<sup>{m.group(0).translate(_SUP_TRANS)}</sup>", inner)
    s = _UNI_SUB_RE.sub(lambda m: f"<sub>{m.group(0).translate(_SUB_TRANS)}</sub>", s)
    s = re.sub(r"\b(mg kg|µg kg|ug kg|kg|yr|day|cap|ha|L|m|cm|km)-([123])\b", r"\1<sup>−\2</sup>", s)
    code_size = max(base_size - 1.2, 8.5)
    pos = 0
    for m in re.finditer(r"(<sup>.*?</sup>|<sub>.*?</sub>)", s, re.S):
        if m.start() > pos:
            r = p.add_run(s[pos : m.start()])
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
            r.font.size = Pt(code_size)
            r.bold = base_bold
            r.italic = base_italic
            r.font.strike = base_strike
            if base_color:
                r.font.color.rgb = base_color
        tok = m.group(0)
        is_sup = tok.startswith("<sup>")
        r = p.add_run(tok[5:-6])
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
        r.font.size = Pt(code_size)
        r.bold = base_bold
        r.italic = base_italic
        r.font.strike = base_strike
        if base_color:
            r.font.color.rgb = base_color
        if is_sup:
            r.font.superscript = True
        else:
            r.font.subscript = True
        pos = m.end()
    if pos < len(s):
        r = p.add_run(s[pos:])
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
        r.font.size = Pt(code_size)
        r.bold = base_bold
        r.italic = base_italic
        r.font.strike = base_strike
        if base_color:
            r.font.color.rgb = base_color


def add_formatted_runs(
    p,
    text: str,
    base_size: float = 11.0,
    base_bold: bool = False,
    base_italic: bool = False,
    base_color: RGBColor | None = None,
    base_strike: bool = False,
) -> None:
    text = preprocess_inline_math(text)
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos : m.start()])
            _style_run(r, base_size, base_bold, base_italic, base_color, base_strike)
        tok = m.group(0)
        if tok.startswith("==**[HIGHLIGHT:") or tok.startswith("==**[PENDING"):
            inner = tok[4:-4]
            r = p.add_run(inner)
            _style_run(r, base_size, True, False, RGBColor(0x9A, 0x1B, 0x1B), base_strike)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif tok.startswith("~~") and tok.endswith("~~"):
            inner = tok[2:-2]
            add_formatted_runs(p, inner, base_size, base_bold, base_italic, RGBColor(0x7A, 0x1C, 0x1C), True)
        elif tok.startswith("<sup>") and tok.endswith("</sup>"):
            inner_clean = re.sub(r"</?sub>", "", tok[5:-6])
            r = p.add_run(inner_clean)
            _style_run(r, base_size, base_bold, base_italic, base_color, base_strike)
            r.font.superscript = True
        elif tok.startswith("<sub>") and tok.endswith("</sub>"):
            r = p.add_run(tok[5:-6])
            _style_run(r, base_size, base_bold, base_italic, base_color, base_strike)
            r.font.subscript = True
        elif tok.startswith("**") and tok.endswith("**"):
            add_formatted_runs(p, tok[2:-2], base_size, True, base_italic, base_color, base_strike)
        elif tok.startswith("*") and tok.endswith("*"):
            add_formatted_runs(p, tok[1:-1], base_size, base_bold, True, base_color, base_strike)
        elif tok.startswith("`") and tok.endswith("`"):
            add_code_runs(p, tok[1:-1], base_size, base_bold, base_italic, base_color, base_strike)
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        _style_run(r, base_size, base_bold, base_italic, base_color, base_strike)


def add_markdown_table(doc: Document, table_lines: list[str]) -> None:
    rows = []
    for ln in table_lines:
        stripped = ln.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
            continue
        rows.append(cells)
    if not rows:
        return

    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_three_line_table_borders(tbl)

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        for c_idx in range(ncols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=55, bottom=55, left=85, right=85)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            if r_idx == 0:
                set_cell_shading(cell, "EDF2F7")
                add_formatted_runs(p, val, base_size=9.5, base_bold=True, base_color=RGBColor(0x1B, 0x36, 0x5D))
            else:
                add_formatted_runs(p, val, base_size=9.0)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def embed_figure(
    doc: Document,
    img_path: Path,
    caption_md: str,
    max_width_px: int = 2000,
    jpeg_quality: int = 90,
    max_w_cm: float = 15.8,
    max_h_cm: float = 19.8,
) -> None:
    img_buf, (w_px, h_px), _ = optimize_image_for_docx(
        img_path, max_width_px=max_width_px, jpeg_quality=jpeg_quality
    )
    aspect = h_px / max(w_px, 1)
    disp_w_cm = min(max_w_cm, max_h_cm / aspect)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_buf, width=Cm(disp_w_cm))

    if caption_md:
        p_cap = doc.add_paragraph()
        p_cap.paragraph_format.space_before = Pt(0)
        p_cap.paragraph_format.space_after = Pt(10)
        p_cap.paragraph_format.line_spacing = 1.15
        add_formatted_runs(p_cap, caption_md, base_size=9.5, base_color=RGBColor(0x22, 0x22, 0x22))


def convert_md_to_docx(
    md_path: Path,
    docx_path: Path,
    mode: str = "manuscript",
    author: str = "",
    si_title: str = "",
    fig_dir: Path | None = None,
    base_dir: Path | None = None,
    max_width_px: int = 2000,
    jpeg_quality: int = 90,
    skip_top_banner: bool = False,
) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    doc = Document()
    line_spacing = 1.5 if mode == "manuscript" else (1.25 if mode == "si" else 1.2)
    configure_document(doc, line_spacing=line_spacing, author=author)

    start_idx = 0
    if skip_top_banner:
        for idx, ln in enumerate(lines):
            if ln.strip() == "---":
                start_idx = idx + 1
                break

    if mode == "si":
        p_sup = doc.add_paragraph()
        p_sup.paragraph_format.space_after = Pt(4)
        p_sup.paragraph_format.line_spacing = 1.2
        add_formatted_runs(p_sup, "Supplementary Information", base_size=15, base_bold=True, base_color=RGBColor(0x1B, 0x36, 0x5D))
        if si_title:
            p_sub = doc.add_paragraph()
            p_sub.paragraph_format.space_after = Pt(10)
            p_sub.paragraph_format.line_spacing = 1.2
            add_formatted_runs(p_sub, si_title, base_size=12, base_italic=True, base_color=RGBColor(0x33, 0x33, 0x33))

    resolve_base = base_dir if base_dir is not None else md_path.parent
    i = start_idx
    current_section = ""

    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()

        if not s or s == "---":
            i += 1
            continue

        # Display math $$...$$
        if s.startswith("$$") and s.endswith("$$") and len(s) > 4:
            expr = clean_latex_expr(s[2:-2])
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            add_formatted_runs(p, expr, base_size=10.5)
            i += 1
            continue

        # Markdown table
        if s.startswith("|"):
            t_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                t_lines.append(lines[i])
                i += 1
            add_markdown_table(doc, t_lines)
            continue

        # Embedded figure tag (response or general)
        em_fig = EMBED_FIG_RE.match(ln)
        if em_fig:
            rel_path = em_fig.group(1).strip()
            label = (em_fig.group(2) or "").strip()
            caption = (em_fig.group(3) or "").strip()
            img_path = Path(rel_path) if Path(rel_path).is_absolute() else (resolve_base / rel_path).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Embedded figure not found: {img_path}")
            cap_md = f"**{label}**: {caption}" if (label and caption) else (f"**{label}**" if label else caption)
            embed_figure(doc, img_path, cap_md, max_width_px=max_width_px, jpeg_quality=jpeg_quality)
            i += 1
            continue

        # Blockquotes (Reviewer callout vs revised manuscript excerpt)
        if s.startswith(">"):
            quote_text = re.sub(r"^\s*>\s*", "", ln)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.right_indent = Cm(0.3)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.18
            if REVIEWER_QUOTE_RE.match(ln):
                set_paragraph_shading(p, "EEF4FA", border_hex="2B6CB0")
                add_formatted_runs(p, quote_text, base_size=10.2, base_color=RGBColor(0x1A, 0x36, 0x5D))
            else:
                set_paragraph_shading(p, "F8F9FA", border_hex="A0AEC0")
                add_formatted_runs(p, quote_text, base_size=10.0, base_color=RGBColor(0x2D, 0x37, 0x48))
            i += 1
            continue

        # Headings
        if s.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, s[2:].strip(), base_size=15, base_bold=True, base_color=RGBColor(0x1B, 0x36, 0x5D))
            i += 1
            continue

        if s.startswith("## "):
            heading_txt = s[3:].strip()
            current_section = heading_txt
            if mode == "manuscript" and heading_txt == "Title & Authors":
                i += 1
                continue
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.line_spacing = 1.2
            add_formatted_runs(p, heading_txt, base_size=13, base_bold=True, base_color=RGBColor(0x1B, 0x36, 0x5D))
            i += 1
            continue

        if s.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.line_spacing = 1.2
            add_formatted_runs(p, s[4:].strip(), base_size=11.5, base_bold=True, base_color=RGBColor(0x2C, 0x4A, 0x70))
            i += 1
            continue

        if s.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, s[5:].strip(), base_size=10.8, base_bold=True, base_color=RGBColor(0x33, 0x4E, 0x68))
            i += 1
            continue

        # Manuscript title / author block
        if mode == "manuscript" and current_section == "Title & Authors":
            p = doc.add_paragraph()
            if s.startswith("**") and s.endswith("**"):
                p.paragraph_format.space_after = Pt(8)
                p.paragraph_format.line_spacing = 1.2
                add_formatted_runs(p, s[2:-2], base_size=15, base_bold=True, base_color=RGBColor(0x11, 0x11, 0x11))
            else:
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.15
                is_affil = s.startswith("<sup>")
                add_formatted_runs(p, s, base_size=9.5 if is_affil else 11.0, base_color=RGBColor(0x33, 0x33, 0x33) if is_affil else None)
            i += 1
            continue

        # Bullet lists (with auto SI figure embedding in SI mode)
        if re.match(r"^(\s*)[-*]\s+", ln):
            indent_spaces = len(ln) - len(ln.lstrip(" "))
            content = re.sub(r"^\s*[-*]\s+", "", ln)
            fig_m = (
                re.match(r"^\*\*Supplementary Fig\.\s*S(\d+)\*\*:\s*(.+)$", content)
                if (mode == "si" and fig_dir is not None and "Supplementary Figures" in current_section)
                else None
            )
            if fig_m:
                fig_num = int(fig_m.group(1))
                matches = sorted(fig_dir.glob(f"Fig_S{fig_num:02d}_*.png")) or sorted(fig_dir.glob(f"Fig_S{fig_num}_*.png"))
                if not matches:
                    raise FileNotFoundError(f"Missing SI figure PNG for S{fig_num:02d} in {fig_dir}")
                embed_figure(doc, matches[0], content, max_width_px=max_width_px, jpeg_quality=jpeg_quality)
                i += 1
                continue

            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.7 + (0.5 if indent_spaces >= 2 else 0.0))
            p.paragraph_format.first_line_indent = Cm(-0.35)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.18
            bullet = "◦ " if indent_spaces >= 2 else "• "
            add_formatted_runs(p, bullet + content, base_size=10.5)
            i += 1
            continue

        # Numbered lists / References
        if re.match(r"^\d+\.\s+", s):
            p = doc.add_paragraph()
            if "References" in current_section:
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.75)
                p.paragraph_format.space_after = Pt(2.5)
                p.paragraph_format.line_spacing = 1.15
                add_formatted_runs(p, s, base_size=9.5)
            else:
                p.paragraph_format.left_indent = Cm(0.7)
                p.paragraph_format.first_line_indent = Cm(-0.4)
                p.paragraph_format.space_after = Pt(3.5)
                p.paragraph_format.line_spacing = 1.2
                add_formatted_runs(p, s, base_size=10.5)
            i += 1
            continue

        # Standard paragraph
        p = doc.add_paragraph()
        if "Figure Legends" in current_section:
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.space_after = Pt(6)
            add_formatted_runs(p, s, base_size=10.0)
        else:
            p.paragraph_format.line_spacing = line_spacing
            p.paragraph_format.space_after = Pt(6)
            add_formatted_runs(p, s, base_size=11.0 if mode == "manuscript" else 10.5)
        i += 1

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(docx_path)
    print(f"EXPORTED {docx_path} ({docx_path.stat().st_size:,} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert academic Markdown to publication-grade .docx.")
    parser.add_argument("--input", type=Path, required=True, help="Input Markdown file.")
    parser.add_argument("--output", type=Path, required=True, help="Output .docx file.")
    parser.add_argument("--mode", choices=["manuscript", "si", "response"], default="manuscript")
    parser.add_argument("--author", default="", help="Core author metadata to embed in .docx.")
    parser.add_argument("--si-title", default="", help="Paper title shown under Supplementary Information cover.")
    parser.add_argument("--fig-dir", type=Path, help="Directory of SI PNG figures (Fig_S01_*.png) for --mode si.")
    parser.add_argument("--base-dir", type=Path, help="Base dir for resolving EMBEDDED FIGURE relative paths.")
    parser.add_argument("--max-img-width", type=int, default=2000, help="Max pixel width for embedded images (~320 DPI).")
    parser.add_argument("--jpeg-quality", type=int, default=90, help="JPEG quality for large raster figures.")
    parser.add_argument("--skip-top-banner", action="store_true", help="Skip working-draft header before first '---'.")
    args = parser.parse_args()

    convert_md_to_docx(
        md_path=args.input,
        docx_path=args.output,
        mode=args.mode,
        author=args.author,
        si_title=args.si_title,
        fig_dir=args.fig_dir,
        base_dir=args.base_dir,
        max_width_px=args.max_img_width,
        jpeg_quality=args.jpeg_quality,
        skip_top_banner=args.skip_top_banner,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
