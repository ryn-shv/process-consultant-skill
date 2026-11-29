#!/usr/bin/env python3
"""Validate a child skill folder and zip it for upload to ChatGPT Skills.

Checks: SKILL.md exists; YAML frontmatter has `name` (lowercase-hyphenated, <=64 chars, matches folder)
and `description` (<=1024 chars); referenced scripts/assets exist; no obvious secrets.

Usage:
  python package_skill.py path/to/skill-folder --out outputs/
"""
import argparse
import os
import sys as _sys

_sys.dont_write_bytecode = True
import re
import sys
import zipfile

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SECRET_RE = re.compile(r"(password\s*[:=]|api[_-]?key\s*[:=]|secret\s*[:=]|BEGIN (RSA|PRIVATE) KEY)", re.IGNORECASE)
SKIP = {"__pycache__", ".DS_Store", ".git", ".ipynb_checkpoints"}


def parse_frontmatter(text):
    """Minimal YAML frontmatter reader for top-level `key: value` pairs, incl. folded/literal blocks (> or |).
    Returns (fields, warnings)."""
    warns = []
    if not text.startswith("---"):
        return None, warns
    end = text.find("\n---", 3)
    if end == -1:
        return None, warns
    lines = text[3:end].strip("\n").splitlines()
    fm, i = {}, 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.startswith((" ", "\t")) or ":" not in line:
            i += 1
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if v in (">", "|", ">-", "|-", ">+", "|+"):
            block = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            fm[k] = " ".join(b for b in block if b) if v.startswith(">") else "\n".join(block).strip()
            continue
        if v[:1] in ("'", '"') and v[-1:] == v[:1] and len(v) >= 2:
            v = v[1:-1]
        elif " #" in v:
            warns.append(f"`{k}` contains ' #' - YAML treats the rest as a comment, so ChatGPT would see only "
                         f"'{v.split(' #', 1)[0]}'. Quote the value or remove the '#'.")
            v = v.split(" #", 1)[0].strip()
        fm[k] = v
        i += 1
    return fm, warns


TEMPLATE_TOKENS = ["<process>-<capability>", "<Skill title>", "<What it does", "<role>", "<process name>",
                   "<2–4 sentences", "<GL actuals extract>", "<date>", "<script>", "<convention>",
                   "<Transform / consolidate / map>", "<AI step, if any"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()

    d = os.path.abspath(args.skill_dir.rstrip("/"))
    errors, warnings = [], []
    skill_md = os.path.join(d, "SKILL.md")
    if not os.path.isfile(skill_md):
        print(f"ERROR: {skill_md} not found")
        sys.exit(1)
    text = open(skill_md, encoding="utf-8").read()
    fm, fm_warns = parse_frontmatter(text)
    warnings += fm_warns
    if fm is None:
        errors.append("SKILL.md must start with YAML frontmatter between --- lines.")
        fm = {}
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not name:
        errors.append("Frontmatter is missing `name`.")
    elif not NAME_RE.match(name) or len(name) > 64:
        hint = " (still the template placeholder - give the skill a real name)" if "<" in name else ""
        errors.append(f"`name` '{name}' must be lowercase letters/digits/hyphens, max 64 chars{hint}.")
    elif name != os.path.basename(d):
        warnings.append(f"Folder name '{os.path.basename(d)}' differs from skill name '{name}' - renaming the zip root to match.")
    if not desc:
        errors.append("Frontmatter is missing `description`.")
    elif len(desc) > 1024:
        errors.append(f"`description` is {len(desc)} chars; max 1024.")
    for ln, line in enumerate(text.splitlines(), 1):
        for tok in TEMPLATE_TOKENS:
            if tok in line:
                warnings.append(f"SKILL.md line {ln} still contains template text '{tok}' - fill it in.")
                break

    for ref in set(re.findall(r"`((?:scripts|assets|references)/[^`\s]+)`", text)):
        if "<" in ref or "*" in ref:
            continue
        if not os.path.exists(os.path.join(d, ref)):
            warnings.append(f"SKILL.md mentions `{ref}` but it isn't in the folder.")

    files = []
    for root, dirs, fnames in os.walk(d):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for fn in fnames:
            if fn in SKIP or fn.endswith(".pyc"):
                continue
            full = os.path.join(root, fn)
            files.append(full)
            if fn.endswith((".md", ".py", ".json", ".txt", ".yaml", ".yml", ".csv")):
                try:
                    if SECRET_RE.search(open(full, encoding="utf-8", errors="ignore").read()):
                        warnings.append(f"Possible credential in {os.path.relpath(full, d)} - remove before sharing.")
                except OSError:
                    pass

    for full in files:
        if full.endswith(".py"):
            try:
                compile(open(full, encoding="utf-8").read(), full, "exec")  # syntax check only; nothing is written
            except SyntaxError as e:
                errors.append(f"{os.path.relpath(full, d)} has a syntax error on line {e.lineno}: {e.msg}")
        if os.path.getsize(full) > 10 * 1024 * 1024:
            warnings.append(f"{os.path.relpath(full, d)} is over 10 MB - keep large data out of the skill.")
    if not os.path.isdir(os.path.join(d, "tests")) and os.path.isdir(os.path.join(d, "scripts")):
        warnings.append("No tests/ folder - include the dummy-data generator and expected results so the owner can re-test after rule changes.")

    for w in warnings:
        print(f"WARNING: {w}")
    if errors:
        for e in errors:
            print(f"ERROR: {e}")
        sys.exit(1)

    os.makedirs(args.out, exist_ok=True)
    root_name = name or os.path.basename(d)
    zip_path = os.path.join(os.path.abspath(args.out), f"{root_name}.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for full in sorted(files):
            z.write(full, os.path.join(root_name, os.path.relpath(full, d)))
    print(f"OK: packaged {len(files)} files -> {zip_path}")
    print("Install: ChatGPT > Skills > Create > Upload (menu names may vary), then share with named people/groups.")


if __name__ == "__main__":
    main()
