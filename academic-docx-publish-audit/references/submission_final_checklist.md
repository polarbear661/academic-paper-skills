# Pre-Submission Final Delivery Checklist

Complete this checklist right before uploading files to the journal submission portal.

## 1. Word Document Typography & XML Integrity
- [ ] All `.docx` files pass `audit_docx_xml.py` with `raw_syntax_hits = {}`.
- [ ] `raw_uni_sup = 0` and `raw_uni_sub = 0` (all exponents, citations, and chemical/statistical subscripts use native Word XML formatting; degree symbol `°` preserved).
- [ ] Citation superscript placement matches journal style (e.g., Nature-family journals generally place superscript citations *after* punctuation in some houses or *before* punctuation per author/editor preference—verify consistency across all three documents).
- [ ] Three-line tables have clean top/bottom borders, readable column widths, and no broken cells across pages.
- [ ] Every figure and its caption stay together (`keep_with_next = True`), with crisp legibility at 100–200% zoom.
- [ ] File sizes are within the journal portal's per-file upload cap (typically `< 10–20 MB` for SI/Response Word files).

## 2. Figures & Supplementary Tables Package
- [ ] Main Figures exported in both vector (PDF/EPS/SVG) and high-resolution raster (PNG/TIFF, ≥300 DPI) formats as required by the journal.
- [ ] All Supplementary Tables (`.xlsx`) open cleanly, have English-only headers/notes, consistent decimal/significant-figure rounding, and no stray internal version tags (`V14`, `V16`, `draft`, `test`).
- [ ] Figure numbering (`Fig. 1–N`, `Fig. S1–SM`) and Table numbering (`Table S1–SK`) are contiguous with no gaps or skipped numbers.

## 3. Metadata & Privacy Hygiene
- [ ] `patch_office_metadata.py` verified `failures = 0` across all `.docx`, `.xlsx`, and `.pptx` files.
- [ ] No unintended creator names (`python-docx`, `openpyxl`, AI assistant names, or personal system paths) remain in `docProps/core.xml`.

## 4. Final External Placeholders Clearance
- [ ] All `==**[HIGHLIGHT: ...]**==` / yellow-highlighted placeholders are resolved:
  - [ ] Data repository DOI (e.g., Zenodo / Figshare) filled and verified active/reserved
  - [ ] Code repository URL / release DOI filled and verified
  - [ ] Reporting Summary / Editorial Policy Checklist attached
  - [ ] Corresponding author ORCID and funding/grant numbers verified
