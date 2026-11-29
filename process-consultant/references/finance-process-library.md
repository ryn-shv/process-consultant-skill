# Finance Process Library

Typical shapes of common finance processes. Use them to spot steps the user didn't mention, ask better questions, and suggest proven automation patterns. **Every process runs differently in practice.** Treat these as prompts to ask about, never as facts about the user's process.

## Contents
- FP&A: Monthly management reporting / BvA pack · Budget cycle · Rolling forecast · Board / ExCo deck · Headcount & cost-centre reporting · Capex tracking
- Accounting / R2R: Month-end close · Accruals · Balance sheet reconciliations · Intercompany · Bank reconciliation · Fixed assets
- P2P / O2C: AP invoice processing · Expense audit · Credit & collections reporting
- Other: Audit PBC requests · Tax data collection · Treasury cash forecast

Format: **Typical steps** → **Often forgotten** → **Automation hotspots**

---

## FP&A

### Monthly management reporting / budget-vs-actuals (BvA) pack
- **Typical steps:** GL actuals extract → budget/forecast extract → BU adjustments/inputs → consolidate → map to reporting lines → FX → variances → materiality flags → commentary (own + BU) → pack (Excel + PPT) → review → revisions → distribute → follow-up Q&A.
- **Often forgotten:** checking that actuals tie to the TB after mapping; late journals forcing a rebuild; chasing BU commentary; reformatting charts; versioning; answering follow-ups.
- **Hotspots:** PY consolidation + mapping + variances; AI commentary draft from the variance table + BU notes; PY/AI deck build from the template; STD BU commentary template with a cut-off; AI chaser emails.

### Budget / annual operating plan cycle
- **Typical steps:** issue guidelines & templates → BUs prepare submissions → collect → validate (completeness, consistency, rules) → consolidate → review iterations (multiple versions) → top-down adjustments → management review deck → final load to EPM → communicate targets.
- **Often forgotten:** version control across iterations; template changes mid-cycle; reconciling bottom-up to top-down targets; loading the final budget into systems; tracking which BUs submitted which version.
- **Hotspots:** STD locked submission template; PY validation rules + consolidation + version comparison (what changed between v3 and v4); AI submission tracker + chasers; AI review deck draft.

### Rolling forecast
- **Typical steps:** roll the actuals forward → driver updates from BUs → consolidate → compare with the prior forecast and budget → bridge charts → commentary → review → publish.
- **Often forgotten:** locking actual months; bridge (walk) preparation; reconciling to the prior forecast.
- **Hotspots:** PY roll-forward + bridges; AI commentary; SYS EPM features if available.

### Board / ExCo deck
- **Typical steps:** collect content from functions → consolidate numbers → build slides → narrative → multiple review rounds → final formatting → secure distribution.
- **Often forgotten:** checking numbers are consistent across slides; review rounds; confidentiality handling (board materials can be price-sensitive).
- **Hotspots:** PY template fill + cross-slide number check; AI narrative drafting and consistency review; STD content request template.

### Headcount & cost-centre reporting
- **Typical steps:** HR extract → finance mapping → reconcile HR to payroll → open roles → cost per FTE → report.
- **Often forgotten:** personal data sensitivity; leavers/joiners timing; contractors.
- **Hotspots:** PY reconcile + mapping (use anonymised IDs); controls on personal data.

### Capex tracking
- **Typical steps:** project list → PO/commitment extract → actual spend → compare to approved budget → forecast to complete → report.
- **Hotspots:** PY merge PO + actuals + approvals; AI project status commentary from owner emails.

---

## Accounting / record-to-report (R2R)

### Month-end close (overall)
- **Typical steps:** close calendar → sub-ledger close → accruals & prepayments → reconciliations → intercompany → journals review & posting → TB review → flux analysis → reporting.
- **Often forgotten:** status tracking across the team; late journals; approval evidence.
- **Hotspots:** AI close status tracker; PY flux analysis with thresholds + AI explanations draft; STD close checklist.

### Accruals
- **Typical steps:** identify uninvoiced spend (POs, GRNI, contracts, emails from budget holders) → estimate → prepare journals → review → post → reverse next month.
- **Hotspots:** AI collect budget-holder replies; PY calculate from PO/receipt data; PY journal upload file; MAN approval.

### Balance sheet reconciliations
- **Typical steps:** GL balance → supporting schedule/sub-ledger → compare → investigate differences → document → review & sign-off.
- **Hotspots:** PY auto-rec of balances within tolerance; AST break investigation; SYS rec tool if available.

### Intercompany
- **Typical steps:** extract IC balances per entity pair → match → investigate mismatches → agree with counterparties → adjust → eliminate.
- **Hotspots:** PY matching matrix by entity pair; AI mismatch emails to counterparties; STD IC cut-off & netting rules.

### Bank reconciliation
- **Typical steps:** bank statements → GL cash → match → unmatched items → investigate → adjust.
- **Hotspots:** PY matching rules (amount, date tolerance, reference); SYS bank feeds.

### Fixed assets
- **Typical steps:** additions from capex/AP → capitalisation review → depreciation → disposals → register reconciliation.
- **Hotspots:** PY depreciation check & register-to-GL rec; AI review invoice descriptions for capitalisation.

---

## Procure-to-pay (P2P) / order-to-cash (O2C)

### AP invoice processing
- **Typical steps:** receive invoices (email/portal) → extract → 3-way match → coding → approval → posting → payment run.
- **Hotspots:** AI extraction from PDFs; PY match; SYS OCR/AP automation if one exists; MAN payment approval (strong controls — see the controls reference).

### Expense audit
- **Hotspots:** PY policy-rule checks (limits, weekends, duplicates); AI receipt reading; AST flag review.

### Credit & collections reporting
- **Hotspots:** PY ageing + movement; AI draft dunning emails; AI collections commentary.

---

## Other

### Audit PBC (prepared-by-client) requests
- **Typical steps:** receive request list → assign owners → gather evidence → review → upload → follow-ups.
- **Hotspots:** AI parse the request list into a tracker + assign by keyword; AI chaser emails; STD evidence folder structure.

### Tax data collection (e.g., provision, indirect tax returns)
- **Hotspots:** PY extract and mapping to tax lines; AI questionnaire collation; controls on filings.

### Treasury cash forecast
- **Typical steps:** collect cash forecasts from entities → consolidate → compare with actuals → report.
- **Hotspots:** STD entity template; PY consolidation + forecast-accuracy tracking; AI commentary.
