# Process Model (JSON)

The process model is the single source of truth for the engagement. Build it in Stage 2–3, add automation fields in Stage 4 and `future_steps` in Stage 4–5. The scripts `process_map.py` and `build_workbook.py` read it. A complete example is in `assets/example-process-model.json`. Copy its shape.

## Top level

```json
{
  "process": { ... },
  "lanes": ["FP&A Analyst", "BU Controllers", "FP&A Manager", "CFO"],
  "steps": [ ... ],
  "future_steps": [ ... ],
  "files": [ ... ],
  "assumptions": ["..."],
  "open_questions": ["..."],
  "review": { ... }
}
```

- `assumptions` / `open_questions`: plain strings, or objects `{"text", "status": "Open|Confirmed|Corrected|Rejected", "response"}` (the editor saves objects; all scripts accept both).
- `review`: written by the workflow editor: `reviewer`, `reviewed_at`, `general_comments`, `changelog[]` (every edit: step, field, from, to). Read it with `model_diff.py`. Clear it (or leave it) when you save your corrected model; it's history, not instructions to repeat.

## `files[]` (evidence the user shared)

| Field | Type | Notes |
|---|---|---|
| `name` | string | File name as uploaded |
| `role` | enum | `input`, `working` (model/master file), `output`, `template`, `sop`, `email`, `reference` |
| `step_ids` | string[] | Steps the file belongs to |
| `summary` | string | One line from `inspect_files.py` (e.g. "4 sheets, 1 hidden, 198 formulas") |
| `signals` | string[] | The process signals that matter for this process |

## `process`

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | ✓ | e.g. "Monthly BvA reporting pack — APAC" |
| `function` | string | | e.g. "Finance" |
| `team` | string | | e.g. "FP&A" |
| `owner` | string | | Role, not a personal name, unless the user wants names |
| `purpose` | string | | One line |
| `trigger` | string | ✓ | e.g. "GL close complete (WD+3)" |
| `frequency` | string | ✓ | monthly / quarterly / weekly / annual / ad hoc |
| `runs_per_year` | number | ✓ | Used for annualising |
| `deadline` | string | | e.g. "WD+6" |
| `elapsed_days_current` | number | | Working days, trigger → output |
| `elapsed_days_future` | number | | Estimated |
| `final_output` | string | | e.g. "15-slide PPT + Excel backup" |
| `consumers` | string[] | | Who receives it |
| `hourly_cost` | number | | Only if the user provides one |
| `currency` | string | | With `hourly_cost` |
| `date` | string | | ISO date of the engagement |
| `assumed_fields` | string[] | | Process-level fields that are guesses, e.g. `["deadline", "elapsed_days_future"]` |

## `steps[]` (current state)

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string | ✓ | `S1`, `S2`… decisions `D1`… start/end `START`/`END` |
| `name` | string | ✓ | Verb-first, ≤ 8 words for the map |
| `type` | enum | ✓ | `start`, `end`, `task`, `decision`, `wait` |
| `lane` | string | ✓ | Must be one of `lanes` |
| `phase` | string | | Collect / Prepare / Analyse / Review / Report / Distribute |
| `description` | string | | What it involves (step-card text) |
| `inputs` | string[] | | |
| `outputs` | string[] | | |
| `systems` | string[] | | |
| `effort_minutes` | number | tasks | Hands-on time per run (midpoint), for **everyone** doing the step (e.g. 8 BU controllers × 30 min = 240). Estimate and mark `assumed` if unknown; don't leave it out |
| `day` | string | | When it happens, e.g. `WD+3` or `Day 2`; shown on the map |
| `data_movements` | integer | | Number of manual data movements in the step (download, export, copy-paste, re-key, upload, emailing a data file). Give it for every step to get an exact count; otherwise the scripts use a keyword heuristic and say so |
| `wait_hours` | number | | Elapsed waiting before/within the step |
| `pain_points` | string[] | | |
| `is_control` | bool | | Review/approval/rec/SoD — see controls reference |
| `control_note` | string | | What the control is |
| `assumed` | bool | | true if the step or its numbers are assumptions |
| `evidence` | array | | `[{"file": "BvA_master.xlsx", "finding": "Mapping tab feeds 40 VLOOKUPs", "status": "confirms|contradicts|adds"}]` |
| `evidence_status` | enum | | `confirmed`, `contradicted`, `discovered` (found in files, not narrated), `not_evidenced` |
| `review_comment` | string | | The user's comment from the editor. Act on it, then clear it |
| `next` | array | ✓ (except `end`) | List of IDs, or objects `{"to": "S5", "label": "Yes"}` for decisions/labelled edges. Loops back to earlier steps are allowed (rework) |
| `automation` | object | Stage 4 | See below |

### `automation`

| Field | Type | Notes |
|---|---|---|
| `category` | enum | `ELIM`, `STD`, `AI`, `PY`, `SYS`, `AST`, `MAN` |
| `recommendation` | string | One or two sentences |
| `tool` | string | From the tool catalog |
| `future_effort_minutes` | number | Including review; 0 for ELIM |
| `build_effort` | enum | `Low`, `Medium`, `High` |
| `confidence` | enum | `High`, `Medium`, `Low` |
| `horizon` | enum | `Now`, `Next`, `Later` |
| `impact` | enum | `High`, `Medium`, `Low` |
| `dependencies` | string[] | |
| `check` | string | The validation check or control on the automated step |
| `artefact` | string | Name of the child skill or artefact that **automates or simplifies** this step. Leave it blank for manual steps the artefact only supports (the build plan ignores MAN/ELIM steps anyway) |
| `enables` | string | For STD and other upstream fixes whose benefit shows up in later steps, e.g. "standard template makes the S5 saving possible". Credit the time saving to the step where the time is actually saved, and use `enables` to explain the link |

## `future_steps[]`

Same fields as `steps` (no `automation` object needed). Add:
- `category`: the category of the step as redesigned (colours the map)
- `replaces`: list of current-state step IDs this step covers
- `artefact`: the skill or tool that runs it

Keep the future state readable. Merging several steps into one skill-driven step is normal (e.g. "Run `bva-data-prep` skill — S1–S6").

## Validation rules (the scripts check these)
- IDs are unique; every `next` target exists.
- Every `lane` used appears in `lanes`. Unknown lanes are added automatically, with a warning.
- Exactly one `start` is recommended. If none is given, steps with no incoming edges are treated as starts.
- Numbers are non-negative.
