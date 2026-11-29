#!/usr/bin/env python3
"""qrf-data-prep: prepare the quarterly reforecast data pack.

Reads the 12 regional reforecast submissions (any layout the rules in config.json can recognise),
maps regional cost lines to model lines, reconciles the Oracle AP / AR / FA sub-ledgers to the GL
trial balance, and calculates variances vs the prior-quarter forecast and the budget.
All figures are computed here, deterministically. Nothing is estimated.

Usage
  # 1. Who has submitted? (use while collecting and chasing)
  python prepare_reforecast.py status --config assets/config.json --submissions <folder or files...>

  # 2. Full data pack
  python prepare_reforecast.py run --config assets/config.json --mapping assets/cost_line_mapping.csv \
      --submissions <folder or files...> --ap AP.xlsx --ar AR.xlsx --fa FA.xlsx --gl-tb GL_TB.xlsx \
      --prior Prior_forecast.xlsx --budget Budget.xlsx --period FY26-Q3 --out <folder> [--provisional]

Exit codes: 0 = all checks PASS (warnings allowed) · 2 = at least one check FAILED · 1 = could not run.
"""
import argparse
import glob
import json
import os
import re
import sys

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    print("ERROR: pandas is required (pip install pandas openpyxl).", file=sys.stderr)
    sys.exit(1)

PASS, WARN, FAIL, INFO = "PASS", "WARN", "FAIL", "INFO"
READABLE = (".xlsx", ".xlsm", ".xls", ".csv")


class InputError(Exception):
    """A problem with an input file that the user must fix."""


# --------------------------------------------------------------------------- helpers
def norm(text):
    return re.sub(r"\s+", " ", str(text).strip().lower()) if text is not None else ""


def tokens(text):
    return [t for t in re.split(r"[^a-z0-9&]+", norm(text)) if t]


def to_number(value, where):
    """Parse '1,234', '$1,234', '(1,234)', '-', blanks. Raise InputError on text."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "").replace("$", "").replace("£", "").replace("€", "").replace(" ", "")
    if s in ("", "-", "–", "nil", "n/a", "na"):
        return 0.0
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        n = float(s)
    except ValueError:
        raise InputError(f"{where}: '{value}' is not a number")
    return -n if neg else n


def read_raw(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        return {"(csv)": pd.read_csv(path, header=None, dtype=object)}
    if ext in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(path, sheet_name=None, header=None, dtype=object)
    raise InputError(f"{os.path.basename(path)}: unsupported file type {ext} (use xlsx or csv)")


def find_header(raw, wanted_aliases, max_scan=25):
    """Return the row index whose cells contain any of wanted_aliases."""
    for i in range(min(max_scan, len(raw))):
        cells = {norm(c) for c in raw.iloc[i].tolist() if c is not None and not (isinstance(c, float) and pd.isna(c))}
        if cells & wanted_aliases:
            return i
    return None


def classify_columns(header_cells, cfg):
    """Map each column index to a canonical role: region, cost_line, reason, quarter, amount, Q1..Q4."""
    alias = {role: {norm(a) for a in names} for role, names in cfg["column_aliases"].items()}
    qalias = {q: {norm(a) for a in names} for q, names in cfg["quarter_aliases"].items()}
    roles = {}
    for idx, cell in enumerate(header_cells):
        c = norm(cell)
        if not c or c == "nan":
            continue
        hit = next((q for q, names in qalias.items() if c in names), None)
        if hit is None:
            m = re.match(r"^q(?:tr|uarter)?\s*([1-4])\b", c)
            if m:
                hit = f"Q{m.group(1)}"
        if hit:
            roles.setdefault(hit, idx)
            continue
        for role in ("cost_line", "region", "reason", "quarter", "amount"):
            if c in alias[role]:
                roles.setdefault(role, idx)
                break
    return roles


def region_from_text(text, cfg):
    toks = tokens(text)
    joined = " " + " ".join(toks) + " "
    hits = set()
    for region, aliases in cfg["regions"].items():
        for a in [region] + aliases:
            if " " + " ".join(tokens(a)) + " " in joined:
                hits.add(region)
    return hits


# --------------------------------------------------------------------------- submissions
def list_files(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += [f for f in sorted(glob.glob(os.path.join(p, "*"))) if f.lower().endswith(READABLE)]
        elif os.path.isfile(p):
            files.append(p)
        else:
            raise InputError(f"{p}: file or folder not found")
    return [f for f in files if not os.path.basename(f).startswith(("~$", "."))]


def parse_submission(path, cfg):
    """Return dict(region, rows=[{cost_line, Q1..Q4, reason}], stated_total, source, notes)."""
    name = os.path.basename(path)
    sheets = read_raw(path)
    cost_aliases = {norm(a) for a in cfg["column_aliases"]["cost_line"]}
    quarters = cfg["quarters"]
    for sheet_name, raw in sheets.items():
        if sheet_name.lower().startswith(("instruction", "readme", "lists")):
            continue
        raw = raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
        if raw.empty:
            continue
        h = find_header(raw, cost_aliases)
        if h is None:
            continue
        roles = classify_columns(raw.iloc[h].tolist(), cfg)
        data = raw.iloc[h + 1:].reset_index(drop=True)
        wide = all(q in roles for q in quarters)
        long_ = "quarter" in roles and "amount" in roles
        if not wide and not long_:
            found = [q for q in quarters if q in roles]
            raise InputError(
                f"{name} [{sheet_name}]: found the cost-line column but not all quarters "
                f"(found {found or 'none'}). Expected columns Q1-Q4, or a Quarter + Amount pair."
            )
        # region
        region_hits = set()
        if "region" in roles:
            vals = {str(v).strip() for v in data.iloc[:, roles["region"]].dropna() if str(v).strip()}
            for v in vals:
                region_hits |= region_from_text(v, cfg)
        if not region_hits:
            region_hits = region_from_text(os.path.splitext(name)[0], cfg)
        if len(region_hits) != 1:
            raise InputError(
                f"{name}: cannot tell which region this is (matched {sorted(region_hits) or 'none'}). "
                "Put the region name in the file name or a Region column."
            )
        region = region_hits.pop()
        rows, stated_total = {}, None
        for i, rec in data.iterrows():
            line = rec.iloc[roles["cost_line"]]
            if line is None or (isinstance(line, float) and pd.isna(line)) or not str(line).strip():
                continue
            line = str(line).strip()
            where = f"{name} row {h + i + 2} ('{line}')"
            if wide:
                amounts = {q: to_number(rec.iloc[roles[q]], f"{where} {q}") for q in quarters}
            else:
                qtxt = norm(rec.iloc[roles["quarter"]])
                q = next((k for k, al in cfg["quarter_aliases"].items() if qtxt in {norm(a) for a in al}), None)
                if q is None:
                    m = re.match(r"^q(?:tr|uarter)?\s*([1-4])\b", qtxt)
                    q = f"Q{m.group(1)}" if m else None
                if q is None:
                    raise InputError(f"{where}: quarter '{rec.iloc[roles['quarter']]}' not recognised")
                amounts = {k: 0.0 for k in quarters}
                amounts[q] = to_number(rec.iloc[roles["amount"]], f"{where} amount")
            if "total" in norm(line):
                stated_total = (stated_total or 0.0) + sum(amounts.values())
                continue
            reason = rec.iloc[roles["reason"]] if "reason" in roles else None
            reason = "" if reason is None or (isinstance(reason, float) and pd.isna(reason)) else str(reason).strip()
            key = norm(line)
            if key in rows:  # same line twice (long format, or repeated) -> add up
                for q in quarters:
                    rows[key][q] += amounts[q]
                rows[key]["dup"] = rows[key].get("dup", 0) + (1 if wide else 0)
                if reason and reason not in rows[key]["reason"]:
                    rows[key]["reason"] = (rows[key]["reason"] + " | " + reason).strip(" |")
            else:
                rows[key] = {"cost_line": line, **amounts, "reason": reason}
        if not rows:
            raise InputError(f"{name}: header found but no data rows under it")
        source = "email (AI-extracted)" if "email" in name.lower() else "file"
        return {"file": name, "sheet": sheet_name, "region": region, "rows": list(rows.values()),
                "stated_total": stated_total, "source": source, "layout": "wide" if wide else "long",
                "duplicates": sum(r.get("dup", 0) for r in rows.values())}
    raise InputError(f"{name}: no sheet has a cost-line column (looked for: {', '.join(sorted(cost_aliases))})")


def collect(files, cfg):
    parsed, problems = [], []
    for f in files:
        try:
            parsed.append(parse_submission(f, cfg))
        except InputError as e:
            problems.append(str(e))
    by_region = {}
    for p in parsed:
        by_region.setdefault(p["region"], []).append(p)
    status = []
    for region in cfg["regions"]:
        subs = by_region.get(region, [])
        if not subs:
            status.append({"Region": region, "Status": "MISSING", "File(s)": "", "Source": "", "Lines": 0})
        elif len(subs) > 1:
            status.append({"Region": region, "Status": "DUPLICATE", "File(s)": "; ".join(s["file"] for s in subs),
                           "Source": "; ".join(s["source"] for s in subs), "Lines": sum(len(s["rows"]) for s in subs)})
        else:
            s = subs[0]
            status.append({"Region": region, "Status": "RECEIVED", "File(s)": s["file"], "Source": s["source"],
                           "Lines": len(s["rows"])})
    return parsed, problems, pd.DataFrame(status)


# --------------------------------------------------------------------------- other inputs
def read_table(path, required_roles, alias_map, label):
    """Read a simple table (header somewhere in the first rows); return DataFrame with canonical columns."""
    if not path:
        raise InputError(f"{label}: file not supplied")
    if not os.path.isfile(path):
        raise InputError(f"{label}: {path} not found")
    sheets = read_raw(path)
    first_alias = {norm(a) for a in alias_map[required_roles[0]]}
    for sheet_name, raw in sheets.items():
        raw = raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
        h = find_header(raw, first_alias)
        if h is None:
            continue
        cols = {}
        for idx, cell in enumerate(raw.iloc[h].tolist()):
            c = norm(cell)
            for role, names in alias_map.items():
                if role not in cols and c in {norm(a) for a in names}:
                    cols[role] = idx
        missing = [r for r in required_roles if r not in cols and not (r == "balance" and {"debit", "credit"} <= set(cols))]
        if missing:
            raise InputError(f"{label} ({os.path.basename(path)}): missing column(s) {missing}. "
                             f"Accepted names: {', '.join(n for r in missing for n in alias_map[r])}")
        df = raw.iloc[h + 1:].reset_index(drop=True)
        out = pd.DataFrame({role: df.iloc[:, idx] for role, idx in cols.items()})
        return out.dropna(how="all")
    raise InputError(f"{label} ({os.path.basename(path)}): could not find a header row with "
                     f"{alias_map[required_roles[0]]}")


def read_plan(path, cfg, label):
    """Prior forecast / budget export: region, model line, Q1..Q4 -> long DataFrame."""
    alias = {"cost_line": cfg["column_aliases"]["cost_line"], "region": cfg["column_aliases"]["region"]}
    alias.update({q: cfg["quarter_aliases"][q] for q in cfg["quarters"]})
    df = read_table(path, ["cost_line", "region"] + cfg["quarters"], alias, label)
    df = df[df["cost_line"].notna() & ~df["cost_line"].astype(str).str.lower().str.contains("total")]
    recs = []
    for i, r in df.iterrows():
        hits = region_from_text(r["region"], cfg)
        if len(hits) != 1:
            raise InputError(f"{label}: region '{r['region']}' not recognised (row {i + 2})")
        fy = sum(to_number(r[q], f"{label} row {i + 2} {q}") for q in cfg["quarters"])
        recs.append({"Region": hits.pop(), "Model line": str(r["cost_line"]).strip(), "FY": fy})
    return pd.DataFrame(recs).groupby(["Region", "Model line"], as_index=False)["FY"].sum()


# --------------------------------------------------------------------------- main pack
def build(args, cfg):
    checks = []

    def check(name, status, detail, value=""):
        checks.append({"Check": name, "Status": status, "Detail": detail, "Value": value})

    quarters = cfg["quarters"]
    files = list_files(args.submissions)
    parsed, problems, status = collect(files, cfg)

    n_expected = len(cfg["regions"])
    n_received = int((status["Status"] != "MISSING").sum())
    missing = status.loc[status["Status"] == "MISSING", "Region"].tolist()
    dups = status.loc[status["Status"] == "DUPLICATE", "Region"].tolist()
    check("Completeness: regions received", PASS if not missing else (WARN if args.provisional else FAIL),
          f"{n_received}/{n_expected} received" + (f"; missing: {', '.join(missing)}" if missing else ""),
          f"{n_received}/{n_expected}")
    check("One submission per region", PASS if not dups else FAIL,
          "OK" if not dups else f"Two or more files for: {', '.join(dups)} - remove the older version and re-run")
    check("Submissions readable", PASS if not problems else FAIL,
          "All files read" if not problems else " || ".join(problems), len(problems))

    # Long table of regional data (skip duplicate regions so nothing is double counted)
    long_rows, stated = [], []
    for p in parsed:
        if p["region"] in dups:
            continue
        computed = 0.0
        for r in p["rows"]:
            for q in quarters:
                long_rows.append({"Region": p["region"], "Regional cost line": r["cost_line"], "Quarter": q,
                                  "Amount": r[q], "Reason": r["reason"], "Source file": p["file"], "Source": p["source"]})
                computed += r[q]
        if p["stated_total"] is not None:
            diff = computed - p["stated_total"]
            stated.append((p["file"], p["region"], p["stated_total"], computed, diff))
    long_df = pd.DataFrame(long_rows, columns=["Region", "Regional cost line", "Quarter", "Amount", "Reason", "Source file", "Source"])
    bad_totals = [s for s in stated if abs(s[4]) > 0.5]
    check("Stated totals agree to line detail", PASS if not bad_totals else FAIL,
          f"{len(stated)} files had a total row" if not bad_totals else
          "; ".join(f"{f} ({r}): stated {st:,.0f} vs lines {c:,.0f}, diff {d:,.0f}" for f, r, st, c, d in bad_totals),
          len(bad_totals))
    email_srcs = [p["file"] for p in parsed if p["source"].startswith("email")]
    if email_srcs:
        check("AI-extracted email submissions", WARN,
              f"{len(email_srcs)} submission(s) were typed in an email and extracted by AI: {', '.join(email_srcs)}. "
              "Compare each against the original email before approving.", len(email_srcs))
    total_dups = sum(p["duplicates"] for p in parsed)
    if total_dups:
        check("Repeated lines within a file", WARN, f"{total_dups} cost line(s) appeared twice in the same file and were added together",
              total_dups)

    # Mapping
    mp = pd.read_csv(args.mapping, dtype=str).fillna("")
    mp["k_region"] = mp["region"].str.strip()
    mp["k_line"] = mp["regional_cost_line"].map(norm)
    bad_targets = sorted(set(mp["model_line"]) - set(cfg["model_lines"]))
    check("Mapping targets are valid model lines", PASS if not bad_targets else FAIL,
          "OK" if not bad_targets else f"mapping.csv points to unknown model line(s): {bad_targets}")
    specific = {(r.k_region, r.k_line): r.model_line for r in mp.itertuples() if r.k_region != "*"}
    generic = {r.k_line: r.model_line for r in mp.itertuples() if r.k_region == "*"}

    def map_line(region, line):
        k = norm(line)
        return specific.get((region, k)) or generic.get(k)

    if not long_df.empty:
        long_df["Model line"] = [map_line(r, l) for r, l in zip(long_df["Region"], long_df["Regional cost line"])]
    else:
        long_df["Model line"] = []
    unmapped = (long_df[long_df["Model line"].isna()]
                .groupby(["Region", "Regional cost line"], as_index=False)["Amount"].sum()
                .rename(columns={"Amount": "FY amount (unmapped)"}))
    check("Unmapped cost lines", PASS if unmapped.empty else FAIL,
          "0 unmapped" if unmapped.empty else
          f"{len(unmapped)} line(s) not in mapping, {unmapped['FY amount (unmapped)'].sum():,.0f} total: " +
          "; ".join(f"{r} / {l}" for r, l in zip(unmapped["Region"], unmapped["Regional cost line"])) +
          " - add to assets/cost_line_mapping.csv (with owner approval) and re-run", len(unmapped))

    # Load table (model layout: one row per region x model line, quarters across)
    mapped = long_df[long_df["Model line"].notna()]
    load = mapped.pivot_table(index=["Region", "Model line"], columns="Quarter", values="Amount", aggfunc="sum", fill_value=0.0)
    load = load.reindex(columns=quarters, fill_value=0.0).reset_index()
    load["FY"] = load[quarters].sum(axis=1)
    order_r = {r: i for i, r in enumerate(cfg["regions"])}
    order_l = {l: i for i, l in enumerate(cfg["model_lines"])}
    load = load.sort_values(["Region", "Model line"], key=lambda s: s.map(order_r if s.name == "Region" else order_l)).reset_index(drop=True)
    total_in = float(long_df["Amount"].sum()) if not long_df.empty else 0.0
    total_out = float(load["FY"].sum()) + float(unmapped["FY amount (unmapped)"].sum() if not unmapped.empty else 0.0)
    check("Control total: lines read = load table + unmapped", PASS if abs(total_in - total_out) < 0.5 else FAIL,
          f"read {total_in:,.0f} · load {load['FY'].sum():,.0f} · unmapped {total_in - load['FY'].sum():,.0f}",
          round(total_in - total_out, 2))

    # Prior forecast & budget, variances
    prior = read_plan(args.prior, cfg, "Prior forecast")
    budget = read_plan(args.budget, cfg, "Budget")
    var = load[["Region", "Model line", "FY"]].rename(columns={"FY": "Reforecast FY"})
    var = var.merge(prior.rename(columns={"FY": "Prior forecast FY"}), on=["Region", "Model line"], how="outer")
    var = var.merge(budget.rename(columns={"FY": "Budget FY"}), on=["Region", "Model line"], how="outer").fillna(0.0)
    if missing:  # don't show a missing region as a 100% decrease
        var = var[~var["Region"].isin(missing)]
    vc = cfg["variance"]
    flags = []
    for base in ("Prior forecast", "Budget"):
        var[f"Var vs {base}"] = var["Reforecast FY"] - var[f"{base} FY"]
        var[f"Var % vs {base}"] = [(v / b) if b else None for v, b in zip(var[f"Var vs {base}"], var[f"{base} FY"])]
        big_abs = var[f"Var vs {base}"].abs() >= vc["abs_threshold"]
        big_pct = var[f"Var % vs {base}"].apply(lambda x: x is None or abs(x) >= vc["pct_threshold"])
        var[f"Flag vs {base}"] = (big_abs & big_pct) if vc.get("rule", "both") == "both" else (big_abs | big_pct)
    var = var.sort_values(["Region", "Model line"], key=lambda s: s.map(order_r if s.name == "Region" else order_l)).reset_index(drop=True)
    # recompute check
    re_sum = var["Reforecast FY"].sum() - var["Prior forecast FY"].sum()
    check("Variance recalculation", PASS if abs(re_sum - var["Var vs Prior forecast"].sum()) < 0.5 else FAIL,
          f"sum of line variances = {var['Var vs Prior forecast'].sum():,.0f}; total difference = {re_sum:,.0f}")
    new_lines = var[(var["Prior forecast FY"] == 0) & (var["Budget FY"] == 0) & (var["Reforecast FY"] != 0)]
    if not new_lines.empty:
        check("Lines with no prior forecast or budget", INFO,
              "; ".join(f"{r} / {l}" for r, l in zip(new_lines["Region"], new_lines["Model line"])), len(new_lines))
    # unit sanity: region total vs prior forecast region total
    lo, hi = cfg.get("unit_check_ratio", [300, 3000])
    rt = var.groupby("Region")[["Reforecast FY", "Prior forecast FY"]].sum()
    odd = [r for r, row in rt.iterrows() if row["Prior forecast FY"] and row["Reforecast FY"] and
           (lo <= abs(row["Prior forecast FY"] / row["Reforecast FY"]) <= hi or lo <= abs(row["Reforecast FY"] / row["Prior forecast FY"]) <= hi)]
    check("Units sanity (thousands vs whole USD)", PASS if not odd else FAIL,
          "OK" if not odd else f"Region total is ~1,000x off the prior forecast for: {', '.join(odd)} - check whether the region submitted in thousands",
          len(odd))
    flag_df = var[var["Flag vs Prior forecast"] | var["Flag vs Budget"]].copy()
    reasons = (long_df[long_df["Reason"].astype(str).str.len() > 0].groupby(["Region", "Model line"])["Reason"]
               .apply(lambda s: " | ".join(dict.fromkeys(s))).reset_index()) if not long_df.empty else pd.DataFrame(columns=["Region", "Model line", "Reason"])
    flag_df = flag_df.merge(reasons, on=["Region", "Model line"], how="left")
    flag_df["Reason"] = flag_df["Reason"].fillna("").replace("", "[REASON NEEDED - regional lead]")
    check("Variances over threshold", INFO,
          f"{len(flag_df)} region x line item(s) flagged (|var| >= {vc['abs_threshold']:,} {'and' if vc.get('rule','both')=='both' else 'or'} >= {vc['pct_threshold']:.0%})",
          len(flag_df))

    # Recon sub-ledgers to GL
    tb_alias = cfg["tb_columns"]
    tb = read_table(args.gl_tb, ["account", "balance"], tb_alias, "GL trial balance")
    tb["account"] = tb["account"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    if "balance" in tb:
        tb["bal"] = [to_number(v, f"GL TB account {a}") for a, v in zip(tb["account"], tb["balance"])]
    else:
        tb["bal"] = [to_number(d, "GL TB debit") - to_number(c, "GL TB credit") for d, c in zip(tb["debit"], tb["credit"])]
    recon_rows = []
    for ledger, path in (("AP", args.ap), ("AR", args.ar), ("FA", args.fa)):
        rc = cfg["recon"][ledger]
        sl = read_table(path, ["amount"], {"amount": rc["amount_column_aliases"]}, f"{ledger} sub-ledger")
        sl_total = sum(to_number(v, f"{ledger} sub-ledger") for v in sl["amount"])
        accts = [str(a) for a in rc["gl_accounts"]]
        gl_total = float(tb.loc[tb["account"].isin(accts), "bal"].sum()) * rc["tb_sign"]
        found = sorted(set(tb["account"]) & set(accts))
        diff = sl_total - gl_total
        ok = abs(diff) <= rc["tolerance"] and found
        recon_rows.append({"Ledger": ledger, "Sub-ledger rows": len(sl), "Sub-ledger total": sl_total,
                           "GL accounts": ", ".join(accts), "GL total (sign-adjusted)": gl_total,
                           "Difference": diff, "Tolerance": rc["tolerance"], "Result": "TIES" if ok else "BREAK"})
        if not found:
            check(f"Recon {ledger}: GL accounts present", FAIL, f"None of {accts} found in the trial balance")
        check(f"Recon {ledger} sub-ledger to GL", PASS if ok else FAIL,
              f"sub-ledger {sl_total:,.2f} vs GL {gl_total:,.2f}; difference {diff:,.2f} (tolerance {rc['tolerance']:,})",
              round(diff, 2))
    recon = pd.DataFrame(recon_rows)

    return {"checks": pd.DataFrame(checks), "status": status, "load": load, "long": long_df, "var": var,
            "flags": flag_df, "recon": recon, "unmapped": unmapped}


# --------------------------------------------------------------------------- output
def write_outputs(res, args):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    os.makedirs(args.out, exist_ok=True)
    tag = f"QRF_{args.period}" + ("_PROVISIONAL" if args.provisional else "")
    xlsx = os.path.join(args.out, f"{tag}_data_prep.xlsx")
    sheets = [("Checks", res["checks"]), ("Submission status", res["status"]), ("Load table", res["load"]),
              ("Variances", res["var"]), ("Flags", res["flags"]), ("Recon", res["recon"]),
              ("Unmapped", res["unmapped"]), ("Long data", res["long"])]
    fills = {PASS: "DCFCE7", WARN: "FEF3C7", FAIL: "FEE2E2", INFO: "E0F2FE", "MISSING": "FEE2E2",
             "DUPLICATE": "FEE2E2", "BREAK": "FEE2E2", "TIES": "DCFCE7", "RECEIVED": "DCFCE7"}
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
        for name, df in sheets:
            df.to_excel(xw, sheet_name=name, index=False)
            ws = xw.sheets[name]
            ws.freeze_panes = "A2"
            for c in ws[1]:
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="1E293B")
            for i, col in enumerate(df.columns, 1):
                width = min(60, max(10, len(str(col)) + 2, *(len(str(v)) + 2 for v in df[col].head(200)))) if len(df) else len(str(col)) + 4
                ws.column_dimensions[get_column_letter(i)].width = width
                if pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col]):
                    fmt = "0.0%" if "Var %" in str(col) else "#,##0;(#,##0)"
                    for cell in ws.iter_cols(min_col=i, max_col=i, min_row=2):
                        for c in cell:
                            c.number_format = fmt
                for cell in ws.iter_cols(min_col=i, max_col=i, min_row=2):
                    for c in cell:
                        if isinstance(c.value, str) and c.value in fills:
                            c.fill = PatternFill("solid", fgColor=fills[c.value])
                        if name == "Checks" and col == "Detail":
                            c.alignment = Alignment(wrap_text=True, vertical="top")

    ch = res["checks"]
    n_fail = int((ch["Status"] == FAIL).sum())
    n_warn = int((ch["Status"] == WARN).sum())
    overall = "FAIL" if n_fail else ("PASS with warnings" if n_warn else "PASS")
    md = [f"# Check summary - {tag}", "", f"**Overall: {overall}** ({n_fail} failed, {n_warn} warnings)", "",
          "| Check | Status | Detail |", "|---|---|---|"]
    md += [f"| {r.Check} | {r.Status} | {str(r.Detail).replace('|', '/')} |" for r in ch.itertuples()]
    md += ["", f"Regions received: {int((res['status']['Status'] != 'MISSING').sum())}/{len(res['status'])} · "
               f"Load table rows: {len(res['load'])} · Flagged variances: {len(res['flags'])}",
           "", "Figures in this pack are computed by scripts/prepare_reforecast.py from the uploaded files. "
               "The reviewer checks this summary before the variances."]
    md_path = os.path.join(args.out, f"{tag}_check_summary.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    flags_path = os.path.join(args.out, f"{tag}_flags.csv")
    fl = res["flags"].copy()
    for c in fl.columns:
        if "Var %" in c:
            fl[c] = fl[c].apply(lambda x: None if x is None or pd.isna(x) else round(x, 4))
        elif pd.api.types.is_float_dtype(fl[c]):
            fl[c] = fl[c].round(0)
    fl.to_csv(flags_path, index=False)
    return [xlsx, md_path, flags_path], overall, n_fail


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["status", "run"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--mapping")
    ap.add_argument("--submissions", nargs="+", required=True)
    ap.add_argument("--ap"); ap.add_argument("--ar"); ap.add_argument("--fa"); ap.add_argument("--gl-tb", dest="gl_tb")
    ap.add_argument("--prior"); ap.add_argument("--budget")
    ap.add_argument("--period", default="period")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--provisional", action="store_true", help="allow missing regions (output marked PROVISIONAL)")
    args = ap.parse_args()
    try:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)
        files = list_files(args.submissions)
        if args.mode == "status":
            _, problems, status = collect(files, cfg)
            print(status.to_string(index=False))
            for p in problems:
                print(f"PROBLEM: {p}")
            missing = status.loc[status["Status"] == "MISSING", "Region"].tolist()
            print(f"\n{int((status['Status'] == 'RECEIVED').sum())}/{len(status)} received and readable. "
                  f"Missing: {', '.join(missing) or 'none'}")
            sys.exit(0)
        need = {"--mapping": args.mapping, "--ap": args.ap, "--ar": args.ar, "--fa": args.fa,
                "--gl-tb": args.gl_tb, "--prior": args.prior, "--budget": args.budget}
        absent = [k for k, v in need.items() if not v]
        if absent:
            raise InputError(f"run mode needs {', '.join(absent)}")
        res = build(args, cfg)
        paths, overall, n_fail = write_outputs(res, args)
    except InputError as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        sys.exit(1)
    print(res["checks"].to_string(index=False, max_colwidth=110))
    print(f"\nOverall: {overall}")
    print("Wrote:\n  " + "\n  ".join(paths))
    sys.exit(2 if n_fail else 0)


if __name__ == "__main__":
    main()
