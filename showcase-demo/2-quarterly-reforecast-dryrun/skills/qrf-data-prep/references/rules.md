# qrf-data-prep: business rules (plain English, for reviewers and auditors)

All rules below are read from `assets/config.json` and `assets/cost_line_mapping.csv`. The script does not contain business rules of its own.

| Rule | Value today | Where | Owner |
|---|---|---|---|
| Expected regions | 12, listed with the name variations we recognise | `config.json` → `regions` | FP&A Analyst |
| Amount units | Whole USD. A region whose total is ~1,000x off its prior forecast fails the units check | `config.json` → `unit_check_ratio` | FP&A Analyst |
| Cost-line mapping | Regional line name → model line; region-specific rows take priority over `*` rows | `cost_line_mapping.csv` | FP&A Analyst, changes approved by FP&A Manager |
| Variance flag | abs(variance) ≥ USD 250,000 **and** abs(variance %) ≥ 10%, vs prior forecast or budget, at region × model line, on the full-year figure | `config.json` → `variance` | FP&A Manager |
| Sub-ledger to GL | AP vs GL 2000 (sign flipped, tolerance 0); AR vs GL 1200 (tolerance 0); FA net book value vs GL 1500 + 1550 (tolerance USD 1,000) | `config.json` → `recon` | GL accounting / FP&A |
| Total rows | Any row whose line name contains "total" is treated as a stated total, checked against the lines and excluded from the data | script | - |
| Repeated lines | The same line twice in one file is added together and reported as a warning | script | - |

**What the script never does:** estimate a missing region, change the mapping, or adjust a figure. Missing data shows up as a failed check.

**What AI does in this skill:** turn numbers typed in an email body into the standard CSV layout, draft request and chaser emails, and draft the flag summary email from `flags.csv`. Every AI-extracted submission is labelled in the check summary, and its stated total is checked against the lines.
