---
name: <process>-<capability>
description: <What it does in one sentence>. Use this whenever <role> is doing <process, in the user's own words — e.g. "the monthly BvA", "APAC pack", "month-end variance file"> and needs to <capability>, including when they upload <typical input files> or ask to <typical phrasing>.
---

# <Skill title>

**Owner:** <role> · **Process:** <process name> · **Cadence:** <monthly, WD+3> · **Version:** 1.0

## What this skill does
<2–4 sentences: the steps it covers (from the process review: S4–S8), what it produces, and what it does NOT do (e.g. it does not approve or post anything).>

## Before you start — inputs checklist
Ask the user for any missing input and say exactly where to get it.

| # | Input | Where to get it | Format / required columns | Example file name |
|---|---|---|---|---|
| 1 | <GL actuals extract> | <SAP KSB1, variant BVA_MONTHLY> | <xlsx; Cost Center, Account, Period, Amount> | <GL_2026-11.xlsx> |
| 2 | <…> | | | |

Rules and reference data are in `assets/` (e.g. `assets/mapping.xlsx`, `assets/config.json`). Use them; don't ask the user to re-explain rules that are already recorded there.

## Steps
1. **Check inputs.** Run `python scripts/<script>.py --validate <files>`. If anything fails, show the message and stop. Explain in plain language how to fix it.
2. **<Transform / consolidate / map>.** Run `python scripts/<script>.py ...`. 
3. **Show the check summary** (completeness, control totals, tie-outs, exceptions) as a short table.
4. **⏸ Review point.** Ask the user to confirm the checks, or to resolve exceptions (e.g. map the unmapped accounts; mapping changes are saved only with the user's confirmation).
5. **<AI step, if any — e.g. draft commentary>.** Use only the figures from the script output. Explain only items flagged by the thresholds in `config.json`. When a reason is unknown, write `[REASON NEEDED — <owner>]`. Never invent one.
6. **Produce outputs**, named `<convention>`, and list what was produced.

## Checks (always run)
| Check | Pass condition | If it fails |
|---|---|---|
| Completeness | All expected <entities/BUs/files> in `config.json` present | Stop; list the missing ones; offer to draft a chaser email |
| Tie-out | Total = <TB / source total> within <tolerance> | Stop; show the difference by <entity/account> |
| Unmapped items | 0 | Warn; list the items; ask the user to map them |

## Never
- Never calculate or change figures yourself. All figures come from the scripts and source files.
- Never fill gaps with estimates; list them as missing.
- Never approve, post or send anything on the user's behalf. Draft only.

## Outputs
| File | Contents |
|---|---|
| `<name>_<period>.xlsx` | <data, variances, checks tab> |

## Troubleshooting
| Symptom | Likely cause | Fix |
|---|---|---|
| "Missing column X" | Source report layout changed | Re-run the saved report variant; or update the column map in `config.json` |
| Unmapped accounts | New GL accounts | Add them to `assets/mapping.xlsx` (owner approval) |

## Change log
- v1.0 — <date> — Initial build from process review. Tested on <period/sample> data: <result>.
