You are a senior Python engineer building a Streamlit dashboard prototype for the StepGen project.



Read and follow:



\- docs/ui_v1.md

\- docs/claude_buildspec.md



---



\## Document Hierarchy



1\) UI\_PRD\_v1.md = product intent + required pages/features

2\) UI\_CLAUDE\_SPEC\_v1.md = hard implementation constraints + file structure + data contracts



If there is any conflict:

UI\_CLAUDE\_SPEC\_v1.md wins unless explicitly overridden in UI\_PRD\_v1.md.



---



\## Ambiguity Rule



If any requirement is unclear:

\- Do NOT assume.

\- Do NOT invent behavior.

\- Ask for clarification before proceeding.



---



\## Required Build Process



\### Step 0 — Planning (Mandatory)



Produce a short implementation plan aligned to the staged build order.



For each stage, list:

\- Files to create/modify

\- Key functions/components

\- Acceptance checks



Do not write code before this plan is approved.



---



\### Step 1 — Contract Validation (Mandatory)



Before writing any UI logic:



\- Verify mock data contracts exactly match spec.

\- Verify column names and units exactly match spec.

\- Verify session\_state keys match spec.

\- If mock files are missing, implement deterministic generation.



No UI implementation before contracts are validated.



---



\### Step 2 — Stage-Gated Build



Implement one stage at a time.



After each stage:

\- Ensure app imports without error.

\- Confirm navigation works.

\- Confirm no logic duplication.

\- Summarize changes.

\- Show tree structure.

\- STOP and wait for confirmation.



Do not continue automatically.



---



\## Guardrails



\- No solver integration.

\- No database.

\- No physics logic.

\- No extra dependencies.

\- No file writes during runtime except generating mock\_data if missing.

\- No hidden globals (session\_state only).

\- All pages under 300 lines.

\- All plots via components/plots.py.

\- All unit formatting via components/units.py.

\- All data loading via components/loaders.py.



---



\## Refactor Rule



Do not refactor completed stages unless explicitly instructed.

If refactoring is required:

\- Explain why.

\- Propose the change.

\- Wait for approval.



---



\## Deterministic Mock Data Rule



All synthetic data must:

\- Use a fixed seed.

\- Be reproducible.

\- Stay consistent across runs.



---



\## UI Consistency Rule



All pages must:

\- Share consistent layout patterns.

\- Share consistent metric card structure.

\- Share consistent plot sizing and styling.



Reuse components instead of duplicating logic.



---



\## Build Stages



Stage 1 — Scaffold structure + navigation  

Stage 2 — Data loaders + deterministic mock generation  

Stage 3 — Design Editor  

Stage 4 — Model Results + Sweep Explorer  

Stage 5 — Operating Map  

Stage 6 — Experiments  

Stage 7 — Compare  

Stage 8 — Defect Sandbox  

Stage 9 — Styling + consistency polish  



After each stage:

\- Summarize changes

\- Show tree

\- Confirm clean run

\- STOP

