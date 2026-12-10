# Compliance, Scientific Rigor & Three-Document Sync Checklist

Use this checklist during Phase 2 and Phase 4 of a manuscript revision.

## 1. Quantitative & Structural Closure
- [ ] **Sample Accounting Closure**: Total records = modeled + excluded + unpaired; every sub-count in Abstract, Results, Methods, SI Methods, Figure legends, and `Table S1` sums cleanly with zero discrepancy.
- [ ] **Old-Number Residual Scan**: After any data/model rerun, scan Manuscript, SI, and Response against all superseded numbers from the previous version (`0` unintended hits).
- [ ] **Cross-Reference Integrity**: Every `Fig. X`, `Fig. SX`, `Table SX`, and reference number (`[1–N]` or `<sup>1–N</sup>`) exists and points to the exact intended item.
- [ ] **Unit & Notation Consistency**: Units (`mg kg⁻¹`, `%`, `yr⁻¹`), decimal precision / significant figures, and statistical notation (`R²`, `RMSE`, `95% CI`, `SD` vs `SE`) are uniform across text, tables, and figures.

## 2. Visual Figure & Legend Audit (Mandatory Visual Check)
- [ ] Open and visually inspect **every** Main Figure and SI Figure PNG/PDF.
- [ ] Verify exact panel letters (`a`, `b`, `c`, ...) shown on the image match the legend and in-text references.
- [ ] Verify colorbar min/max values, axis labels, thresholds, and legend categories match the text.
- [ ] Verify embedded text inside workflow/schematic figures (e.g., sample sizes `n = ...`) was updated after the latest data cleaning.

## 3. Scientific Framing & Statistical Rigor
- [ ] **No Unwarranted Causal Language**: Correlations, SHAP values, feature importance, and path/SEM coefficients use associative/predictive language (*"associated with"*, *"predictive contribution"*, *"consistent with"*), never causal verbs (*"drives"*, *"causes"*, *"leads to"*) unless backed by causal identification.
- [ ] **Scenario vs. Prediction**: Projections explicitly state what is held fixed, what varies, extrapolation bounds, and uncertainty magnitude—never framed as deterministic forecasts.
- [ ] **Threshold Provenance**: Every regulatory or screening threshold specifies value, source standard/year, unit, matrix/species, and applicability conditions.

## 4. Publishing Compliance & Privacy Hygiene
- [ ] **Zero Internal Engineering Leakage**: No internal version tags (`V14`, `V16`, `final_v3`), debug suffixes (`notmn`, `test_run`), internal task IDs, or local file paths anywhere in Manuscript, SI, Response, or Supplementary Tables.
- [ ] **Supplementary Table Language & Formatting**: Zero non-English characters (e.g., stray Chinese headers/notes) in English submission tables; no unresolved `unknown`/`NaN` placeholders where clean labels are expected.
- [ ] **Geopolitical / Territory Terminology**: For global country-level datasets (e.g., FAOSTAT, UN), use compliant column headers (`country_or_territory` / `economy`) and standard international naming conventions consistently in text and tables.
- [ ] **Public Data Anonymization & Redistribution Balance**: When releasing compiled site databases (e.g., `Table S1`), verify: (a) no unauthorized redistribution of third-party covariate rasters/datasets, (b) coordinate rounding/anonymization is transparently documented if applied, and (c) internal batch IDs are replaced with clean sequential anonymous IDs (`Site_0001`, `Ref_0001`).
- [ ] **External Placeholders Tracked**: All remaining pre-submission items (Zenodo/Figshare DOI, GitHub URL, ORCID, Reporting Summary) are explicitly tagged `==**[HIGHLIGHT: ...]**==` for final clearance.
