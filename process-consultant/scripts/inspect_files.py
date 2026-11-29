#!/usr/bin/env python3
"""Inspect the user's real working files (inputs, models, outputs, emails) and report what they reveal about the process.

People describe the process they think they run; their files show the one they actually run. This script profiles
STRUCTURE, not data: sheets, hidden tabs, formulas and lookups, cross-sheet and external links, hard-coded overrides
in formula columns, pivots, macros, Power Query/data connections, slide charts vs pasted pictures, email attachments.
It then lists "process signals" for you to reconcile against the narrated steps.

By default no cell values are output except column headers. Use --samples N to include N sample rows per table
(only if the user has agreed and the data policy allows it).

Usage:
  python inspect_files.py <file-or-folder> [...] --out outputs/ [--samples 0]
Outputs: file_evidence.md (read this) and file_evidence.json (structured, for the model's `files`/`evidence` fields)
"""
import argparse
import csv
import email
import email.policy
import json
import os
import re
import sys
import zipfile
from collections import Counter

sys.dont_write_bytecode = True

FUNC_RE = re.compile(r"\b([A-Z][A-Z0-9\.]{1,20})\(")
SHEETREF_RE = re.compile(r"(?:'([^']+)'|\b([A-Za-z_][A-Za-z0-9_\.]*))!\$?(?:[A-Z]{1,3}\$?(?:\d|:)|\d+:)")
EXTERNAL_RE = re.compile(r"\[\d+\]|\[[^\]]+\.(?:xls[xmb]?|csv)\]|[A-Za-z]:\\|\\\\[A-Za-z0-9]|https?://", re.IGNORECASE)
LOOKUPS = {"VLOOKUP", "HLOOKUP", "XLOOKUP", "INDEX", "MATCH", "XMATCH", "LOOKUP"}
AGGS = {"SUMIFS", "SUMIF", "COUNTIFS", "COUNTIF", "AVERAGEIFS", "SUMPRODUCT", "GETPIVOTDATA"}
VOLATILE = {"INDIRECT", "OFFSET"}
MAX_CELLS = 400_000  # per sheet, to keep large files quick


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def col_letter(i):
    s = ""
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


# ----------------------------------------------------------------------------- Excel
def inspect_excel(path, samples):
    from openpyxl import load_workbook

    info = {"type": "excel", "sheets": [], "signals": []}
    sig = info["signals"]
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        info["has_macros"] = any(n.endswith("vbaProject.bin") for n in names)
        info["has_power_query"] = any("DataMashup" in z.read(n)[:200000].decode("utf-8", "ignore") for n in names if n.startswith("customXml/") and n.endswith(".xml"))
        conns = []
        if "xl/connections.xml" in names:
            x = z.read("xl/connections.xml").decode("utf-8", "ignore")
            conns = re.findall(r'<connection [^>]*name="([^"]+)"', x)
        info["data_connections"] = conns
        info["external_link_parts"] = len([n for n in names if n.startswith("xl/externalLinks/externalLink")])
    if info["has_macros"]:
        sig.append("Contains VBA macros - part of the process is already automated; find out what the macros do before redesigning.")
    if info["has_power_query"]:
        sig.append("Contains Power Query - some data preparation is already automated (refresh step?).")
    if conns:
        sig.append(f"Data connections: {', '.join(conns[:5])} - data is pulled from a database/system, not pasted.")

    big = os.path.getsize(path) > 40 * 1024 * 1024
    wb = load_workbook(path, data_only=False, read_only=big, keep_links=True)
    try:
        ext = [getattr(getattr(l, "file_link", None), "Target", None) for l in getattr(wb, "_external_links", [])]
        ext = [e for e in ext if e]
    except Exception:
        ext = []
    info["external_links"] = ext
    if ext or info["external_link_parts"]:
        sig.append(f"Links to {max(len(ext), info['external_link_parts'])} other workbook(s){': ' + ', '.join(os.path.basename(e) for e in ext[:4]) if ext else ''} - "
                   "values flow in from other files (is the source refreshed/opened manually each cycle?).")
    try:
        info["defined_names"] = len(list(wb.defined_names.keys())) if hasattr(wb.defined_names, "keys") else len(wb.defined_names.definedName)
    except Exception:
        info["defined_names"] = None

    sheet_names = wb.sheetnames
    referenced_by = Counter()
    for ws in wb.worksheets:
        sh = {"name": ws.title, "state": getattr(ws, "sheet_state", "visible")}
        try:
            sh["rows"], sh["cols"] = ws.max_row, ws.max_column
        except Exception:
            sh["rows"] = sh["cols"] = None
        funcs, refs = Counter(), Counter()
        n_form = n_num = n_text = scanned = 0
        ext_formulas = 0
        col_stats = {}  # col -> [formulas, numeric constants, list of constant coords]
        header, header_row = None, None
        rows_iter = ws.iter_rows()
        first_rows = []
        for row in rows_iter:
            if len(first_rows) < 15:
                first_rows.append(row)
            for c in row:
                v = c.value
                if v is None:
                    continue
                scanned += 1
                col = getattr(c, "column", None)
                cs = col_stats.setdefault(col, [0, 0, []]) if col else None
                if isinstance(v, str) and v.startswith("="):
                    n_form += 1
                    funcs.update(FUNC_RE.findall(v.upper()))
                    for a, b in SHEETREF_RE.findall(v):
                        nm = a or b
                        if nm and nm != ws.title:
                            refs[nm] += 1
                    if EXTERNAL_RE.search(v):
                        ext_formulas += 1
                    if cs:
                        cs[0] += 1
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    n_num += 1
                    if cs:
                        cs[1] += 1
                        if len(cs[2]) < 5:
                            cs[2].append(getattr(c, "coordinate", "?"))
                else:
                    n_text += 1
            if scanned > MAX_CELLS:
                sh["truncated"] = True
                break
        # header guess: first of the first 15 rows where >=60% of non-empty cells are text and >=2 cells
        for r in first_rows:
            vals = [c.value for c in r if c.value is not None]
            if len(vals) >= 2 and sum(isinstance(v, str) and not v.startswith("=") for v in vals) / len(vals) >= 0.6:
                header = [str(v)[:40] for v in vals][:40]
                header_row = getattr(r[0], "row", None)
                break
        sh.update({"formulas": n_form, "numbers": n_num, "text_cells": n_text, "header_row": header_row, "columns": header,
                   "functions": dict(funcs.most_common(12)), "refers_to_sheets": dict(refs.most_common(8)),
                   "external_formulas": ext_formulas})
        for nm, k in refs.items():
            referenced_by[nm] += k
        # hard-coded values inside formula columns = manual overrides
        overrides = []
        for col, (f, nconst, coords) in col_stats.items():
            if f >= 5 and nconst and f / (f + nconst) >= 0.7 and nconst <= max(3, 0.15 * f):
                overrides.append({"column": col_letter(col), "formulas": f, "hardcoded": nconst, "examples": coords})
        sh["overrides"] = overrides
        if not big:
            try:
                sh["pivot_tables"] = len(getattr(ws, "_pivots", []))
                sh["charts"] = len(getattr(ws, "_charts", []))
                sh["data_validations"] = len(ws.data_validations.dataValidation) if ws.data_validations else 0
                sh["tables"] = list(ws.tables.keys()) if hasattr(ws, "tables") else []
                sh["merged_ranges"] = len(ws.merged_cells.ranges)
                sh["comments"] = sum(1 for row in ws.iter_rows() for c in row if c.comment)
            except Exception:
                pass
        if samples and header_row:
            sh["sample_rows"] = [[c.value if not (isinstance(c.value, str) and c.value.startswith("=")) else "(formula)" for c in r][:20]
                                 for r in ws.iter_rows(min_row=header_row + 1, max_row=header_row + samples)]
        info["sheets"].append(sh)

        # sheet-level signals
        if sh["state"] != "visible":
            sig.append(f"Sheet '{ws.title}' is {sh['state']} - legacy logic or a step nobody mentioned?")
        lk = sum(v for k, v in funcs.items() if k in LOOKUPS)
        if lk >= 5:
            tgt = ", ".join(f"'{k}'" for k in list(refs)[:3])
            sig.append(f"'{ws.title}': {lk} lookup formulas{(' into ' + tgt) if tgt else ''} - a mapping/matching step exists (is the mapping table maintained, and by whom?).")
        ag = sum(v for k, v in funcs.items() if k in AGGS)
        if ag >= 10:
            sig.append(f"'{ws.title}': {ag} SUMIFS/COUNTIFS-type formulas - aggregation/reporting logic (rules a script could reproduce).")
        if any(k in VOLATILE for k in funcs):
            sig.append(f"'{ws.title}': uses INDIRECT/OFFSET - fragile references; layout changes can silently break it.")
        if ext_formulas:
            sig.append(f"'{ws.title}': {ext_formulas} formulas reference other files/paths.")
        for o in overrides[:3]:
            sig.append(f"'{ws.title}' column {o['column']}: {o['hardcoded']} typed-in number(s) among {o['formulas']} formulas "
                       f"(e.g. {', '.join(o['examples'][:3])}) - manual overrides/adjustments; who makes them and why?")
        if sh.get("pivot_tables"):
            sig.append(f"'{ws.title}': {sh['pivot_tables']} pivot table(s) - refreshed manually each cycle?")
        if (sh.get("rows") or 0) > 1000 and n_form == 0 and n_num > 1000:
            sig.append(f"'{ws.title}': {sh['rows']:,} rows of pasted values, no formulas - a data dump/extract pasted in each cycle.")
    for s in info["sheets"]:
        s["referenced_by_other_sheets"] = referenced_by.get(s["name"], 0)
        if s["referenced_by_other_sheets"] >= 20 and (s.get("formulas") or 0) == 0:
            sig.append(f"Sheet '{s['name']}' is input/reference data used by {s['referenced_by_other_sheets']} formulas elsewhere (mapping, rates or raw data tab).")
    return info


# ----------------------------------------------------------------------------- CSV
def inspect_csv(path, samples):
    info = {"type": "csv", "signals": []}
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        head = f.read(65536)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(head, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        rdr = csv.reader(f, dialect)
        rows = list(rdr)
    if not rows:
        info["rows"] = 0
        return info
    header, body = rows[0], rows[1:]
    info.update({"delimiter": dialect.delimiter, "rows": len(body), "columns": header[:60]})
    num_cols, date_cols, empty = [], [], Counter()
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}|^\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}$")
    for i, h in enumerate(header[:60]):
        vals = [r[i].strip() for r in body[:5000] if i < len(r)]
        nonempty = [v for v in vals if v]
        empty[h] = len(vals) - len(nonempty)
        if nonempty and sum(bool(re.match(r"^\(?-?[\d,]+(\.\d+)?\)?$", v)) for v in nonempty) / len(nonempty) > 0.9:
            num_cols.append(h)
        elif nonempty and sum(bool(date_re.match(v)) for v in nonempty) / len(nonempty) > 0.9:
            date_cols.append(h)
    info.update({"numeric_columns": num_cols, "date_columns": date_cols,
                 "mostly_empty_columns": [h for h, n in empty.items() if body and n / min(len(body), 5000) > 0.9]})
    dup = len(body) - len({tuple(r) for r in body})
    if dup:
        info["signals"].append(f"{dup} duplicate row(s) - is de-duplication a manual step?")
    if any(re.match(r"^\(\d", r[i]) for r in body[:2000] for i in range(min(len(r), 60)) if r[i]):
        info["signals"].append("Negative numbers in brackets e.g. (1,234) - text-formatted numbers need cleaning before use.")
    if samples:
        info["sample_rows"] = body[:samples]
    return info


# ----------------------------------------------------------------------------- PowerPoint / Word / PDF / email
def inspect_pptx(path, samples):
    info = {"type": "powerpoint", "signals": []}
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError:
        with zipfile.ZipFile(path) as z:
            info["slides"] = len([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)])
        info["signals"].append("python-pptx not available - only the slide count was read.")
        return info
    prs = Presentation(path)
    slides = []
    pics_only = 0
    for i, s in enumerate(prs.slides, 1):
        title = s.shapes.title.text.strip() if s.shapes.title is not None and s.shapes.title.has_text_frame else ""
        charts = sum(1 for sh in s.shapes if getattr(sh, "has_chart", False) and sh.has_chart)
        tables = sum(1 for sh in s.shapes if getattr(sh, "has_table", False) and sh.has_table)
        pics = sum(1 for sh in s.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE)
        ole = sum(1 for sh in s.shapes if sh.shape_type in (MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT, MSO_SHAPE_TYPE.LINKED_OLE_OBJECT))
        nums = sum(len(re.findall(r"\d[\d,\.]*\s?(?:%|m|k|bn)?", sh.text_frame.text)) for sh in s.shapes if sh.has_text_frame)
        slides.append({"n": i, "title": title[:80], "charts": charts, "tables": tables, "pictures": pics, "linked_or_embedded_objects": ole, "numbers_in_text": nums})
        if pics and not charts and not tables:
            pics_only += 1
    info.update({"slides": len(slides), "slide_detail": slides, "layouts": len(prs.slide_layouts)})
    if pics_only:
        info["signals"].append(f"{pics_only} slide(s) have pictures but no native charts/tables - charts/tables are probably pasted as images (manual copy-paste each cycle).")
    if any(s["linked_or_embedded_objects"] for s in slides):
        info["signals"].append("Linked/embedded Excel objects present - some slides refresh from Excel (partly automated already).")
    tot_nums = sum(s["numbers_in_text"] for s in slides)
    if tot_nums > 30:
        info["signals"].append(f"About {tot_nums} numbers typed in slide text - commentary numbers must tie to the data (an automated check is valuable).")
    return info


def inspect_docx(path, samples):
    info = {"type": "word", "signals": []}
    try:
        import docx  # python-docx
    except ImportError:
        info["signals"].append("python-docx not available - not inspected.")
        return info
    d = docx.Document(path)
    heads = [p.text.strip()[:80] for p in d.paragraphs if p.style is not None and p.style.name.lower().startswith("heading") and p.text.strip()]
    words = sum(len(p.text.split()) for p in d.paragraphs)
    info.update({"headings": heads[:40], "tables": len(d.tables), "words": words})
    if heads and any(re.search(r"step|procedure|process|checklist", h, re.I) for h in heads):
        info["signals"].append("Looks like an SOP/checklist - compare its steps with the narration (SOPs often describe the intended, not actual, process).")
    return info


def inspect_pdf(path, samples):
    info = {"type": "pdf", "signals": []}
    try:
        from pypdf import PdfReader
    except ImportError:
        info["signals"].append("pypdf not available - not inspected.")
        return info
    r = PdfReader(path)
    text = "".join((p.extract_text() or "") for p in r.pages[:5])
    info.update({"pages": len(r.pages), "has_text_layer": bool(text.strip())})
    if not text.strip():
        info["signals"].append("Scanned PDF (no text layer) - data is being re-keyed from images; OCR/AI extraction candidate.")
    elif re.search(r"invoice|statement|remittance", text, re.I):
        info["signals"].append("Looks like invoices/statements - extraction into a table is an AI-extraction candidate (with total checks).")
    return info


def inspect_eml(path, samples):
    info = {"type": "email", "signals": []}
    with open(path, "rb") as f:
        msg = email.message_from_binary_file(f, policy=email.policy.default)
    atts = [p.get_filename() for p in msg.iter_attachments() if p.get_filename()]
    body = msg.get_body(preferencelist=("plain", "html"))
    text = body.get_content() if body else ""
    info.update({"subject": (msg["subject"] or "")[:120], "from_domain": (msg["from"] or "").split("@")[-1].strip(">")[:60],
                 "recipients": len((msg.get_all("to") or []) + (msg.get_all("cc") or [])), "date": msg["date"], "attachments": atts})
    if not atts and len(re.findall(r"\d[\d,]{3,}", text)) >= 5:
        info["signals"].append("Numbers typed in the email body with no attachment - data arrives unstructured (AI extraction + total check, or a standard template).")
    if atts:
        info["signals"].append(f"Attachments: {', '.join(atts[:5])} - inputs arrive by email (connector or Power Automate can collect them).")
    return info


HANDLERS = {".xlsx": inspect_excel, ".xlsm": inspect_excel, ".xltx": inspect_excel, ".xltm": inspect_excel,
            ".csv": inspect_csv, ".tsv": inspect_csv, ".txt": inspect_csv, ".pptx": inspect_pptx, ".potx": inspect_pptx,
            ".docx": inspect_docx, ".pdf": inspect_pdf, ".eml": inspect_eml}


def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    if not f.startswith((".", "~$")):
                        out.append(os.path.join(root, f))
        elif os.path.exists(p):
            out.append(p)
        else:
            print(f"WARNING: {p} not found", file=sys.stderr)
    return out


def to_markdown(results):
    L = ["# File evidence", "",
         "What the user's files show about how the process really runs. Reconcile every signal with the narrated steps: "
         "confirm steps, correct times/volumes, and ask about anything unexplained.", ""]
    all_sig = [(r["file"], s) for r in results for s in r.get("signals", [])]
    L.append("## Process signals (reconcile these with the map)")
    L += [f"- **{os.path.basename(f)}**: {s}" for f, s in all_sig] or ["- none found"]
    L.append("\n## File inventory")
    L.append("| File | Type | Size | Summary |")
    L.append("|---|---|---|---|")
    for r in results:
        t = r.get("type", "?")
        if t == "excel":
            vis = [s for s in r["sheets"] if s["state"] == "visible"]
            summ = f"{len(r['sheets'])} sheets ({len(r['sheets']) - len(vis)} hidden), {sum(s.get('formulas') or 0 for s in r['sheets']):,} formulas"
        elif t == "csv":
            summ = f"{r.get('rows', 0):,} rows × {len(r.get('columns', []))} cols"
        elif t == "powerpoint":
            summ = f"{r.get('slides', '?')} slides"
        elif t == "email":
            summ = f"\"{r.get('subject', '')}\" · {len(r.get('attachments', []))} attachment(s)"
        elif t == "pdf":
            summ = f"{r.get('pages', '?')} pages"
        elif t == "word":
            summ = f"{r.get('words', 0):,} words, {r.get('tables', 0)} tables"
        else:
            summ = r.get("error", "not inspected")
        L.append(f"| {os.path.basename(r['file'])} | {t} | {r['size']} | {summ} |")
    for r in results:
        if r.get("type") != "excel":
            continue
        L.append(f"\n### {os.path.basename(r['file'])}")
        for s in r["sheets"]:
            fn = ", ".join(f"{k}×{v}" for k, v in list(s.get("functions", {}).items())[:6])
            cols = ", ".join((s.get("columns") or [])[:12])
            L.append(f"- **{s['name']}** ({s['state']}; {s.get('rows')}×{s.get('cols')}; {s.get('formulas', 0):,} formulas"
                     + (f"; uses {fn}" if fn else "") + (f"; reads from {', '.join(s.get('refers_to_sheets', {}))}" if s.get("refers_to_sheets") else "")
                     + ")" + (f"\n  - columns: {cols}" if cols else ""))
    for r in results:
        if r.get("type") == "csv":
            L.append(f"\n### {os.path.basename(r['file'])}\n- columns: {', '.join(r.get('columns', [])[:20])}"
                     f"\n- numeric: {', '.join(r.get('numeric_columns', [])[:10]) or '—'} · dates: {', '.join(r.get('date_columns', [])) or '—'}")
        if r.get("type") == "powerpoint" and r.get("slide_detail"):
            L.append(f"\n### {os.path.basename(r['file'])}")
            for s in r["slide_detail"]:
                L.append(f"- {s['n']}. {s['title'] or '(no title)'} - charts {s['charts']}, tables {s['tables']}, pictures {s['pictures']}")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--samples", type=int, default=0, help="sample rows per table to include (default 0 = structure only)")
    args = ap.parse_args()
    results = []
    for path in collect(args.paths):
        ext = os.path.splitext(path)[1].lower()
        r = {"file": path, "size": human(os.path.getsize(path))}
        h = HANDLERS.get(ext)
        if not h:
            r.update({"type": ext.lstrip(".") or "unknown", "signals": [], "error": "type not inspected (.msg: ask the user to save as .eml or forward)"})
        else:
            try:
                r.update(h(path, args.samples))
            except Exception as e:  # keep going - one bad file shouldn't stop the review
                r.update({"type": ext.lstrip("."), "signals": [], "error": f"could not read: {type(e).__name__}: {e}"})
        results.append(r)
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "file_evidence.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)
    md = to_markdown(results)
    with open(os.path.join(args.out, "file_evidence.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
    print(f"Wrote {os.path.join(args.out, 'file_evidence.md')} and file_evidence.json")


if __name__ == "__main__":
    main()
