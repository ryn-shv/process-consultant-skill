# Expected test results — qrf-data-prep

Run `python tests/make_dummy_data.py` to regenerate the dummy inputs, then run the skill's script on them.

**Planted set (`submissions/`) — script exits with code 2 and these checks FAIL:**
1. Completeness — Middle East has no submission
2. Stated total — Nordics (email-extracted CSV) lines don't agree to the stated total
3. Unmapped line — Greater China "Recruitment fees" not in `assets/cost_line_mapping.csv`
4. Units — ANZ submitted in USD thousands
5. Sub-ledger recon — FA sub-ledger is 5,000 off the GL (AP and AR tie)

**Clean set (`submissions_clean/`) — exit code 0, "PASS with warnings".**

Re-run both after any change to the mapping, config or script, and record the result in SKILL.md's change log.
