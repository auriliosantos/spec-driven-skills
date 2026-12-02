---
name: pii-safe-analysis
description: Write statistical analysis scripts for a CSV or XLSX holding personal data (PII) that the agent can never read. The user runs them on a separate data account and releases only checked results.
---

# PII-safe analysis (air-gapped)

Help the user analyze a CSV or XLSX that holds personal data, such as patient records or employee lists, **without any PII ever reaching you**.

The data lives on a separate Windows account (the **data account**) that your account cannot read. You write the analysis script. The user reviews it, runs it on the data account, checks the results and copies the approved ones back to you.

**You never touch the data, and you never try to.** The user is the only path between the data and you. Setup is in [SETUP-WINDOWS.md](SETUP-WINDOWS.md).

## Folders

| Where | Path | Who writes | Purpose |
|---|---|---|---|
| Your account | `<work>\to-admin\` | you | Scripts for the user to review and run. The data account can read it. |
| Your account | `<work>\to-claude\<slug>\` | the user | Approved results. You read only these. |
| Your account | `<work>\synthetic\` | you | Fake data to test scripts on |
| Data account | `...\pii\data\` | the user | The real files. **Unreachable for you.** |
| Data account | `...\pii\tools\` | the user | Reviewed copies of `pii_guard.py` and analysis scripts |
| Data account | `...\pii\staging\` | the scripts | Raw outputs before the user approves them |

`<work>` is the folder this session runs in. Use the names in SETUP-WINDOWS.md unless the user has set up different ones.

## Hard rules

- **Never try to reach the data.** That means:
  - no searching the disk for data files (`dir /s`, `Get-ChildItem -Recurse`, `where`, `find`)
  - no accessing other user profiles or any path the user mentions as a data location
  - no reading the clipboard (`Get-Clipboard`) and no taking screenshots
  - no `runas`, no elevation, and no changing permissions on any folder

  If a command you need would touch a data path, don't run it. Write it into the script instead.
- **Never ask for real values or sample rows.** Ask for formats with made-up examples ("dates look like 03/11/2024", "decimals use a comma").
- **If the user pastes real PII** (names, CPFs, real rows), don't repeat it, quote it or use it. Say so in one line and carry on with the fake shape instead.
- **Read only `to-claude\<slug>\`, and only after the user says those results are approved.** Don't look in `to-claude\` before that, even if files appear.
- **Never run the analysis on real data.** You can't anyway. You run it only on synthetic data you generated yourself.
- **Scripts may use only** the standard library, `pandas`, `numpy`, `openpyxl` and, if needed, `scipy` or `matplotlib`. Never use network modules (`requests`, `urllib`, `http`, `socket`, `smtplib`, `ftplib`), `subprocess`, `os.system`, or anything that writes outside `--out`.

> **Asking questions:** where this file says AskUserQuestion, use your agent's structured question tool if it has one (AskUserQuestion in Claude Code). Otherwise ask in plain text, numbered, with the recommended option first.

## Workflow

### 0. First run: hand over the guard script

If `<work>\to-admin\pii_guard.py` doesn't exist, copy `scripts/pii_guard.py` from this skill's folder there.

Then ask whether the setup in SETUP-WINDOWS.md is done. If it isn't, point the user to it and stop until they confirm.

Remind them to copy `pii_guard.py` into `pii\tools\` on the data account and read it once before first use.

### 1. Get the schema

The user may simply paste header names. That's enough to start.

For better scripts, ask them to run the profiler **on the data account** and paste the output or save it to `to-claude\`:

```powershell
python -I tools\pii_guard.py profile data\<file> [--sheet <name>] [--categories] > staging\profile.json
```

The profile contains:
- column names, inferred types, % null and distinct counts
- PII flags with reasons
- **value shapes** for non-PII columns (`99/99/9999`, `9.999,99`, `Aaaa`), with no values

With `--categories`, it also lists labels of small non-PII category columns, such as `M`/`F`. Labels seen fewer than 5 times are hidden.

Tell the user to read the profile before sharing it.

Flags:
- If `person_name_headers_warning` is true (3 or more headers read like person names), stop. Tell the user the layout itself may expose people, for example one column per patient. If 1 or 2 headers look like names, ask the user whether they are.
- If `scan_limited` is true, only the first 5,000 rows were profiled. Mention it.

### 2. Confirm the PII list

Show the PII-flagged columns and their reasons, as names only. Ask the user to confirm or adjust.

Also point out **quasi-identifiers** that aren't flagged but could single someone out in combination: exact dates, neighborhood or city, age, sex, rare categories.

Agree on how each one may appear in results:
- dates as month or year
- age as bands
- places at a coarse level
- or not at all

### 3. Agree on the analysis

Use AskUserQuestion. Cover:
- the question to answer
- outcome and grouping variables
- filters and time window
- the statistics wanted: descriptives, rates, cross-tabs, tests, trends, models
- the outputs: tables in Markdown or JSON, charts as PNG

Choose a short `<slug>` for this analysis, such as `readmission-by-age`.

### 4. Write the script

Write `to-admin\analysis_<slug>.py` using the template below. If you revise it, write `analysis_<slug>_v2.py` and so on, never overwriting a version the user may already have reviewed.

Rules:
1. **Load only the columns you need** (`NEEDED`). Load a PII column only when a derived feature requires it.
2. **Derive, then drop.** PII may be used inside the script to compute non-identifying features, then dropped before any result is built. Examples:
   - age band from date of birth
   - `nunique()` of a record number to count distinct patients
   - a hash of an ID to join two files
3. **Output aggregates only:** counts, rates, means, medians, SDs, quantiles, test statistics, model coefficients, charts of aggregates.
4. **Never output** row-level data, `head()`, `sample()`, min or max of an identifying or quasi-identifying field, or exact timestamps.
5. **Suppress small groups.** Every count breakdown goes through `small_cell()`, so groups under K=5 appear as `<5`. The same applies to statistics computed on groups of fewer than K people: replace them with `null` and a note.
6. **Write results only under `--out`.** Use `summary.md` for the human-readable report, `results.json` for the data, and `*.png` for charts with no point labels.
7. **Keep the template's ending:** the built-in `check_outputs()` call and the safe error handler.
8. **Handle Brazilian formats.** Use `to_num()` for decimal commas and `dayfirst=True` for dates.

Template:

```python
#!/usr/bin/env python3
"""analysis_<slug>.py: <one-line description of the question>.

Run on the DATA account:
  python -I tools\\analysis_<slug>.py --data data\\<file> --out staging\\<slug>
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops it; tools\ is trusted
from pii_guard import load_table, check_outputs, safe_error

import pandas as pd

PII_COLS = []   # confirmed with the user in step 2
NEEDED = []     # every column read: analysis columns + PII needed for derivation
K = 5           # minimum group size to report


def small_cell(counts: pd.Series) -> pd.Series:
    """Counts below K become '<K' so small groups can't single anyone out."""
    return counts.astype(object).where(counts >= K, f"<{K}")


def to_num(s: pd.Series) -> pd.Series:
    a = pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")
    b = pd.to_numeric(s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                      errors="coerce")
    return a if a.notna().sum() >= b.notna().sum() else b


def analyze(df: pd.DataFrame) -> tuple[dict, str]:
    results, md = {"n_rows": len(df)}, ["# <title>", ""]

    # 1. Derive non-identifying features from PII here, e.g.:
    # dob = pd.to_datetime(df["data_nascimento"], errors="coerce", dayfirst=True)
    # age = (pd.Timestamp.today() - dob).dt.days / 365.25
    # df["faixa_etaria"] = pd.cut(age, [0, 18, 40, 60, 80, 130], right=False).astype(str)
    # results["n_patients"] = int(df["prontuario"].nunique())

    # 2. Drop every PII column before building any result
    df = df.drop(columns=[c for c in PII_COLS if c in df.columns])

    # 3. Aggregates only; small_cell() on every count breakdown
    # by_group = small_cell(df["faixa_etaria"].value_counts().sort_index())
    # results["by_age_band"] = by_group.to_dict()
    # md += ["## Patients by age band", "", by_group.to_frame("n").to_markdown(), ""]

    md += [f"_Groups under {K} people are shown as <{K}._"]
    return results, "\n".join(md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sheet")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    df, _, _ = load_table(a.data, a.sheet, usecols=NEEDED or None)
    results, summary = analyze(df)
    (out / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (out / "summary.md").write_text(summary, encoding="utf-8")

    ok = check_outputs(out, a.data, PII_COLS, a.sheet)  # counts only, never values
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        # Never print the message: pandas errors often quote cell values
        print(f"analysis failed: {safe_error(e)}", file=sys.stderr)
        sys.exit(2)
```

`to_markdown()` needs `tabulate`. If the user may not have it, build the tables by hand or use `to_string()`.

### 5. Test on synthetic data

Write `synthetic\make_<slug>.py` to generate `synthetic\<slug>.csv` (or `.xlsx`) matching the agreed schema and shapes. Use only **invented** values: fake names, CPFs and dates. Never derive anything from real values.

Include the awkward cases:
- blanks
- decimal commas
- `dd/mm/yyyy` dates
- a group smaller than 5
- cp1252 accents

Then:
1. Run the analysis on the synthetic file with `--out synthetic\out_<slug>`.
2. Fix it until it runs cleanly and `CHECK OK` appears.
3. Confirm that the small group came out as `<5`.

This catches most bugs before the user runs anything, so fewer error reports have to cross back.

### 6. Hand over, then wait

Give the user these steps, adapted to the file and slug:

1. On the data account, copy `<work>\to-admin\analysis_<slug>.py` into `pii\tools\`. **Review the copy**, not the original: your account can still change the original. Check for:
   - no network or `subprocess` imports
   - writes only under `--out`
   - every PII column dropped before results are built
   - `small_cell()` on every count breakdown
   - no row-level output
2. Run:
   ```powershell
   python -I tools\analysis_<slug>.py --data data\<file> --out staging\<slug>
   ```
3. Look for `CHECK OK`. On `CHECK FAIL`, don't release anything. Report only which pattern or column hit, never the values. A count of 10,000 or more can match a record number by chance; decide that from the script, never by sharing the output.
4. Read `staging\<slug>\summary.md` and the charts. Look for small numbers, exact dates and rare categories next to places.
5. **Copy** (don't move) the approved files to `<work>\to-claude\<slug>\`, then say they're back.

Then **stop and wait**. Don't read `to-claude\` until the user tells you.

If the script fails, its only output is `analysis failed: <ErrorType> at [file:line, ...]`. Ask for that line and nothing else. Fix the script as `_v2`, re-test it on synthetic data and hand it over again.

### 7. Report

When the user says the results are approved, read only `to-claude\<slug>\` and answer the question. Mention:
- which columns were treated as PII
- that groups under 5 were suppressed
- any limits, such as a partial profile scan or variables that couldn't be used

Offer a follow-up analysis if there's a natural one. Each follow-up repeats steps 3 to 6.
