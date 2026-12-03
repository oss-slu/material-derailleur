MATERIAL DERAILLEUR / BWORKS — STRATEGY HANDOFF PACKAGE
Prepared December 3, 2026 | Version 1.0

Deliverables
  Product_Strategy.pdf       Dated product strategy, Appendix C section 3.
  Community_Strategy.pdf     Dated community strategy, Appendix C section 4.
  Strategy_Cover_Notes.pdf   Brief cover note for each strategy.
  Matching .docx files       Editable Word copies of the same manuscripts.

Basis
  The supplied Product Strategy.pdf and Community Strategy.pdf assessment
  rubrics, plus the user-provided Open Source with SLU Appendix C:
  https://github.com/oss-slu/handbook_tech_lead/blob/main/C.%20Templates.md
  Retrieved template file blob: 10512f3d4da5296947b3e63fd44e644474b98b5c.

  Local source review is pinned to repository HEAD:
  6a6e7cb22ab8f691849461912da7c21c831aab19 (November 9, 2026).
  A separate, bounded live PR sample was inspected December 3. It confirms
  newer activity; it is not a complete audit of the newer remote code.

Evidence discipline
  Current code observations, repository-reported historical experience,
  external primary sources, and proposed targets are identified in the
  documents. No new interview, experiment, production deployment, instructor
  feedback, stakeholder approval or application test result is invented.
  Raw course-reading notes and a standalone Community Building Checkpoint
  were unavailable. Cover notes explain what was changed and why.

Updating
  Edit source/product_manuscript.json and source/community_manuscript.json.
  Edit the corresponding source/*_cover_note.json for brief revision notes.
  From the repository root:

    python3 docs/strategies/source/assemble_manuscripts.py
    python3 docs/strategies/source/build_documents.py --pdf-engine cairo
    node_modules/.bin/prettier --write "docs/strategies/source/*.json"

  The renderer needs installed pycairo for PDFs and Python's standard library
  for DOCX. Its default mode attempts LibreOffice and falls back to Cairo;
  explicit Cairo is reliable in this workspace. DOCX and PDF line wrapping
  may differ. Each planned page begins a new section; review pagination after
  edits. PDFs use selectable text; the tree is supplied as editable SVG too.

Reproducible evidence and diagram
    python3 docs/strategies/source/measure_repository.py
    python3 docs/strategies/source/draw_opportunity_tree.py

  The metrics script reads the current local HEAD and uses the fixed
  December 3 assessment cutoff. Rerunning after a checkout change overwrites
  the baseline JSON, so preserve the recorded SHA when comparing periods.
  The static diagram script needs Pillow and DejaVu Sans fonts. It produces
  source/opportunity_tree.svg and source/opportunity_tree.png.

Review before submission
  The proposed strategy direction, publication/notification rules and pilot
  thresholds need stakeholder acceptance. Add any actual draft feedback and
  newly available research to the evidence log, then regenerate and inspect.
  The PDFs are repository artifacts for review and submission by the project
  owner. Publishing them in GitHub does not submit the course assignment.
