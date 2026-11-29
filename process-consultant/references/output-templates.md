# Output Templates

Standard formats for Stage 3 and Stage 5 outputs, so every engagement looks the same and the results can be compared across teams.

## Contents
1. Headline metrics: definitions
2. Current-state step table
3. Step card (the side notes for each step)
4. Mermaid conventions (fallback when scripts can't run)
5. Recommendation report structure
6. Build plan table
7. Runbook template
8. Opportunity log row

---

## 1. Headline metrics: definitions

| Metric | Definition |
|---|---|
| Hands-on hours per run | Sum of `effort_minutes` across all steps and all lanes ÷ 60 (everyone's time). The per-lane breakdown shows each person or team |
| Annual hours | Hands-on hours per run × `runs_per_year` |
| Elapsed time | Working days from trigger to final output (from the user, or the critical path) |
| Handoffs | Edges where work passes to a different lane. A decision counts once, however many branches leave it |
| Manual data movements | Sum of `data_movements` per step (exact), or a keyword heuristic when the field is missing (labelled as such) |
| Control points | Steps with `is_control: true` |
| Future hours per run / annual | The same, using `future_effort_minutes` |
| Saving % | 1 − future ÷ current |

---

## 2. Current-state step table

| ID | Step | Owner | Inputs → Outputs | System | Min/run | Pain points |
|---|---|---|---|---|---|---|
| S1 | Export GL actuals | FP&A Analyst | — → GL extract (xlsx) | SAP KSB1 | 45 | Same parameters every month; slow |

---

## 3. Step card

Use this for each step in the recommendation report. These are the "side notes" on the flowchart.

```
### S4 · Consolidate BU adjustment files  — PY · Now
**What it involves:** Open ~8 BU Excel files from email, copy adjustments into the master file's input tab, check each BU is included.
**Pain today:** 3 formats in use; ~half arrive late; copy-paste errors found in review twice last quarter.
**Recommendation:** Standard BU template (STD) + "BvA Data Prep" skill merges every file uploaded, flags missing BUs and format issues.
**Tool:** ChatGPT skill (data analysis) · later: Power Automate saves attachments to SharePoint automatically.
**Time:** 120 → 15 min/run (≈ 21 hrs/yr saved) · confidence: Medium
**Check/control:** Completeness check (8/8 BUs) + sum of BU adjustments = total loaded.
**Dependencies:** BU controllers adopt the template (cut-off WD+2).
```

---

## 4. Mermaid conventions

Use only when `scripts/process_map.py` can't run. (When it can, it also writes a `.mmd` file.)

```mermaid
flowchart LR
  classDef ELIM fill:#e5e7eb,stroke:#6b7280,color:#374151,stroke-dasharray:4 3
  classDef STD fill:#fef3c7,stroke:#d97706,color:#78350f
  classDef AI fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef PY fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef SYS fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef AST fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef MAN fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
  subgraph L1["FP&A Analyst"]
    S1["S1 Export GL actuals<br/>45 min"]:::PY
  end
  subgraph L2["BU Controllers"]
    S3["S3 Send adjustments"]:::STD
  end
  S1 --> S4
  D1{"All BU files in?"}
  D1 -- No --> S3
```

Rules: one subgraph per lane; IDs match the model; decisions as `{}`; the label includes minutes; class = automation category (current state uses the *recommended* category, which makes the map an opportunity heat-map).

---

## 5. Recommendation report structure

Deliver it as a **.docx with the map images embedded** (python-docx). Relative image links in .md files don't render for most finance users. Fall back to a Canvas document with the PNGs attached. Don't paste the full report into chat.

```
# [Process name] — Process review & automation plan
Prepared for: [owner/team] · Date · Version

## 1. Executive summary
- Today: X hrs/run · Y hrs/yr · Z working days · N handoffs · M manual data movements
- Future: X' hrs/run · Y' hrs/yr (−P%) · Z' working days
- Top 3 changes: …
- What we'll build now: [skills/artefacts]
- Decisions needed: [stakeholder agreements, control changes, tool access]

## 2. Current state
[map image] · step table · key pain points (top 5)

## 3. Future state
[map image] · what changes and why · roles after the change

## 4. Step-by-step recommendations
[step cards]

## 5. Prioritised opportunities
Impact/effort table: Quick wins · Major projects · Fill-ins · Deprioritise

## 6. Roadmap
| Horizon | Item | Owner | Dependency | Hrs/yr saved |
Now (this week, ChatGPT-only) · Next (admin/stakeholders) · Later (IT/system)

## 7. Controls & risks
Control points kept/changed · validation checks added · risk register · EUC note

## 8. Assumptions & open questions

## 9. Build plan
[table, section 6]
```

---

## 6. Build plan table

| # | Artefact | Type | Covers steps | Inputs | Outputs | Checks | Effort |
|---|---|---|---|---|---|---|---|
| 1 | `bva-data-prep` | ChatGPT skill + Python | S1–S6 | GL extract, budget extract, BU files, mapping table | Master data table (xlsx), variance table, check summary | TB tie-out, 8/8 BUs, 0 unmapped | Medium |
| 2 | BU submission template + request email | Template | S3 | — | Standard xlsx + email text | Validation on columns | Low |
| 3 | `bva-pack-builder` | ChatGPT skill + Python | S7–S9 | Variance table, PPT template, BU notes | Draft PPT + commentary | Numbers in text = table | Medium |

---

## 7. Runbook template

```
# Runbook — [Process] (each [frequency])
| When | Step | Who | How | Time |
|---|---|---|---|---|
| WD-2 | Send BU request | Analyst | Run skill `bva-data-prep` → "draft BU request"; send | 5 min |
| WD+3 | Export GL + budget | Analyst | SAP variant "BVA_MONTHLY", Adaptive report "BvA" | 15 min |
| WD+3 | Prepare data | Analyst | Open skill `bva-data-prep`, upload the 3 inputs + BU files; review the check summary | 15 min |
| … | | | | |
If a check fails: [what to do]. Owner of the skill: [name/role]. Change log: in the skill's SKILL.md.
```

---

## 8. Opportunity log row

One row per opportunity (`scripts/build_workbook.py` also writes it as a CSV). It goes into the central transformation backlog.

Columns: `date, function, team, process, process_owner, step_id, step_name, category, recommendation, tool, horizon, current_hrs_yr, future_hrs_yr, hrs_saved_yr, build_effort, confidence, dependencies, status`
