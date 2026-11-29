"""Generate a small dummy dataset for testing qrf-data-prep.

Planted issues (so the checks fire):
  - Middle East: no submission (completeness FAIL)
  - Nordics (email-extracted CSV): stated total does not agree to the lines (FAIL)
  - Greater China: 'Recruitment fees' is not in the mapping (unmapped FAIL)
  - ANZ: submitted in USD thousands (units FAIL)
  - FA sub-ledger is 5,000 off the GL (recon BREAK; AP and AR tie)
  - several layouts: clean template, title rows + Total row, long format, text numbers with
    parentheses, local-language line names, email-extracted CSVs
A second, clean folder (submissions_clean/) has all 12 regions with no planted issues.
"""
import os
import random
import shutil

import pandas as pd

random.seed(7)
OUT = os.path.dirname(os.path.abspath(__file__))
SUB = os.path.join(OUT, "submissions")
CLEAN = os.path.join(OUT, "submissions_clean")
ORA = os.path.join(OUT, "oracle")
for d in (SUB, CLEAN, ORA):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

REGIONS = ["NA East", "NA West", "LATAM", "UK&I", "DACH", "France", "Nordics", "Southern Europe",
           "Middle East", "India", "Greater China", "ANZ"]
LINES = ["Salaries & benefits", "Contractors", "Travel & entertainment", "Marketing", "Facilities",
         "IT & software", "Professional fees", "Other opex", "Capex"]
SCALE = {"Salaries & benefits": 3_000_000, "Contractors": 600_000, "Travel & entertainment": 250_000,
         "Marketing": 800_000, "Facilities": 500_000, "IT & software": 400_000, "Professional fees": 200_000,
         "Other opex": 120_000, "Capex": 700_000}
Q = ["Q1", "Q2", "Q3", "Q4"]


def q_split(fy):
    w = [0.24, 0.25, 0.25, 0.26]
    vals = [round(fy * x, -3) for x in w]
    vals[-1] = round(fy - sum(vals[:-1]), 0)
    return vals


prior, budget, refc = [], [], {}
for r in REGIONS:
    size = random.uniform(0.5, 1.6)
    for l in LINES:
        b = round(SCALE[l] * size * random.uniform(0.8, 1.2), -3)
        p = round(b * random.uniform(0.95, 1.05), -3)
        f = round(p * random.uniform(0.97, 1.03), -3)
        budget.append([r, l, *q_split(b)])
        prior.append([r, l, *q_split(p)])
        refc[(r, l)] = f
# planted big movements
refc[("NA East", "Salaries & benefits")] *= 1.18
refc[("DACH", "Marketing")] *= 0.6
refc[("India", "Capex")] *= 1.5
refc = {k: round(v, -3) for k, v in refc.items()}

cols = ["Region", "Model line"] + Q
pd.DataFrame(prior, columns=cols).to_excel(os.path.join(OUT, "Prior_forecast_FY26-Q2.xlsx"), index=False)
pd.DataFrame(budget, columns=cols).to_excel(os.path.join(OUT, "Budget_FY26.xlsx"), index=False)

# local names per region (what each region calls the model line)
LOCAL = {l: l for l in LINES}
LOCAL_UK = {**LOCAL, "Salaries & benefits": "Staff costs", "Travel & entertainment": "T&E", "Facilities": "Rent"}
LOCAL_DACH = {**LOCAL, "Salaries & benefits": "Personalkosten"}
LOCAL_FR = {**LOCAL, "Salaries & benefits": "Frais de personnel", "IT & software": "Software licences"}
LOCAL_GC = {**LOCAL, "Professional fees": "Advisory"}


def rows_for(region, names=LOCAL, unit=1):
    out = []
    for l in LINES:
        out.append([names[l], *[v / unit for v in q_split(refc[(region, l)])]])
    return out


def write_all(folder, planted):
    # NA East - clean standard template from SharePoint
    df = pd.DataFrame([[ "NA East", n, *v, "Merit increase pulled forward" if n.startswith("Salaries") else ""]
                       for n, *v in rows_for("NA East")], columns=["Region", "Cost line", *Q, "Reason"])
    df.to_excel(os.path.join(folder, "NA_East_reforecast_template.xlsx"), index=False)

    # NA West - title rows, different headers, Total row
    rows = rows_for("NA West")
    total = sum(sum(v) for _, *v in rows)
    with pd.ExcelWriter(os.path.join(folder, "Reforecast NA West v2.xlsx")) as xw:
        pd.DataFrame([["NA West reforecast FY26 - prepared by regional finance"], [""]]).to_excel(xw, index=False, header=False)
        body = pd.DataFrame([[n, *v, ""] for n, *v in rows] + [["Total", total, 0, 0, 0, ""]],
                            columns=["Line item", "Q1 Fcst", "Q2 Fcst", "Q3 Fcst", "Q4 Fcst", "Comments"])
        body.to_excel(xw, index=False, startrow=3)

    # LATAM - long format
    long = []
    for n, *v in rows_for("LATAM"):
        for q, a in zip(["Qtr 1", "Qtr 2", "Qtr 3", "Qtr 4"], v):
            long.append([n, q, a])
    pd.DataFrame(long, columns=["Cost category", "Quarter", "Amount"]).to_excel(os.path.join(folder, "latam_rf.xlsx"), index=False)

    # UK&I - text numbers, month-range headers, local names, a credit in parentheses
    uk = []
    for n, *v in rows_for("UK&I", LOCAL_UK):
        uk.append([n, *[f"{x:,.0f}" for x in v], ""])
    uk.append(["Other", "(12,000)", "0", "-", "0", "Release of prior-year accrual"])
    # keep totals consistent with refc: adjust Other opex line
    pd.DataFrame(uk, columns=["Description", "Jan-Mar", "Apr-Jun", "Jul-Sep", "Oct-Dec", "Notes"]).to_excel(
        os.path.join(folder, "UKI forecast.xlsx"), index=False)

    # DACH and France - SharePoint files with local-language lines
    pd.DataFrame([[n, *v] for n, *v in rows_for("DACH", LOCAL_DACH)], columns=["Cost line", *Q]).to_excel(
        os.path.join(folder, "DACH_RF.xlsx"), index=False)
    pd.DataFrame([[n, *v] for n, *v in rows_for("France", LOCAL_FR)], columns=["Cost line", *Q]).to_excel(
        os.path.join(folder, "France_reforecast.xlsx"), index=False)

    # Email-body submissions, already turned into the standard CSV by the AI step
    for reg in ["Nordics", "Southern Europe", "India"]:
        rows = rows_for(reg)
        total = sum(sum(v) for _, *v in rows)
        if planted and reg == "Nordics":
            total += 50_000  # the email's stated total disagrees with the lines
        df = pd.DataFrame([[reg, n, *v, ""] for n, *v in rows] + [[reg, "Total", total, 0, 0, 0, ""]],
                          columns=["Region", "Cost line", *Q, "Reason"])
        df.to_csv(os.path.join(folder, f"{reg.replace(' ', '_')}_email.csv"), index=False)

    # Middle East - missing in the planted set
    if not planted:
        pd.DataFrame([["Middle East", n, *v] for n, *v in rows_for("Middle East")], columns=["Region", "Cost line", *Q]).to_excel(
            os.path.join(folder, "Middle_East_RF.xlsx"), index=False)

    # Greater China - an unmapped line in the planted set
    gc = rows_for("Greater China", LOCAL_GC)
    if planted:
        gc.append(["Recruitment fees", 30_000, 30_000, 0, 0])
    pd.DataFrame(gc, columns=["Cost line", *Q]).to_excel(os.path.join(folder, "Greater China RF.xlsx"), index=False)

    # ANZ - thousands in the planted set
    pd.DataFrame([[n, *v] for n, *v in rows_for("ANZ", unit=1000 if planted else 1)], columns=["Cost line", *Q]).to_excel(
        os.path.join(folder, "ANZ_reforecast.xlsx"), index=False)


write_all(SUB, planted=True)
write_all(CLEAN, planted=False)

# Oracle extracts
ap = [[f"INV{1000 + i}", f"Vendor {i % 17}", round(random.uniform(500, 90_000), 2)] for i in range(60)]
ar = [[f"AR{5000 + i}", f"Customer {i % 23}", round(random.uniform(1_000, 150_000), 2)] for i in range(80)]
fa = [[f"FA{300 + i}", random.choice(["IT", "Furniture", "Leasehold"]), round(random.uniform(2_000, 400_000), 2)] for i in range(40)]
pd.DataFrame(ap, columns=["Invoice Number", "Supplier", "Amount Remaining"]).to_excel(os.path.join(ORA, "AP_open_items.xlsx"), index=False)
pd.DataFrame(ar, columns=["Transaction", "Customer", "Amount Due Remaining"]).to_excel(os.path.join(ORA, "AR_aging.xlsx"), index=False)
with pd.ExcelWriter(os.path.join(ORA, "FA_register.xlsx")) as xw:
    pd.DataFrame([["Oracle Assets - Asset Register Report"], ["Book: CORP"]]).to_excel(xw, index=False, header=False)
    pd.DataFrame(fa, columns=["Asset Number", "Category", "Net Book Value"]).to_excel(xw, index=False, startrow=3)
ap_t, ar_t, fa_t = sum(r[2] for r in ap), sum(r[2] for r in ar), sum(r[2] for r in fa)
tb = [["1000", "Cash", 2_500_000.00], ["1200", "Trade receivables", round(ar_t, 2)],
      ["1500", "Fixed assets - cost", round(fa_t * 1.6, 2)], ["1550", "Accumulated depreciation", round(-fa_t * 0.6 + 5000, 2)],
      ["2000", "Trade payables", round(-ap_t, 2)], ["3000", "Retained earnings", -1_000_000.00]]
pd.DataFrame(tb, columns=["Account", "Description", "Ending Balance"]).to_excel(os.path.join(ORA, "GL_TB_FY26-Q3.xlsx"), index=False)
tb_tied = [row[:] for row in tb]
tb_tied[3][2] = round(-fa_t * 0.6, 2)
pd.DataFrame(tb_tied, columns=["Account", "Description", "Ending Balance"]).to_excel(os.path.join(ORA, "GL_TB_FY26-Q3_tied.xlsx"), index=False)
print("dummy data written to", OUT)
