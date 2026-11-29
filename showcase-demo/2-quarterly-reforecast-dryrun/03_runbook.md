# Runbook: Quarterly reforecast close (each quarter)
Skill: `qrf-data-prep` v1.0 · Owner: FP&A Analyst (reforecast owner) · Keep each cycle's files in the ChatGPT Project "Quarterly reforecast" (one chat per quarter).

**Install once:** In ChatGPT, open Skills → Create → Upload and choose `qrf-data-prep.zip` (menu names may vary by version). Share it only with named FP&A colleagues. Then create the Project "Quarterly reforecast".
**Before the first real cycle:** Run the skill on **last quarter's** actual files and compare the load table and variances with the model you issued. Fix the mapping or aliases until they match, and note the result in the skill's change log. Copy the model's mapping tab into `assets/cost_line_mapping.csv` and the 12 region names into `assets/config.json`.

| When | Step | Who | How | Time |
|---|---|---|---|---|
| WD-5 | Send the reforecast request | Analyst | In the Project, say "qrf-data-prep: draft the request for FY26-Q4, cut-off <date>". Check it, attach the template and send. | 10 min |
| WD+3 | Run the Oracle reports | Analyst | AP, AR and Fixed Asset reports plus the GL trial balance, using saved parameters. Save them to the cycle folder. | 20 min |
| WD+3 to WD+5 | Track submissions | Analyst | Upload whatever has arrived and paste any email-body submissions. Say "who's missing?" The skill shows the status table and drafts chasers. **Compare each AI-extracted email table with the original email.** | 20 min a day |
| WD+5 | Prepare the data pack | Analyst | Upload all 12 submissions, the 4 Oracle files, and the prior forecast and budget exports from the model. Say "run the data pack for FY26-Q4". | 15 min |
| WD+5 | Review the checks | Analyst | Read the check summary. Resolve every FAIL (see below), then re-run. | 20–40 min |
| WD+5/6 | Load the model | Analyst | Paste the **Load table** sheet into the model's input tab. Check that the model total equals the load-table total. | 20 min |
| WD+6 | Send flags to the manager | Analyst | Say "draft the flag email". Edit any `[REASON NEEDED]` items and send it with the check summary. | 10 min |
| WD+6/7 | Manager review | FP&A Manager | Review the check summary first, then the flags. Reply to approve or ask questions. **Save the reply in the cycle folder** as review evidence. | 50 min |
| WD+7 | Answer questions | Analyst | Ask the Project questions such as "show DACH marketing by quarter vs prior". Update the model and re-run the skill if inputs change. | ~2 hrs |
| WD+8/9 | Build the deck | Analyst | Manual for now. `qrf-deck-builder` is the next build. | 1 day today, ~3 hrs later |
| WD+9 | Deck review, then send | Manager, then Analyst | Review, then send to the CFO office. | 40 min |

**If a check fails**
| Check | What to do |
|---|---|
| Completeness (missing region) | Send the drafted chaser. Run a provisional pack only if the manager wants to start the review without that region. |
| Unmapped cost lines | Accept or correct the skill's proposed mapping, then re-run. New mappings are saved to the skill's mapping file. Note each change in the change log. |
| Stated total disagrees | Re-check the email or file. If the region's own numbers don't add up, ask the region. |
| Units sanity | The region probably sent thousands. Ask them to resubmit in whole USD. |
| Sub-ledger-to-GL break | Email GL accounting with the recon tab. Don't proceed without the manager's agreement, and record the reason. |
| `STOPPED:` message | A file is unreadable or a column is missing. Check you uploaded the right file. If the Oracle layout changed, add the new column name to `config.json`, with the owner's OK. |

**Measure the benefit:** for the first 2 cycles, log the actual hands-on time per step in the Project. Compare it with the baseline of 31 hrs per quarter, and the future estimate of about 11 hrs.
**Skill owner:** FP&A Analyst. **Changes:** logged in the skill's SKILL.md change log and tested on prior-quarter data before use.
