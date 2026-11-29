#!/usr/bin/env python3
"""Reconcile an automation's output against the user's original (manually prepared) output.

This is the acceptance test for every child skill: run the new skill on last period's real inputs and prove it
reproduces last period's real output. Row-level and total-level differences are reported so you can find the
cause (a mapping gap, a manual adjustment nobody mentioned, a rounding rule, a step the narration missed).

Usage:
  python reconcile_outputs.py --original "Pack_Oct.xlsx:Summary" --new "out/BvA_Oct.xlsx:Data" \
      [--keys "Entity,Account"] [--values "Actual,Budget"] [--header-row 1] [--tolerance 0.5] [--out recon/]

  FILE[:SHEET] - sheet name optional (first sheet by default); CSV works too.
  --keys/--values default to: shared text columns as keys, shared numeric columns as values.
  --header-row is 1-based and may be given per side as "3,1" (original,new).

Exit code: 0 = reconciles within tolerance, 2 = differences found, 1 = error.
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True

try:
    import pandas as pd
except ImportError:
    print("ERROR: pandas is required (pip install pandas openpyxl)")
    sys.exit(1)


def read(spec, header_row):
    path, _, sheet = spec.partition(":") if not os.path.exists(spec) else (spec, "", "")
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    hdr = max(0, header_row - 1)
    if path.lower().endswith((".csv", ".tsv", ".txt")):
        df = pd.read_csv(path, sep=None, engine="python", header=hdr)
    else:
        df = pd.read_excel(path, sheet_name=sheet or 0, header=hdr)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    return df, f"{os.path.basename(path)}{(':' + sheet) if sheet else ''}"


def norm_key(s):
    return s.astype(str).str.strip().str.lower().str.replace(r"\s+", " ", regex=True)


def to_num(s):
    if s.dtype.kind in "if":
        return s.astype(float)
    t = s.astype(str).str.strip().str.replace(",", "", regex=False)
    t = t.str.replace(r"^\((.*)\)$", r"-\1", regex=True)  # (1,234) -> -1234
    return pd.to_numeric(t, errors="coerce")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--original", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--keys")
    ap.add_argument("--values")
    ap.add_argument("--header-row", default="1")
    ap.add_argument("--tolerance", type=float, default=0.5, help="absolute difference allowed per value (default 0.5)")
    ap.add_argument("--out", default="recon")
    args = ap.parse_args()

    hr = [int(x) for x in args.header_row.split(",")]
    hr_o, hr_n = (hr[0], hr[-1])
    try:
        o, o_name = read(args.original, hr_o)
        n, n_name = read(args.new, hr_n)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    lower_o = {c.lower(): c for c in o.columns}
    lower_n = {c.lower(): c for c in n.columns}
    shared = [c for c in lower_o if c in lower_n]
    if args.keys:
        keys = [k.strip().lower() for k in args.keys.split(",")]
    else:
        keys = [c for c in shared if to_num(o[lower_o[c]]).notna().mean() < 0.5]
    if args.values:
        vals = [v.strip().lower() for v in args.values.split(",")]
    else:
        vals = [c for c in shared if c not in keys and to_num(o[lower_o[c]]).notna().mean() >= 0.8]
    missing = [c for c in keys + vals if c not in lower_o or c not in lower_n]
    if missing or not keys or not vals:
        print(f"ERROR: could not line up the two tables. Shared columns: {shared}. Missing: {missing}. "
              "Pass --keys and --values explicitly (and --header-row if headers are not on row 1).")
        sys.exit(1)

    def prep(df, lower):
        d = pd.DataFrame({k: norm_key(df[lower[k]]) for k in keys})
        for v in vals:
            d[v] = to_num(df[lower[v]]).fillna(0.0)
        # drop subtotal/total rows so they don't double count
        mask = ~d[keys].apply(lambda r: r.str.contains(r"^(?:grand )?total\b", regex=True)).any(axis=1)
        return d[mask].groupby(keys, as_index=False)[vals].sum()

    a, b = prep(o, lower_o), prep(n, lower_n)
    m = a.merge(b, on=keys, how="outer", suffixes=("_original", "_new"), indicator=True)
    for v in vals:
        m[f"{v}_original"] = m[f"{v}_original"].fillna(0.0)
        m[f"{v}_new"] = m[f"{v}_new"].fillna(0.0)
        m[f"{v}_diff"] = m[f"{v}_new"] - m[f"{v}_original"]
    m["status"] = m["_merge"].astype(str).map({"both": "in both", "left_only": "only in original", "right_only": "only in new"})
    diff_mask = (m[[f"{v}_diff" for v in vals]].abs() > args.tolerance).any(axis=1)
    m.loc[(m["status"] == "in both") & diff_mask, "status"] = "value differs"
    m.loc[(m["status"] == "in both") & ~diff_mask, "status"] = "match"
    m = m.drop(columns="_merge")

    counts = m["status"].value_counts().to_dict()
    ok = counts.get("match", 0) == len(m)
    lines = [f"# Reconciliation: {n_name} vs original {o_name}", "",
             f"Keys: {', '.join(keys)} · values: {', '.join(vals)} · tolerance ±{args.tolerance}", "",
             f"**Result: {'RECONCILES' if ok else 'DIFFERENCES FOUND'}** - "
             + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())), "", "## Totals", "| Value | Original | New | Difference |", "|---|---:|---:|---:|"]
    for v in vals:
        to_, tn = m[f"{v}_original"].sum(), m[f"{v}_new"].sum()
        lines.append(f"| {v} | {to_:,.2f} | {tn:,.2f} | {tn - to_:,.2f} |")
    bad = m[m["status"] != "match"].copy()
    if len(bad):
        bad["_abs"] = bad[[f"{v}_diff" for v in vals]].abs().max(axis=1)
        bad = bad.sort_values("_abs", ascending=False).drop(columns="_abs")
        lines += ["", "## Largest differences (top 25)", "| " + " | ".join(keys + ["status"] + [f"{v} diff" for v in vals]) + " |",
                  "|" + "---|" * (len(keys) + 1 + len(vals))]
        for _, r in bad.head(25).iterrows():
            lines.append("| " + " | ".join([str(r[k]) for k in keys] + [r["status"]] + [f"{r[f'{v}_diff']:,.2f}" for v in vals]) + " |")
        lines += ["", "## How to read this",
                  "- *only in original*: the automation is missing these rows - an input, mapping or filter gap.",
                  "- *only in new*: the original excluded these - an unmentioned manual exclusion or a different scope.",
                  "- *value differs*: a manual adjustment, rounding rule, FX or timing difference. Ask the user; if it's a "
                  "legitimate recurring adjustment it is a process step - add it to the model and the skill."]
    os.makedirs(args.out, exist_ok=True)
    md = "\n".join(lines) + "\n"
    with open(os.path.join(args.out, "reconciliation.md"), "w", encoding="utf-8") as f:
        f.write(md)
    with pd.ExcelWriter(os.path.join(args.out, "reconciliation.xlsx")) as xw:
        m.sort_values("status").to_excel(xw, sheet_name="Detail", index=False)
    print(md)
    print(f"Wrote {args.out}/reconciliation.md and reconciliation.xlsx")
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
