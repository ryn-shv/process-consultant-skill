---
name: qrf-data-prep
description: Prepares the quarterly reforecast (QRF) data pack. It tracks which of the 12 regional finance leads have submitted, turns their reforecasts (Excel in any layout, SharePoint files, or numbers typed in an email) into one table in the model's layout, maps regional cost lines to model lines, reconciles the Oracle AP, AR and fixed-asset sub-ledgers to the GL, and flags big variances vs last quarter's forecast and budget. Use it whenever the FP&A analyst is doing "the reforecast close", "quarterly reforecast", "QRF" or "the regional reforecast inputs", uploads regional reforecast files or Oracle AP/AR/FA reports, asks who hasn't submitted yet, or asks to draft the request, chasers or the variance flag email for their manager.
---

# Quarterly reforecast: data prep

**Owner:** FP&A Analyst (reforecast owner) · **Process:** Quarterly reforecast close · **Cadence:** quarterly, WD-5 to WD+6 · **Version:** 1.0

## What this skill does
Covers steps S2, S4, S5, S6, S7, S9 and S10 of the process review: request → collect and chase → reformat → map → sub-ledger-to-GL reconciliation → variances → flag email. It produces a data-prep workbook (load table for the model, variances, flags, recon, checks), a check summary for the manager, and draft emails.
It does **not** update the 20-tab model, approve anything, or send any email. The analyst pastes the load table into the model and sends the emails.

## Before you start: inputs checklist
Ask for anything missing and say where to get it. Files can be uploaded in any order.

| # | Input | Where to get it | Format / required columns | Example file name |
|---|---|---|---|---|
| 1 | Regional submissions (12) | Email attachments, the SharePoint reforecast folder, or numbers typed in an email body (paste the email text) | Any layout with a cost-line column and Q1–Q4 columns (or Quarter + Amount). The region must be in the file name or a Region column | `DACH_reforecast_FY26-Q3.xlsx` |
| 2 | AP open items | Oracle AP report (saved parameters, period end) | xlsx; an amount column such as *Amount Remaining* | `AP_open_items.xlsx` |
| 3 | AR open items | Oracle AR aging report | xlsx; *Amount Due Remaining* | `AR_aging.xlsx` |
| 4 | Fixed-asset register | Oracle Assets register report | xlsx; *Net Book Value* | `FA_register.xlsx` |
| 5 | GL trial balance | Oracle GL trial balance, period end | xlsx; *Account* and *Ending Balance* (or Debit and Credit) | `GL_TB_FY26-Q3.xlsx` |
| 6 | Prior-quarter forecast | Export from the reforecast model (last quarter's version) | Region, Model line, Q1–Q4 | `Prior_forecast_FY26-Q2.xlsx` |
| 7 | Budget | Export from the reforecast model's budget tab | Region, Model line, Q1–Q4 | `Budget_FY26.xlsx` |

Rules and reference data are in `assets/config.json` (regions, thresholds, GL accounts, tolerances, column names) and `assets/cost_line_mapping.csv`. Plain-English versions are in `references/rules.md`. Use them; don't ask the user to explain rules that are already recorded there.

## Steps

### A. Request (WD-5)
1. Draft the request to each regional lead from `assets/request_email.md`. Attach `assets/regional_submission_template.xlsx`. Fill in the dates the user gives you, and leave `{placeholders}` you don't know visible. The user sends the emails.

### B. Collect and chase (WD+3 to WD+5)
2. **Email-body submissions.** For each region that typed numbers in an email, turn the numbers into a CSV in the layout of `assets/email_extraction_format.csv`. Name it `<Region>_email.csv`. Copy the numbers exactly as written. Don't calculate, round or fill gaps. If the email states a total, add it as a `Total` row (full-year total in Q1, zeros elsewhere). If no total is stated, leave the row out and tell the user to check the extraction against the email line by line. Show the user the CSV next to the original text before continuing.
3. **Status.** Run
   `python scripts/prepare_reforecast.py status --config assets/config.json --submissions <uploaded files>`
   and show the received / missing / duplicate table. Offer chasers for the missing regions (text in `assets/request_email.md`).

### C. Prepare the pack (once all 12 are in, about WD+5)
4. **Run.**
   `python scripts/prepare_reforecast.py run --config assets/config.json --mapping assets/cost_line_mapping.csv --submissions <files> --ap <AP> --ar <AR> --fa <FA> --gl-tb <TB> --prior <prior> --budget <budget> --period <FYxx-Qx> --out <folder>`
   If the script prints `STOPPED:`, show the message, explain the fix in plain words, and stop.
5. **Show the check summary** (`QRF_<period>_check_summary.md`) as a short table: FAILs first, then WARNs.
6. **⏸ Review point.** Ask the user to resolve every FAIL before going on:
   - *Unmapped lines:* propose a model line for each, using the mapping's existing patterns. Add the rows to `cost_line_mapping.csv` only after the user confirms, then re-run.
   - *Missing region:* draft a chaser. Re-run with `--provisional` only if the user explicitly asks for a provisional pack. Its files are then marked PROVISIONAL.
   - *Stated total disagrees:* re-read the original email or file. If you made an extraction error, fix it. Otherwise, ask the region.
   - *Units:* ask the region, or the user, whether the file is in thousands. Never rescale silently.
   - *Recon break:* show the difference by ledger. The user queries GL accounting. A break can only be accepted with the FP&A Manager's agreement, and the reason is recorded in the summary.
7. **Flag email.** From `QRF_<period>_flags.csv`, draft the email to the FP&A Manager: one line per flagged item with the region, model line, variance vs prior forecast and vs budget (in USD k, rounded as in the file), and the reason from the submission. Where the reason column says `[REASON NEEDED - regional lead]`, keep that text. Never invent a reason. Attach the check summary.
8. **Outputs.** List the files. Tell the user to paste the `Load table` sheet into the model's input tab, and to keep the workbook and check summary in the cycle's ChatGPT Project or folder as review evidence.

## Checks (the script runs them every time)
| Check | Pass condition | If it fails |
|---|---|---|
| Completeness | 12/12 regions in `config.json` | FAIL: list missing; draft chasers; provisional run only on request |
| One submission per region | No region has two files | FAIL: ask which is current; remove the other |
| Submissions readable | Every file has a cost-line column and Q1–Q4 (or Quarter + Amount) | FAIL: message names the file and the problem |
| Stated totals | Sum of lines = the file's or email's stated total | FAIL: re-check the extraction or ask the region |
| AI-extracted submissions | (always a warning) | User compares the extracted figures to the original email |
| Unmapped cost lines | 0 | FAIL: propose mapping; user confirms; re-run |
| Control total | Lines read = load table + unmapped | FAIL: report as a script defect to the owner |
| Units sanity | No region ~1,000x off its prior forecast | FAIL: confirm units with the region |
| Variance recalculation | Sum of line variances = total difference | FAIL: script defect |
| Sub-ledger to GL (AP, AR, FA) | Difference within tolerance | FAIL: query GL accounting; manager decides |

## Never
- Never calculate, estimate or change figures yourself. All figures come from the script and the source files.
- Never fill a missing region or a missing reason. Report it as missing or `[REASON NEEDED]`.
- Never change `cost_line_mapping.csv` or `config.json` without the user's explicit confirmation. Note every change in the change log below.
- Never send, approve or post anything. Draft only.

## Outputs
| File | Contents |
|---|---|
| `QRF_<period>_data_prep.xlsx` | Checks · Submission status · Load table (paste into model) · Variances · Flags · Recon · Unmapped · Long data (audit trail with source file per line) |
| `QRF_<period>_check_summary.md` | One-page check summary for the manager |
| `QRF_<period>_flags.csv` | Flagged variances with reasons (input for the flag email) |

## Troubleshooting
| Symptom | Likely cause | Fix |
|---|---|---|
| `STOPPED: ... no sheet has a cost-line column` | The region used a header we don't recognise | Add the header text to `column_aliases.cost_line` in `config.json` (with owner OK), or ask the region to use the template |
| `cannot tell which region this is` | No region in the file name or a Region column | Rename the file to start with the region name |
| `could not find a header row` for AP/AR/FA/TB | Oracle report layout changed or the wrong file was uploaded | Check the file; add the new column name to `recon.<ledger>.amount_column_aliases` |
| Many unmapped lines for one region | The region renamed its lines | Map once in `cost_line_mapping.csv` using a region-specific row |
| Units check fails | Region submitted in thousands | Ask the region to resubmit in whole USD |

## Change log
- v1.0 - 2026-11-29 - Initial build from the process review (dry run). Tested on a dummy dataset: 12 regions in 7 layouts (standard template, title rows plus Total row, long format, text numbers with parentheses, local-language line names, 3 email-extracted CSVs). All planted issues were caught: missing region, wrong stated total, unmapped line, thousands, FA recon break of 5,000. The clean set gives PASS with warnings. **Not yet tested on real data:** run it on last quarter's actual files and compare the load table and variances with the issued model before relying on it.
