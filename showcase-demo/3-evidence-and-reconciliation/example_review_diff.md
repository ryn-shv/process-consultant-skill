# Review of 'Monthly BvA reporting pack - APAC'

Reviewed by: FP&A Analyst · at 2026-11-29T13:05:41.162Z · 9 logged edit(s)

## Process-level changes
- none

## Step changes
**Added (current):** S15 "Check FX rates vs treasury"
**Removed (current):** S13 "Email pack to CFO"
- **S4 Send adjustment files** (current)
  - `assumed`: True → —
  - ✓ user confirmed this step
- **S5 Consolidate into master Excel** (current)
  - `effort_minutes`: 120 → 90
- **S6 Map accounts to P&L lines & FX** (current)
  - `next`: ["S7"] → ["S15"]
- **D2 Changes needed?** (current)
  - `next`: [{"to": "S12", "label": "Yes"}, {"to": "S13", "label": "No"}] → [{"to": "S12", "label": "Yes"}, {"to": "S14", "label": "No"}]

## Assumptions & open questions
- [Corrected] BU controllers spend ~30 min each per cycle preparing adjustments (not confirmed) → **It's 8 BUs x 45 min, not 30**

## Checks on the reviewed model
- ✓ model is structurally valid

## Headline numbers (previous → reviewed)
- hours_per_run_current: 19.0 → 18.58
- hours_per_year_current: 228.0 → 223.0
- hours_per_year_saved: 142.0 → 137.0
- saving_pct: 62.3 → 61.4

## What to do next
1. New current step S15 "Check FX rates vs treasury" - fill in missing details (time, inputs, systems) and confirm with the user if unclear.
2. S5: time changed - savings, roadmap and report figures must be regenerated.
3. COMMENT on S5 "Consolidate into master Excel": We actually use Power Query for half of this already
4. S6: flow changed - re-render maps; check the future state still covers it.
5. D2: flow changed - re-render maps; check the future state still covers it.
6. Future step F9 still lists removed current step(s) S13 under 'replaces' - update the future state.
7. ASSUMPTION Corrected: "BU controllers spend ~30 min each per cycle preparing adjustments (not confirmed)" - user says: It's 8 BUs x 45 min, not 30; update the model accordingly.
8. Re-run process_map.py and build_workbook.py, then tell the user what you changed and what you need from them.
