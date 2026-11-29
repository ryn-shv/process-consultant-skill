# Controls & Risk

Finance processes carry control, audit and confidentiality obligations. A recommendation that saves time but weakens a control is a liability. This file explains how to keep the redesign safe and easy to defend in front of controllers, internal audit and external auditors.

## Contents
1. Spotting control-relevant steps
2. Principles for AI and automation in finance
3. End-user computing (EUC) controls for skills and scripts
4. Data sensitivity
5. Risk register entries to include
6. Wording for the report

---

## 1. Spotting control-relevant steps

Mark a step `is_control: true` in the process model if it involves any of:
- **Review or approval**: reviewer sign-off, manager approval, four-eyes check.
- **Segregation of duties (SoD)**: preparer ≠ approver; requester ≠ payer; journal preparer ≠ poster/approver.
- **Reconciliation or tie-out**: sub-ledger to GL, TB tie-out, bank rec, IC agreement.
- **Thresholds**: materiality for commentary, approval limits, tolerance for recs.
- **Evidence retention**: saving sign-off emails or screenshots, rec sign-off, audit trail.
- **Feeds to the books or external outputs**: journals, statutory/regulatory reporting, tax filings, payments, guidance to investors.

If the user mentions SOX, ICFR, internal audit, "key control" or "audit evidence", treat the step as a key control. Any change to it needs the process owner's (and possibly the control owner's) approval.

---

## 2. Principles for AI and automation in finance

1. **Numbers come from systems or code, never from the model.** Code computes the figures in reports and journals, and they are traceable to source data. AI may describe, classify, extract or draft text around them.
2. **Human review before anything leaves finance or touches the books.** AI output (commentary, extracted data, decks) is reviewed by an accountable person before distribution or posting.
3. **Validation checks are built in.** Every automated step outputs a check summary (control totals, row counts, completeness, tie-outs). The reviewer looks at the checks first.
4. **Keep segregation of duties.** Automations prepare. They do not approve. A skill used by the preparer must not also perform or replace the approver's step.
5. **Explainability.** A reviewer must be able to understand what the automation did. Rules (mappings, thresholds, tolerances) live in visible files in the skill's `assets/`, not buried in prompts.
6. **Reproducibility.** Deterministic steps use scripts so the same inputs give the same outputs. Keep the inputs and outputs of each run (in the cycle's project or folder).
7. **Change control.** Changes to a skill used in a control-relevant process are versioned, tested on prior-period data and noted in the skill's change log.

---

## 3. EUC controls for skills and scripts

Many organisations treat spreadsheets, macros and scripts used in financial reporting as **end-user computing (EUC)** tools that must be inventoried and controlled. Generated skills used in control-relevant processes will probably fall into this category. Recommend that the user:
- registers the skill in the EUC inventory, if one exists (owner, purpose, criticality)
- keeps a test record: prior-period data run through the skill with outputs matching the manually prepared results
- documents logic changes in the skill's change log
- restricts edit rights (the skill owner edits; others use)

Add this as a "Next" roadmap item when the process feeds reporting or the books.

---

## 4. Data sensitivity

| Data type | Examples | Guidance |
|---|---|---|
| Personal data | Payroll, salaries, employee names, expense claims | Minimise: use IDs, aggregate. Check that the company's ChatGPT Enterprise policy allows it |
| Market-sensitive / inside information | Unreleased results, forecasts, guidance, M&A, board materials | Follow company policy. Restrict sharing of skills and projects to the need-to-know group |
| Customer / vendor data | Bank details, contracts, pricing | Minimise; never put bank details into prompts or skills unnecessarily |
| Credentials | System logins, passwords | Never include in skills, prompts or scripts |

`inspect_files.py` reports structure by default (sheet names, column headers, formula patterns, counts) and outputs no cell values unless `--samples` is used. Use samples only with the user's agreement. Prefer prior-period or sanitised files for discovery and reconciliation.

During discovery, ask for **structure, not data**: column headers, a few dummy rows, the template layout. Build skills that work with real data at run time, inside the user's own session.

---

## 5. Risk register entries to include

For each automated step, consider:
- **Completeness risk**: missing input files or entities. → Expected-vs-received checklist.
- **Accuracy risk**: wrong mapping, FX or formula. → Tie-outs, recalculation checks, unmapped-item list.
- **AI output risk**: hallucinated reasons, mis-extracted figures. → Human review; a script cross-checks that numbers in text match the data.
- **Key-person risk**: rules known only to one person. → Rules documented in the skill's assets.
- **Change risk**: source report layout changes break the script. → The script validates expected columns and stops with a clear message.
- **Access risk**: a skill shared too widely with sensitive templates. → Share only with named groups.

---

## 6. Wording for the report

Use language that controllers and auditors are comfortable with:
- "The skill **prepares** X; [role] **reviews and approves** before distribution."
- "Control totals and tie-outs are produced automatically on every run, and the reviewer evidences review of them."
- "No change to approval steps is proposed." / "We propose [change] to [control]; this requires approval from [control owner]."
- Avoid "fully automated", "no review needed" or "AI decides" for anything that is control-relevant.
