# Process Consultant: ChatGPT Enterprise skill for Finance

A skill that interviews anyone in finance about a recurring process (by voice or text), maps it, redesigns it, says which steps can be automated and with which approved tools, estimates the time saved, and builds the skills and templates that automate it.

## What's in this folder

```
process-consultant/                  ← the skill (zip this folder to upload)
├── SKILL.md                         ← 6-stage engagement: Kickoff → Clarify → Map → Optimise → Recommend → Build
├── references/
│   ├── interview-guide.md           ← question bank, finance probes, reading transcripts, voice interviewing
│   ├── finance-process-library.md   ← typical steps / forgotten steps / hotspots for ~18 finance processes
│   ├── automation-playbook.md       ← 7 categories (ELIM/STD/AI/PY/SYS/AST/MAN), decision rules, step patterns, savings heuristics
│   ├── tool-catalog.md              ← ✏️ YOUR ORG'S APPROVED TOOLS - edit before rollout
│   ├── controls-and-risk.md         ← SOX/ICFR, SoD, EUC, data sensitivity, auditor-friendly wording
│   ├── output-templates.md          ← report structure, step cards, runbook, opportunity log
│   ├── process-model.md             ← JSON format the scripts consume
│   └── skill-builder.md             ← how child skills are designed, tested, packaged
├── scripts/
│   ├── process_map.py               ← swimlane flowchart PNG/SVG + step notes, Mermaid, editable draw.io, metrics
│   ├── build_workbook.py            ← Excel: summary, step cards with live ROI formulas, future state, build plan, roadmap, opportunity log (+CSV)
│   ├── build_editor.py              ← interactive offline workflow editor (HTML) for users to review/edit/comment
│   ├── model_diff.py                ← reads a user-reviewed model back: every change, comment and correction + next actions
│   ├── inspect_files.py             ← profiles users' real files (structure only) → process signals vs the narration
│   ├── reconcile_outputs.py         ← acceptance test: automation output vs the user's original output
│   ├── package_skill.py             ← validates + zips generated child skills for upload
│   └── model_utils.py
└── assets/
    ├── child-skill-template.md      ← template for every generated skill
    ├── workflow-editor.html         ← editor template (build_editor.py fills it with a model)
    └── example-process-model.json   ← worked example: monthly BvA reporting pack
dist/process-consultant.zip          ← ready-to-upload package
showcase-demo/
├── 1-bva-pack-example/              ← outputs from the shipped example (monthly BvA pack)
└── 2-quarterly-reforecast-dryrun/   ← a full engagement run on a quarterly reforecast narration:
                                        playback, report, runbook, maps, workbook, editor, and a built + tested child skill (qrf-data-prep)
├── 3-evidence-and-reconciliation/   ← sample working files → file_evidence.md; a reviewed model + its diff;
                                        an output reconciliation that catches a missing row and an unmentioned adjustment
```

## Rollout steps

1. **Enable Skills.** A ChatGPT Enterprise admin enables Skills (off by default for Enterprise) and sets who can create, share and publish them under *Permissions & roles*.
2. **Edit `references/tool-catalog.md`.** Mark each tool Available / On request / Not available, and add internal tools and the ERP/EPM names. This is the most important customisation, because it stops the skill recommending tools you don't have. Re-zip afterwards.
3. **Check connectors.** Confirm whether the Outlook and SharePoint connectors are enabled for finance users. Skill recommendations that rely on them are marked "Next" until they are.
4. **Upload.** In ChatGPT go to Skills → Create → Upload → `dist/process-consultant.zip`. Share it with the finance group, or publish it to the workspace.
5. **Pilot.** Run it with 2–3 process owners on real processes and collect feedback.

Re-zip after edits: `cd "FP Transformation" && zip -r dist/process-consultant.zip process-consultant -x "*/__pycache__/*" "*.DS_Store"`

## How users run it

1. Record a voice note (phone dictation, Teams/Zoom transcript, or ChatGPT dictation) walking through the process for 5–10 minutes. Paste or upload the transcript and say *"map and optimise my process"*. Alternatively, start a live voice chat and let the skill interview them, then switch to text to build.
2. Upload last cycle's real files (inputs, master file, final deck). The skill checks the narration against them.
3. Answer 2–4 short rounds of clarifying questions.
4. Review the current-state map in the interactive editor (or in chat), fix anything, and upload the saved file back.
5. Receive the future-state map, step notes, report, Excel workbook and roadmap.
6. Choose what to build and get installable skill zips, templates and a runbook. Each automation is reconciled against the user's own previous output before hand-off.

## Review loop and evidence

- **Visual review and editing.** The skill gives users `<process>_workflow_editor.html`, which opens offline in any browser. They can click steps to see tools, times, assumptions and evidence; edit, insert, delete or rewire steps; confirm or correct assumptions; comment for the AI; and **Save reviewed file**. They upload the saved JSON to ChatGPT, and `model_diff.py` tells the AI exactly what changed and what to fix.
- **Their own files as evidence.** Users upload last cycle's inputs, working model and output. `inspect_files.py` checks the narration against the files (lookup tabs, hand-typed overrides, hidden tabs, pasted chart images, numbers typed into email bodies) and flags steps nobody mentioned.
- **Proving the automation.** `reconcile_outputs.py` compares the new skill's output with the user's actual previous output. Each difference is either a bug or a hidden manual step.

## Demo script (about 15 minutes)

1. Open `showcase-demo/2-quarterly-reforecast-dryrun/01_stage2_playback.md`: the messy voice transcript turned into a clean step list plus targeted questions.
2. Show the as-is map (`maps/stage3/`), with assumptions flagged for the user to confirm, then the opportunity map and the future map (`maps/final/*_with_notes.png`): 31 → 11 hrs per quarter (−64%).
3. Open `1-bva-pack-example/*_workflow_editor.html`: click a step, edit a time, confirm an assumption, leave a comment, then save. Show `3-evidence-and-reconciliation/example_review_diff.md`, which is what the AI reads back.
4. Show `3-evidence-and-reconciliation/file_evidence.md`: what the files revealed that the narration didn't.
5. Open the workbook: change "runs per year" or a time estimate and everything recalculates.
6. Show the generated `qrf-data-prep` skill catching the errors planted in its test data (a missing region, a units error, an unmapped line, a recon break) and passing the clean set.
7. Show `3-evidence-and-reconciliation/reconciliation/reconciliation.md`, the acceptance test against the original output, then the opportunity log CSV: every engagement adds rows to a finance-wide automation backlog.

## Limitations to be upfront about

- ChatGPT doesn't run unattended. Generated skills are run by the user. Scheduled automations (e.g. saving email attachments automatically) are written up as Power Automate or IT specs.
- Connectors fetch data on request and are admin-gated.
- Tools and file generation may not work inside live voice mode. Users interview in voice and build in text.
- Time savings are estimates. The runbook asks users to log actual time for 2 cycles to verify them.

## License

MIT. See [LICENSE](LICENSE).
