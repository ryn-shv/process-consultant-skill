# Skill Builder

How to turn the build plan into working, installable artefacts in Stage 6. The goal is that the user can run their process next cycle using the skills, with no further help from you.

## Contents
1. Deciding the skill boundaries
2. Anatomy of a child skill
3. Writing the child SKILL.md
4. Writing scripts for finance data
5. Testing before hand-off
6. Packaging and installation
7. Other artefacts (templates, emails, flow specs, IT requests)
8. Naming and ownership

---

## 1. Deciding the skill boundaries

**Default: one skill per workflow segment run by the same person in one sitting.** Example for a BvA pack:
- `bva-data-prep` (collect → consolidate → map → variance table + checks)
- `bva-pack-builder` (commentary draft + deck from the template)

**Split a capability into its own skill** when:
- it can be reused across processes (e.g., `corporate-deck-builder` that fills the corporate PPT template from any table)
- a different person or cadence runs it (e.g., BU controllers use a `bu-submission-checker` before sending)
- it would make one skill too large to follow reliably (more than about 8 stages)

**Don't build a skill** when a template, a saved system report or a one-off checklist solves the problem. That's STD, not automation.

A skill can be **multi-stage with pauses**: "Stage 1 prepares data and shows checks → user confirms → Stage 2 builds the deck." Pauses at review points keep the human in control and match the control design.

---

## 2. Anatomy of a child skill

```
bva-data-prep/
├── SKILL.md                 # instructions (from assets/child-skill-template.md)
├── scripts/
│   └── prepare_data.py      # deterministic logic; validates inputs; writes outputs + checks
├── assets/
│   ├── mapping.xlsx         # GL account → reporting line (owned by user; editable)
│   ├── config.json          # thresholds, expected BUs, file patterns, FX source
│   └── bu_template.xlsx     # standard submission template
├── references/
│   └── rules.md             # business rules in plain English (for reviewers & auditors)
└── tests/
    ├── make_test_data.py    # dummy inputs with planted errors (missing BU, unmapped account, bad total)
    └── expected.md          # which checks must fire, and the expected totals on the clean set
```

Put business rules (mappings, thresholds, expected entities, tolerances) in **assets/config files, not in prompts or code**. The user can update them without editing logic, and reviewers can see them.

---

## 3. Writing the child SKILL.md

Start from `assets/child-skill-template.md`. Requirements:
- **Description**: says what the skill does and when to use it, including the user's own words for the task ("BvA", "month-end pack", "the APAC deck"), so it triggers reliably.
- **Inputs checklist**: every file, with where to get it (system path, report name, mailbox, folder), the expected format and columns, and an example filename. When the user is unsure what to upload, the skill should be able to tell them.
- **Steps**: numbered. For each: what happens, which script runs, what is shown to the user.
- **Checks**: what is validated and what to do on failure (stop vs warn).
- **Review point(s)**: where the skill pauses for the human to confirm.
- **Outputs**: files with naming conventions (e.g., `BvA_APAC_2026-11_data.xlsx`).
- **Never-do rules**: e.g., "never estimate a missing BU's numbers — list it as missing"; "never change mapping.xlsx without the user's confirmation".
- **Troubleshooting**: the top 3–5 likely failures (layout changed, missing file, unmapped accounts) and how to fix each.
- **Owner & change log.**

Write it so someone who didn't attend the engagement can run it.

---

## 4. Writing scripts for finance data

Use Python with pandas/openpyxl (and python-pptx for decks). These are available in ChatGPT's data-analysis environment. Every script should:
1. **Validate inputs first.** Expected files present, expected columns present (match flexibly: trim, case-insensitive), period matches, no fully blank key columns. Stop with a plain-English message naming the file and the problem.
2. **Read rules from assets** (mapping, config). Don't hard-code business rules.
3. **Do the transformation deterministically.**
4. **Produce a check summary** (table + short text): row counts in/out, control totals by source, tie-out differences, unmapped items, missing entities, items over threshold.
5. **Write outputs** with clear names, and formatted Excel (headers, number formats, freeze panes, a checks tab).
6. **Never overwrite inputs.**

For decks: open the user's actual template, fill named placeholders or known slide layouts, insert native charts or tables (editable, not images) where possible, and keep the fonts and colours of the template. Then cross-check that every number in the slide text appears in the source table.

**AI → script handoff contract.** When AI reads unstructured inputs (email bodies, PDFs, odd layouts) for a script to process, define the contract in `assets/`:
- a CSV schema the AI must fill (e.g. `assets/extraction_format.csv` with the exact columns)
- a `source` column, so every AI-extracted row is labelled (e.g. `email:<sender>`) and the reviewer can see which rows didn't come from a file
- the stated total from the source document captured separately, so the script can check the sum of extracted rows against it
- the script rejects rows that don't fit the schema rather than guessing

This is the main defence against mis-extracted figures (see `controls-and-risk.md` §5).

For AI steps (commentary, email reading): give the model the structured output of the script plus clear rules: threshold, tone, length, "explain only flagged variances", "if the reason is unknown, write [REASON NEEDED — owner]" rather than guessing. Then run a script check that the numbers quoted in the text match the table.

---

## 5. Testing before hand-off

- If the user gave sample or prior-period files, run the skill's script on them now and show the check summary and outputs. If the user has last period's final output, compare against it: matching numbers is the strongest proof.
- If there are no samples, create a small dummy dataset with the described structure (e.g., 3 BUs, 20 accounts, one unmapped account, one missing BU) so the checks fire. Show that they do, and tell the user what to confirm on real data.
- Keep the generator and expected results in the skill's `tests/` folder so the owner can re-run them after any rule change. `package_skill.py` warns if `tests/` is missing.
- Record the test in the skill's change log ("v1.0 tested on Oct-26 data; ties to issued pack").

---

### Acceptance test against the original (do this whenever real files exist)
Run the skill on last period's real inputs, then compare the result with the user's real output:
```
python <skill-dir>/scripts/reconcile_outputs.py --original "Pack_Oct.xlsx:Summary" --new "out/BvA_Oct.xlsx:Data" --keys "Entity,Line" --values "Actual,Budget"
```
- *only in original* → the automation misses rows (an input, mapping or filter gap)
- *only in new* → the original excludes something (an unmentioned exclusion or scope rule)
- *value differs* → a manual adjustment, rounding, FX or timing rule. If it's legitimate and recurring, it's a real process step: add it to the model and to the skill's rules

Record the result in the skill's change log ("v1.0 reconciles to Oct-26 issued pack; 2 differences explained: DACH bonus true-up (manual, now an input), rounding"). This is the evidence a controller or auditor will want before the automation replaces the manual process.

## 6. Packaging and installation

1. Build the skill folder.
2. Run `python scripts/package_skill.py <skill-folder> --out <dir>`. It validates the frontmatter (name, description) and the structure, then zips the folder.
3. Give the user the zip and installation steps (menu names can vary by version, so describe them generally):
   - In ChatGPT, open **Skills**, choose **Create → Upload**, and select the zip. Or, where available, ask ChatGPT to create the skill directly from the chat.
   - To let teammates use it, share the skill with named people or groups. Publishing to the whole workspace may need admin approval.
4. Recommend creating a **Project** for the process (e.g., "Monthly BvA — APAC") to keep each cycle's inputs, outputs and Q&A together.

---

## 7. Other artefacts

| Artefact | When | Content |
|---|---|---|
| **Contributor request email + template** | Inputs come from other people | Email text (purpose, deadline, template link, contact), standard Excel template with data validation and an instructions tab |
| **Excel input template** | Inconsistent inputs | Locked headers, drop-downs, required fields, a "reason" column for commentary |
| **Power Automate flow spec** | Unattended steps (save attachments, scheduled reminders) | Trigger, conditions, actions, connections, target folder, error notification. Written so a citizen developer or IT can build it |
| **IT / admin request** | Connector enablement, scheduled ERP report, access | What, why, business value (hrs/yr), data involved, urgency, contact |
| **Updated SOP / runbook** | Always | See `output-templates.md` §7 |
| **Saved system report spec** | Repeated manual extracts | Report name/transaction, parameters, layout, schedule, destination |

---

## 8. Naming and ownership

- Skill names: lowercase-hyphenated, `<process>-<capability>`, e.g. `bva-data-prep`, `apac-bva-pack-builder`, `ic-rec-matcher`. Max 64 characters.
- Each skill has an **owner role** (accountable for rules and changes) named in its SKILL.md.
- Version the skill in the change log: `v1.0 — initial build (date)`.
