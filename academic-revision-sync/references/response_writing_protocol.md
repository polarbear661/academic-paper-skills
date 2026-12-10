# Point-by-Point Response to Referees — 12-Rule Writing Protocol

A journal-agnostic protocol for drafting high-persuasion, zero-error academic response letters.

## The 12 Core Rules

1. **Verbatim Reviewer Quotes, Complete Coverage**: Retain every single editor and reviewer comment word-for-word without deletion, silent merging, or paraphrasing. Run an automated diff script after every batch to verify `0` character deviations on quote lines.
2. **Single Source of Truth & 100% Closure**: Every number, conclusion, reference number, Main Figure number, SI Figure number, and SI Table number in the response must match the latest Manuscript, SI, and final tables 100%. Every quoted revision excerpt must be verbatim from the revised manuscript.
3. **Honest, Restrained, No Fabrication, No Internal Leaks**:
   - Explicitly acknowledge real data/methodological limitations without fabricating untested claims.
   - Never expose internal project codes, version numbers (e.g., `V14`, `V16`), internal script/variable names, or irrelevant debugging history.
   - For unaddressed or constrained items, **never** brush them off with generic *"left for future work"*. Use the **4-Step Persuasion Structure**:
     1. State the objective data/methodological hard boundary;
     2. Present existing isolation/control/sensitivity evidence already performed;
     3. Bound the direction or magnitude of potential bias;
     4. Propose a concrete, actionable path forward.
4. **Explicit Highlighting of External Placeholders**: Mark items pending final submission (repository DOIs, code URLs, Reporting Summary, ORCID checks) with `==**[HIGHLIGHT: ...]**==` so they can be located and cleared in one pass before submission.
5. **Natural Peer-Scholar Tone (De-AI Polish)**:
   - Avoid repetitive template openings (*"We thank the reviewer for this insightful comment..."* on every item).
   - Avoid em-dashes (`—`) in author prose if the journal/author prefers clean punctuation, and eliminate cliché AI filler words (`delve`, `underscore`, `meticulous`, `pivotal`, `comprehensive`, `landscape`, `paramount`, `tapestry`, `nuanced`, `intricate`).
   - Prefer conclusion-first, concise, collegial, and quantitative peer-to-peer language.
6. **Layered Structure + Selective Before → After Excerpts**:
   - **Minor / Typo items**: A crisp 1–3 sentence `Response` is sufficient.
   - **Major / Substantive items**: `Response` (conclusion first + quantitative evidence) + `Changes in manuscript` (exact section/page location + **selective excerpt**: for corrections/deletions, show 1–2 verbatim old sentences with `~~strikethrough~~` paired with 2–4 revised sentences; for pure additions, quote only the concise new text—never paste entire pages).
7. **Overlapping Comments — Self-Contained + Light Cross-Reference**: Each response must stand on its own with consistent numbers. Do not force a reviewer to hunt through another section with an empty *"See R1-4"*, and do not bloat the letter by copy-pasting multi-paragraph blocks verbatim.
8. **In-Place Figure Embedding per Reviewer**:
   - Reviewers typically jump straight to their own section during re-review. Whenever a key point relies on a revised or diagnostic figure, embed it **directly below that response**.
   - Repeating the same crucial figure across different reviewers' sections is encouraged for readability.
   - Maintain two strict gates: (a) every embedded figure must directly answer the scientific question (no padding), and (b) pre-audit every figure for visual artifacts or number conflicts before embedding.
   - Use a standardized Markdown marker for automated Word export:
     `> **[EMBEDDED FIGURE: relative/path/to/fig.png | Label: Fig. R1 | Caption: Concise caption...]**`
9. **Compact Summary Tables (Never Dump Full Raw Tables)**:
   - For complex methodological overhauls or cross-scenario comparisons, embed a compact **6–10 row Markdown summary table** right below the response so the reviewer grasps the core result in 10 seconds, and point to the full `Supplementary Table SX` for complete details.
10. **Mark-First, Batch-Upgrade Substantive Gaps**:
    - When drafting reveals a genuine analytical gap that could strengthen the paper, do not pad with vague prose and do not derail the writing session.
    - Tag it inline with `==**[PENDING UPGRADE: #ID — brief description]**==` and log it in a `Pending_Upgrade_Backlog.md`. Once the full draft is complete, prioritize and execute upgrades in one batch, then sync Manuscript, SI, and Response together.
11. **Batch Delivery & Automated QA Before Word Export**: Draft and review in manageable batches (`Editor → R1 → R2 → R3`), running automated QA (verbatim quote check, internal code scan, embedded figure path check, style check) after each batch before exporting the final `.docx`.
12. **Honest Disclosure Without Unprompted Self-Sabotage (Three-Layer Sandwich Context)**:
    - Never hide or alter weak/marginal metrics that belong in the Manuscript or SI.
    - Report them directly and transparently **where the reviewer asks about that issue**; do not gratuitously repeat raw weak numbers in unrelated responses.
    - Whenever presenting a weak or sensitive metric, wrap it in the **Three-Layer Sandwich Context**:
      1. **Scale & Companion Metrics**: Provide absolute error scales or companion positive metrics showing the model/framework remains robust;
      2. **Mechanistic / Structural Explanation**: Explain *why* the metric behaves this way (e.g., spatial scale mismatch, geochemical process, collinearity);
      3. **Downstream Safeguard**: State the concrete statistical or design safeguard already implemented (e.g., full uncertainty propagation, applicability domain masking, sensitivity bounds).
