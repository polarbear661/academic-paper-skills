---
name: academic-revision-sync
description: >-
  Structured workflow for major/minor academic manuscript revisions, multi-document
  synchronization (Manuscript, Supplementary Information, and Response to Referees),
  and automated consistency auditing. Use when revising a research paper, updating
  numbers/conclusions after model or data reruns, drafting or upgrading a point-by-point
  response letter, or running pre-submission consistency and compliance checks across
  manuscript files.
---

# Academic Revision & Three-Document Synchronization

Use this skill to execute disciplined, zero-drift academic manuscript revisions across the **Manuscript**, **Supplementary Information (SI)**, and **Response to Referees**.

## Core Iron Rules (Non-Negotiable)

1. **Lock the Authoritative Baseline First**: Before editing, explicitly identify and confirm the single latest baseline file for each document (Manuscript, SI, Response). Never accidentally branch from an outdated draft, and **never overwrite** confirmed previous versions—always create a new version directory or filename.
2. **Zero-Deviation Reviewer Quote Protection**: Every original reviewer/editor comment line (e.g., `> **Reviewer #1...:**`) must remain **100% character-identical** to the source letter. Never paraphrase, trim, or silently alter reviewer text.
3. **Single Source of Truth (SSOT)**: When data or models are updated, extract all authoritative metrics into a structured facts file (e.g., `master_facts.json`) and maintain a `number_diff.csv` (old vs. new values) before editing prose.
4. **No Memory-Based Figure Captions**: Never write or update figure legends from memory. Visually inspect every final figure image (PNG/PDF) to verify panel letters (`a–i`), colorbar ranges, units, and sample sizes (`n`).
5. **Honest, Non-Causal, Clean Academic Prose**: Never describe correlations, SHAP values, feature importance, or path coefficients as causal ("drives", "causes") without causal identification. Strip all internal engineering labels (version tags, debug IDs, internal filenames) before delivery.

## Standard 5-Phase Workflow

### Phase 0: Baseline Lock & Scope Confirmation
- List the exact paths of the authoritative baseline files (Manuscript, SI, Response, Figures, Supplementary Tables).
- Confirm with the user: (a) target journal formatting conventions (citation placement before/after punctuation, British/American English, spelling of geopolitical territories), (b) whether a data/model rerun occurred, and (c) where the new version outputs should be written.

### Phase 1: Fact Extraction & Change Ledger (If Data/Model Updated)
- Build or update a machine-readable `master_facts.json` from the final analysis outputs.
- Create/update a `number_diff.csv` mapping `metric | old_value | new_value | affected_docs | sync_status`.
- Identify qualitative conclusion shifts (e.g., rank changes, significance flips, sensitivity bounds) and flag them for explicit author review before rewriting Discussion/Abstract.

### Phase 2: Manuscript & SI Revision + Visual Figure Verification
- Update Manuscript and SI strictly from `master_facts.json` and final tables.
- Inspect every Main Figure and Supplementary Figure image directly to verify:
  - Panel labels (`a, b, c...`) match the caption and in-text citations.
  - Axis/colorbar ranges, units, and sample sizes (`n`) match the text and tables.
- Mark any unresolved external items (Zenodo DOI, GitHub URL, ORCID, Reporting Summary) with explicit highlights: `==**[HIGHLIGHT: ...]**==`.
- Consult [compliance_and_sync_checklist.md](./references/compliance_and_sync_checklist.md) for causal wording, sample accounting closure, supplementary table compliance, and data-sharing anonymization checks.

### Phase 3: Point-by-Point Response to Referees
- Follow the 12-rule protocol in [response_writing_protocol.md](./references/response_writing_protocol.md):
  - Keep every reviewer comment verbatim; respond in batches (`Editor → R1 → R2 → R3`).
  - Use selective **Before (~~strikethrough~~) → After** excerpts for substantive corrections; avoid pasting full pages.
  - Embed key figures **in-place** under each reviewer's relevant item (`> **[EMBEDDED FIGURE: <rel_path> | Label: ... | Caption: ...]**`) so each reviewer can read their section independently without flipping across sections.
  - For unavoidable weak metrics, apply the **Three-Layer Sandwich Context** (absolute error scale / positive companion metrics + mechanistic reason + downstream uncertainty safeguard) without volunteering unasked flaws in unrelated items.
  - For unaddressed/constrained requests, avoid vague "future work" hand-waving; use the **4-Step Persuasion Structure** (hard boundary + existing control/isolation evidence + bias direction bound + concrete actionable path).
  - Track substantive gaps in a pending backlog (`==**[PENDING UPGRADE: #ID — ...]**==`) rather than stalling the writing flow.

### Phase 4: Automated Cross-Document Audit
Run [audit_revision_sync.py](./scripts/audit_revision_sync.py) on all revised Markdown files before declaring synchronization complete:

```bash
python "<skill_dir>/scripts/audit_revision_sync.py" \
  --files Manuscript_working.md Supplementary_Information_working.md Response_working.md \
  --ref-baseline Response_prev_baseline.md \
  --ref-target Response_working.md \
  --old-numbers old_numbers.txt \
  --banned-terms "V14,V16,notmn,draft_v" \
  --check-citations --check-ai-style \
  --check-embedded-figs --base-dir .
```

**Completion Gate**: Do not declare sync complete until:
- Reviewer quote diff = `0`
- Unintended old-number residuals = `0`
- Internal code/label leaks = `0`
- Citation-after-punctuation violations = `0` (when journal requires pre-punctuation superscripts)
- Missing embedded figure paths = `0`

After passing this audit, hand off the clean Markdown drafts to the **`academic-docx-publish-audit`** skill for publication-grade Word export and final XML/metadata verification.
