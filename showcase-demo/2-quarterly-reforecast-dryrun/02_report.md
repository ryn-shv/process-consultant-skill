# Quarterly reforecast close: process review and automation plan
Prepared for: FP&A Analyst (reforecast owner) and FP&A Manager · 2026-11-29 · v1.0 (dry run)

> **Assumptions warning.** In this dry run, the round-1 answers (playback questions 1–6) were assumed rather than given by the user. Every figure marked *(A)* depends on an assumption in section 8. Please confirm or correct these before the report is shared.

## 1. Executive summary
- **Today:** 31.0 hands-on hours per quarter (29.5 analyst + 1.5 manager) · **124 hrs/yr** · about 9 working days from Oracle close to deck *(A)* · 14 steps · 8 handoffs · 10 manual data movements (keyword estimate) · 3 control points.
- **Future:** about 11.2 hrs per quarter · **about 45 hrs/yr, a saving of about 79 hrs/yr (−64%)**. The realistic range is 60–80 hrs/yr, and the first two cycles should save about half that. Elapsed time falls to about 7 working days, but only if the regions accept a WD+5 cut-off.
- **Top 3 changes:**
  1. **One data-prep skill** (`qrf-data-prep`) reads all 12 regional submissions in whatever shape they arrive, maps them to model lines, reconciles the sub-ledgers to the GL and flags big variances. This saves about 53 hrs/yr.
  2. **A standard regional template with a WD+5 cut-off** removes most of the chasing and reformatting at source. It needs the regional leads to agree.
  3. **A deck-builder skill** fills the 12-slide CFO template with native charts and drafts commentary for flagged lines. This saves about 20 hrs/yr.
- **What we'll build now:** `qrf-data-prep` (built and tested in this engagement), the regional submission template and request email (included in that skill), and a saved-report spec for the Oracle extracts.
- **Decisions needed:** the regional leads accept the template and cut-off (the FP&A Manager to sponsor) · the variance threshold (USD 250k and 10% assumed) · who owns the cost-line mapping · whether the sub-ledger-to-GL recon is a formal control and who owns it.

## 2. Current state
![Current state](maps/final/quarterly-reforecast-close_current.png)
(Editable: `maps/final/quarterly-reforecast-close_current.drawio` · Mermaid: `.mmd` · as-is map for validation: `maps/stage3/`)

| ID | Step | Owner | Inputs → Outputs | System | Min/run | Pain points |
|---|---|---|---|---|---|---|
| S1 | Download AP, AR, FA reports + GL TB | Analyst | Oracle → 4 extracts | Oracle | 45 *(A)* | Same parameters every quarter |
| S2 | Request inputs from 12 regions | Analyst | Contact list → request | Outlook | 30 *(A)* | No template or cut-off |
| S3 | Prepare and send regional reforecast | Regional leads | → 12 submissions, mixed formats | Excel / Outlook / SharePoint | (their time) | 3 channels; 3–4 late *(A)* |
| S4 | Collect submissions, chase late regions | Analyst | Emails, SharePoint → 12 files/notes | Outlook, SharePoint | 330 *(A)* | "A day and a half"; no tracker |
| D1 | All 12 in and usable? | Analyst | | | – | Loop back to chasing |
| S5 | Reformat regional inputs to model layout | Analyst | Submissions → model layout | Excel | 240 | Different layout per region |
| S6 | Map cost lines, load into model | Analyst | Mapping (partial) → updated model | Excel | 180 | Mapping partly from memory |
| S7 | Reconcile sub-ledgers to GL ◆ | Analyst | Extracts, TB → recon | Excel | 120 | By hand |
| S9 | Variances vs prior forecast and budget | Analyst | Model → variance view | Excel | 120 *(A)* | "Big" judged by eye |
| S10 | Flag big variances to manager | Analyst | → email | Outlook | 30 *(A)* | |
| S11 | Manager review ◆ | FP&A Manager | | | 60 *(A)* | |
| S12 | Answer questions, update model | Analyst | | Excel | 180 *(A)* | A couple of rounds |
| S13 | Build 12-slide CFO deck | Analyst | Model, template → deck | PowerPoint | 480 | Copy-paste charts; commentary from scratch |
| S14 | Manager reviews deck ◆ | FP&A Manager | | | 30 *(A, step assumed)* | |
| S15 | Send deck to CFO office | Analyst | | Outlook | 15 *(A)* | |

**Top pain points:** (1) collecting and chasing 12 submissions across 3 channels, (2) reformatting and re-keying each region's layout, (3) a cost-line mapping that partly lives in the analyst's head, (4) copying charts and writing commentary from scratch for the deck, (5) review rounds that send the analyst back into the data.

## 3. Future state
![Future state](maps/final/quarterly-reforecast-close_future.png)

What changes:
- **Front-loaded request (WD-5)** with a template and cut-off. Regions submit into one SharePoint folder.
- **One skill run** replaces reformatting, mapping, the recon and the variance work. The analyst reviews a check summary instead of building the numbers.
- **One paste** into a single input tab of the model, instead of pasting into many tabs. A later restructuring of the model would make this cleaner.
- **The manager sees the check summary first**, so questions arrive with the evidence already in hand.
- **The deck builder** produces a first draft. The analyst edits the commentary and the manager reviews.

Roles after the change: the analyst runs and reviews the skills and owns the mapping; regional leads use the template; the manager approves the reforecast and the deck, as today.

## 4. Step-by-step recommendations

### S4 · Collect submissions and chase late regions — AI · Now
**What it involves:** Saving attachments, copying numbers out of email bodies, downloading files from SharePoint, tracking who has sent, and chasing.
**Pain today:** about 5.5 hrs hands-on *(A)* within 1.5 days elapsed. There is no tracker, and numbers are re-keyed from email text.
**Recommendation:** Upload everything to `qrf-data-prep`. AI turns email-body numbers into the standard layout. The script lists who is received, missing or a duplicate, and the skill drafts chasers. *Later:* the SharePoint/Outlook connector or Power Automate saves attachments automatically (confirm availability).
**Tool:** ChatGPT skill (data analysis) · **Time:** 330 → 120 min/run (≈ 14 hrs/yr) · confidence: Medium
**Check/control:** 12/12 checklist. Totals extracted by AI must agree to the total stated in the email, and AI-extracted submissions are always flagged for comparison.
**Dependencies:** none for Now.

### S5 · Reformat regional inputs — PY · Now
**What it involves:** Rebuilding each region's numbers into the model's layout.
**Recommendation:** The script detects the header row, recognises column names from an alias list in `config.json`, handles wide (Q1–Q4) and long (Quarter + Amount) layouts, text numbers and parentheses, and outputs one long table.
**Time:** 240 → 30 min (≈ 14 hrs/yr) · confidence: Medium (tested on dummy layouts only)
**Check:** stated totals agree to the lines; lines read = load table + unmapped (control total).

### S6 · Map cost lines and load model — PY · Now
**Recommendation:** The mapping table lives in `assets/cost_line_mapping.csv`, with region-specific rows overriding generic ones. Unmapped lines fail the check, and the analyst maps each one once. The output is a load table in the model's layout for a single paste.
**Time:** 180 → 40 min (≈ 9 hrs/yr) · **Check:** 0 unmapped · **Dependency:** seed the mapping from the model's mapping tab; agree an owner.

### S7 · Reconcile sub-ledgers to GL — PY · Now · control kept
**Recommendation:** The script totals AP open items, AR open items and FA net book value, and compares each with the GL control accounts (2000; 1200; 1500 + 1550 *(A)*) within the tolerances in config. Breaks fail the check. The analyst reviews, and the output is kept as evidence.
**Time:** 120 → 30 min (≈ 6 hrs/yr) · **Check:** difference within tolerance per ledger · **Dependency:** account list and tolerances confirmed with GL accounting.

### S9 · Variances — PY · Now
**Recommendation:** Variance table vs prior forecast and budget at region × model line (full year), flagged when abs ≥ USD 250k **and** ≥ 10% *(A)*.
**Time:** 120 → 20 min (≈ 7 hrs/yr) · **Check:** recalculation check.

### S10 · Flag email — AI · Now
**Recommendation:** The skill drafts the email from `flags.csv` using the regions' reasons. A missing reason appears as `[REASON NEEDED - regional lead]`.
**Time:** 30 → 10 min · **Check:** every flagged line is in the email, and its numbers match the file.

### S13 · Build CFO deck — PY + AI · Now (second build)
**Recommendation:** `qrf-deck-builder` fills the 12-slide template using python-pptx (native, editable charts) from the variance table, drafts commentary only for flagged lines, and produces a number cross-check list.
**Time:** 480 → 180 min (≈ 20 hrs/yr) · confidence: Medium · **Dependencies:** the template file; a sample of last quarter's deck.

### S1 · Oracle extracts — STD · Now
Save the four reports with fixed parameters. *Later:* schedule them to SharePoint (needs IT; confirm availability). 45 → 20 min.

### S2 / S3 · Request and regional submission — AI + STD · Now / Next
Standard request text, template (drop-downs, whole-USD validation, reason column) and a WD+5 cut-off. Both are drafted and included in `qrf-data-prep/assets`. **Adoption is Next:** it needs the regional leads to agree. Benefit: less chasing and reformatting, and reasons arrive with the numbers.

### S11 / S14 · Manager reviews — MAN · kept
No change to approvals. The manager reviews the check summary first. 60 → 50 min. The deck review stays at 30 min.

### S12 · Answer questions — AST · Now
Keep each cycle's inputs and outputs in a ChatGPT Project named "Quarterly reforecast" for fast drill-downs. 180 → 120 min *(A)*.

### S15 · Send deck — AI · Now
The skill drafts the cover email. 15 → 10 min.

## 5. Prioritised opportunities

| | Low effort | High effort |
|---|---|---|
| **High impact** | **Quick wins:** `qrf-data-prep` (S4–S10, ~53 hrs/yr); regional template + cut-off (STD, needs agreement) | **Major:** `qrf-deck-builder` (~20 hrs/yr, Medium build); restructure the model to one load tab (Later) |
| **Low impact** | **Fill-ins:** saved Oracle reports (~2 hrs/yr); cycle Project for Q&A (~4 hrs/yr); cover-email drafting | **Deprioritise:** RPA on Oracle |

## 6. Roadmap
| Horizon | Item | Owner | Dependency | Hrs/yr saved |
|---|---|---|---|---|
| Now | `qrf-data-prep` skill (built) | FP&A Analyst | Real-data test on last quarter | ~53 |
| Now | Saved Oracle report parameters | FP&A Analyst | Oracle access | ~2 |
| Now | Cycle ChatGPT Project | FP&A Analyst | – | ~4 |
| Now | `qrf-deck-builder` skill | FP&A Analyst | Deck template file | ~20 |
| Next | Regional template + WD+5 cut-off | FP&A Manager (sponsor) | Regional leads agree | enables S4/S5 savings; cuts elapsed time ~2 days |
| Next | Register skills in the EUC inventory; test record | FP&A Analyst | EUC policy | control |
| Next | SharePoint/Outlook connector for submissions | Admin | Connector enablement (Unknown) | +~5 |
| Later | Oracle scheduled reports to SharePoint | IT | Oracle scheduling | +~1 |
| Later | Restructure the 20-tab model to take one load tab | FP&A | Model owner time | +~5 |

## 7. Controls and risks
- **Control points kept:** the sub-ledger-to-GL recon (now script-prepared, analyst-reviewed, evidence retained), the manager's review of the reforecast, and the manager's review of the deck. No approval step is removed.
- **Validation checks added:** 12/12 completeness, one file per region, stated-total tie-out, control total (read = loaded + unmapped), unmapped lines = 0, units sanity, variance recalculation, and recon tolerance per ledger.
- **The skill prepares and the manager approves.** Figures come from the script, never from the model's own arithmetic. AI only extracts email text, drafts emails and drafts commentary, and every AI-extracted submission is labelled for comparison.
- **Risk register:**
  - *Completeness:* missing region → hard FAIL, with a provisional run only on request.
  - *Accuracy:* mapping or units error → unmapped FAIL and units FAIL.
  - *AI extraction:* wrong number from an email → stated-total check and side-by-side review.
  - *Key person:* mapping knowledge is in one head → now in `cost_line_mapping.csv`.
  - *Change:* an Oracle layout change → the script stops with a named column error.
  - *Access:* forecasts are likely market-sensitive → share the skill and Project with named FP&A members only.
- **EUC:** the reforecast feeds CFO decisions, so register `qrf-data-prep` in the EUC inventory and keep the real-data parallel-run record.

## 8. Assumptions and open questions
**Assumptions (round-1 answers assumed in this dry run):**
- A1: The trigger is the Oracle soft close at WD+3 and the deck is due WD+12, so about 9 working days elapsed.
- A2: About 5.5 hrs of the 1.5 days is hands-on. Channels split about 6 Excel / 3 email / 3 SharePoint, and 3–4 regions are late each quarter.
- A3: The mapping is partly in a tab and partly from memory, and regions rename lines occasionally.
- A4: The GL side of the recon is an Oracle TB with control accounts 2000 / 1200 / 1500 + 1550. The recon runs before the model is loaded, and there is a break about 1 quarter in 4.
- A5: A variance is "big" when it is ≥ USD 250k **and** ≥ 10%, at region × line, full year.
- A6: The manager review is 60 min, with 2 question rounds of about 90 min each. The deck review (30 min) was not mentioned in the narration.
- A7: Untimed steps (Oracle download, request, variance calculation, flag email, send) were estimated.
- A8: Regional leads' preparation time is excluded from the headline hours.
- A9: Sub-ledger data feeds actuals-to-date and the working-capital / capex lines of the model.
- A10: The tool catalog is at its defaults (connectors, Power Automate and Oracle scheduling are Unknown).

**Open questions:** Is the recon a documented or SOX control, and who owns it? Will the regions accept the template and cut-off? Can Oracle reports be scheduled? Can the model take one load tab? Who owns the mapping? Is the deck market-sensitive?

## 9. Build plan
| # | Artefact | Type | Covers steps | Inputs | Outputs | Checks | Effort | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `qrf-data-prep` | ChatGPT skill + Python | S2, S4, D1, S5, S6, S7, S9, S10 | 12 submissions, AP/AR/FA, GL TB, prior forecast, budget | Data-prep xlsx (load table, variances, flags, recon, checks), check summary, flags.csv, draft emails | 10 checks (see skill) | Medium | **Built v1.0, tested on dummy data** |
| 2 | Regional template + request/chaser email | Template | S2, S3 | – | `regional_submission_template.xlsx`, `request_email.md` | Drop-downs, numeric validation | Low | **Built** (in skill assets) |
| 3 | Saved Oracle report spec | Spec | S1 | – | Report names + parameters | Script checks period/rows | Low | To do (needs report names from the user) |
| 4 | `qrf-deck-builder` | ChatGPT skill + python-pptx | S13, S15 | Variance table, flags, deck template, last deck | Draft 12-slide deck, commentary, cross-check list | Every slide number in the data; 12 slides | Medium | Next build; needs the template |
| 5 | Cycle Project setup | ChatGPT Project | S12 | Each cycle's outputs | Q&A space | – | Low | To do |

Workbook with live ROI formulas: `workbook/quarterly-reforecast-close_process_review.xlsx` · Opportunity log: `workbook/quarterly-reforecast-close_opportunity_log.csv`.

**Which should I build next?** I recommend the Now items: the data-prep skill is done, so the deck builder is next once you share the template.
