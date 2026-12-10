---
name: academic-docx-publish-audit
description: >-
  Publication-grade Markdown-to-Word (.docx) conversion and final pre-submission
  auditing for academic Manuscripts, Supplementary Information (SI), Response to
  Referees, and Office submission packages (.docx/.xlsx/.pptx). Use when exporting
  academic Markdown drafts to Word with native XML superscripts/subscripts, three-line
  tables, and high-DPI size-controlled embedded figures, or when running final XML
  rendering checks and author metadata cleanup before journal submission.
---

# Academic Word Export & Pre-Submission Final Audit

Use this skill after content editing is finalized (e.g., following `academic-revision-sync`) to produce clean, journal-ready `.docx` deliverables and verify Office package hygiene.

## Core Standards

1. **100% Native Word Superscripts & Subscripts**: Never leave raw Unicode superscripts/subscripts (`²`, `⁻¹`, `₁₀`) or raw text exponents (`R^2`, `log10`, `mg kg-1`) as unformatted body characters in Word—they render unevenly across fonts and platforms. Convert all of them into native Word XML `<w:vertAlign w:val="superscript|subscript"/>` while preserving degree symbols (`°`).
2. **High-DPI, Size-Controlled Image Embedding**: Embed SI figures and Response figures in-memory at publication sharpness (~2000 px width / ~320 DPI `LANCZOS`, lossless PNG for line art/diagrams, 4:4:4 quality-90 JPEG for heavy raster maps) without modifying source PNG files on disk. Always set `keep_with_next = True` on figure paragraphs so images never detach from their captions.
3. **Zero Raw Syntax Leakage**: Exported `.docx` files must have `0` raw Markdown/LaTeX tokens (`$`, `\frac{`, `\text{`, `<sup>`, `<sub>`, `**`, `==**`).
4. **Clean Author & Privacy Metadata**: Audit and standardize `dc:creator` and `cp:lastModifiedBy` across all submission `.docx`/`.xlsx`/`.pptx` files to remove tool defaults (`python-docx`, `openpyxl`) or unintended author strings.

## Standard 4-Step Delivery Pipeline

### Step 1: Export Publication-Grade `.docx`
Run [md_to_academic_docx.py](./scripts/md_to_academic_docx.py) for each deliverable (requires `python-docx` and `Pillow`):

- **Manuscript**:
  ```bash
  python "<skill_dir>/scripts/md_to_academic_docx.py" \
    --input Manuscript_working.md \
    --output Manuscript_Final.docx \
    --mode manuscript \
    --author "AuthorName"
  ```
- **Supplementary Information (with automatic SI figure embedding)**:
  ```bash
  python "<skill_dir>/scripts/md_to_academic_docx.py" \
    --input Supplementary_Information_working.md \
    --output Supplementary_Information_Final.docx \
    --mode si \
    --si-title "Your Paper Title" \
    --fig-dir path/to/SI_Figures \
    --author "AuthorName"
  ```
- **Response to Referees (with callout boxes, strikethrough Before/After, and in-place figures)**:
  ```bash
  python "<skill_dir>/scripts/md_to_academic_docx.py" \
    --input Response_to_Referees_working.md \
    --output Response_to_Referees_Final.docx \
    --mode response \
    --base-dir . \
    --author "AuthorName"
  ```

### Step 2: Deep Word XML Verification
Run [audit_docx_xml.py](./scripts/audit_docx_xml.py) on every generated `.docx`:

```bash
python "<skill_dir>/scripts/audit_docx_xml.py" \
  Manuscript_Final.docx \
  Supplementary_Information_Final.docx \
  Response_to_Referees_Final.docx
```

**Required Pass Criteria**:
- `raw_syntax_hits = {}` (zero raw LaTeX/Markdown/HTML syntax)
- `raw_uni_sup = 0` and `raw_uni_sub = 0` (100% native XML superscripts/subscripts)
- Expected embedded image count matches figure inventory and file size meets journal upload limits (typically `< 10–20 MB`).
- Inspect any remaining `yellow_highlights` to confirm only intentional pre-submission external placeholders (e.g., Zenodo DOI / ORCID) remain.

### Step 3: Standardize Office Metadata (`.docx` / `.xlsx` / `.pptx`)
Run [patch_office_metadata.py](./scripts/patch_office_metadata.py) across the entire submission folder:

```bash
# Audit only first
python "<skill_dir>/scripts/patch_office_metadata.py" --paths submission_dir/ --check-only

# Standardize author across all Office files losslessly
python "<skill_dir>/scripts/patch_office_metadata.py" --paths submission_dir/ --author "AuthorName"
```

### Step 4: Final Human Sign-Off Checklist
Walk through [submission_final_checklist.md](./references/submission_final_checklist.md) to confirm visual layout, file sizes, supplementary tables, and external links/DOIs before uploading to the journal portal.
