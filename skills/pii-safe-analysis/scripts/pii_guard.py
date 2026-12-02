#!/usr/bin/env python3
"""pii_guard.py: describe a CSV/XLSX and check analysis outputs without printing PII.

Run this on the DATA account, never on the agent's account.

  profile DATA [--sheet S] [--scan-rows N] [--categories] [--pii A,B] [--allow A,B]
      JSON for the agent: column names, inferred types, % null, distinct
      counts, PII flags with reasons, and value *shapes* (digits -> 9,
      letters -> A/a) for non-PII columns. No cell values, except category
      labels of low-cardinality non-PII columns when --categories is given
      (labels seen fewer than 5 times are hidden).

  check OUT_DIR [--data DATA --pii-cols A,B] [--sheet S]
      Scans the text files in OUT_DIR for CPF, CNS, email, phone and CEP
      patterns and, with --data, for raw values of the PII columns.
      Prints counts only. Exit code 1 on any hit.

Analysis scripts import load_table() and check_outputs() from this file.
No PII value is ever printed, including in error messages.
"""
import argparse
import json
import re
import sys
import traceback
import unicodedata
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

MIN_CATEGORY_COUNT = 5

# Exact tokens of the normalized column name (split on "_")
NAME_TOKENS = {
    "nome", "name", "nm", "cpf", "rg", "cns", "sus", "cep", "zip", "tel", "fone",
    "phone", "cel", "email", "mail", "ip", "lat", "lon", "lng", "dob", "ssn",
    "mrn", "cnh", "nis", "pis", "placa", "rua", "bairro", "mae", "pai", "senha",
    "password", "token", "iban", "passport", "address", "cnpj",
}
# Substrings anywhere in the normalized column name
NAME_SUBSTRINGS = (
    "nome", "paciente", "patient", "prontuario", "nascimento", "birth",
    "telefone", "celular", "whatsapp", "endereco", "logradouro", "complemento",
    "e_mail", "passaporte", "matricula", "latitude", "longitude", "responsavel",
    "acompanhante", "assinatura", "first_name", "last_name", "surname",
    "sobrenome", "cartao_sus", "titulo_eleitor", "social",
)
# Patterns on cell values (profile)
VALUE_RULES = {
    "cpf": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|^\d{11}$"),
    "cns": re.compile(r"^[1-9]\d{14}$"),
    "email": re.compile(r"[\w.%+-]+@[\w-]+\.[\w.-]{2,}"),
    "phone": re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-\d{4}\b|^\+?55\d{10,11}$"),
    "cep": re.compile(r"\b\d{5}-\d{3}\b"),
    "ip": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
}
# Patterns on analysis outputs (check)
OUTPUT_RULES = {
    "cpf": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{11}\b"),
    "cns": re.compile(r"\b[1-9]\d{14}\b"),
    "email": VALUE_RULES["email"],
    "phone": re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-\d{4}\b"),
    "cep": VALUE_RULES["cep"],
}
TEXT_SUFFIXES = {".json", ".md", ".txt", ".csv", ".tsv", ".html", ".log"}
PERSON_NAME = re.compile(r"^[A-Za-zÀ-ÿ'`´.-]+(?:\s+[A-Za-zÀ-ÿ'`´.-]+)+$")
# Headers like "Maria da Silva": Title Case words, optional connectors
NAME_HEADER = re.compile(r"^[A-ZÀ-Ý][a-zà-ÿ'`´]+(?:\s+(?:(?:da|de|do|das|dos|e)\s+)?[A-ZÀ-Ý][a-zà-ÿ'`´]+)+$")
FIELD_WORDS = {
    "data", "hora", "tipo", "numero", "valor", "codigo", "cod", "status", "total", "dose",
    "exame", "id", "nome", "paciente", "sexo", "idade", "cidade", "estado", "unidade",
    "setor", "situacao", "resultado", "diagnostico", "procedimento", "medico", "local",
    "inicio", "fim", "entrada", "saida", "alta", "internacao", "date", "type", "value",
}


def norm(name):
    s = re.sub(r"([a-z])([A-Z])", r"\1_\2", str(name))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def split(arg):
    return [c.strip() for c in arg.split(",") if c.strip()] if arg else []


def load_table(path, sheet=None, nrows=None, usecols=None):
    """Read a CSV/XLSX with every cell as a string. Returns (df, sheet_used, all_sheets)."""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
        xl = pd.ExcelFile(p)
        sh = sheet if sheet is not None else xl.sheet_names[0]
        df = pd.read_excel(xl, sheet_name=sh, dtype=str, nrows=nrows, usecols=usecols)
        return df, sh, xl.sheet_names
    for enc in ("utf-8-sig", "cp1252"):
        try:
            df = pd.read_csv(p, dtype=str, nrows=nrows, usecols=usecols,
                             sep=None, engine="python", encoding=enc)
            return df, None, None
        except UnicodeDecodeError:
            continue
    raise ValueError("could not decode file")


def shape(v):
    """Value shape with no content: digits -> 9, upper -> A, lower -> a."""
    return "".join("9" if c.isdigit() else "A" if c.isupper() else "a" if c.islower() else c
                   for c in v)[:30]


def infer_type(s):
    if s.empty:
        return "empty"
    a = pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")
    b = pd.to_numeric(s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                      errors="coerce")
    if max(a.notna().mean(), b.notna().mean()) >= 0.95:
        return "numeric"
    if pd.to_datetime(s, errors="coerce", dayfirst=True).notna().mean() >= 0.95:
        return "date"
    return "categorical" if s.nunique() <= 50 else "text"


def name_reasons(col):
    n = norm(col)
    hits = sorted(set(n.split("_")) & NAME_TOKENS) + [x for x in NAME_SUBSTRINGS if x in n]
    return [f"name:{h}" for h in dict.fromkeys(hits)]


def value_reasons(s, ctype):
    if s.empty:
        return []
    n, reasons = len(s), []
    for label, rx in VALUE_RULES.items():
        hits = int(s.map(lambda v: bool(rx.search(v))).sum())
        if hits >= 3 or hits / n >= 0.02:
            reasons.append(f"value:{label}")
    ratio = s.nunique() / n
    if s.str.len().mean() >= 40 and s.str.contains(" ").mean() >= 0.5:
        reasons.append("free_text")
    if n >= 20 and ratio >= 0.8 and s.map(lambda v: bool(PERSON_NAME.match(v))).mean() >= 0.8:
        reasons.append("looks_like_person_names")
    if n >= 50 and ratio >= 0.95 and ctype != "numeric":
        reasons.append("unique_per_row")
    return reasons


def cmd_profile(a):
    df, sh, sheets = load_table(a.file, a.sheet, a.scan_rows)
    force, allow = set(split(a.pii)), set(split(a.allow))
    columns = []
    for c in df.columns:
        s = df[c].dropna().astype(str).str.strip()
        s = s[s != ""]
        ctype = infer_type(s)
        reasons = name_reasons(c) + value_reasons(s, ctype)
        if str(c) in force:
            reasons.append("forced_by_user")
        flagged = bool(reasons) and str(c) not in allow
        entry = {
            "name": str(c), "type": ctype,
            "null_pct": round(100 * (1 - len(s) / max(len(df), 1)), 1),
            "n_unique": int(s.nunique()), "pii": flagged, "reasons": reasons,
        }
        if reasons and str(c) in allow:
            entry["allowed_by_user"] = True
        if not flagged and not s.empty:
            shares = s.map(shape).value_counts(normalize=True).head(3)
            entry["shapes"] = {k: round(100 * v, 1) for k, v in shares.items()}
            if a.categories and ctype == "categorical" and s.nunique() <= 20:
                counts = s.value_counts()
                entry["categories"] = sorted(counts[counts >= MIN_CATEGORY_COUNT].index.tolist())
                hidden = int((counts < MIN_CATEGORY_COUNT).sum())
                if hidden:
                    entry["rare_categories_hidden"] = hidden
        columns.append(entry)
    name_like_headers = sum(
        bool(NAME_HEADER.match(str(c).strip())) and not (set(norm(c).split("_")) & FIELD_WORDS)
        for c in df.columns)
    print(json.dumps({
        "file_name": Path(a.file).name, "sheet": sh, "all_sheets": sheets,
        "rows_scanned": len(df), "scan_limited": len(df) == a.scan_rows,
        "headers_that_look_like_person_names": name_like_headers,
        "person_name_headers_warning": name_like_headers >= 3,
        "pii_columns": [e["name"] for e in columns if e["pii"]],
        "columns": columns,
    }, ensure_ascii=False, indent=2))


def check_outputs(out_dir, data=None, pii_cols=None, sheet=None):
    """Scan text outputs for PII. Prints a report with counts only; returns True if clean."""
    files = [p for p in Path(out_dir).rglob("*") if p.is_file()]
    texts = {p: p.read_text(encoding="utf-8", errors="ignore")
             for p in files if p.suffix.lower() in TEXT_SUFFIXES}
    report = {str(p): {k: n for k, rx in OUTPUT_RULES.items() if (n := len(rx.findall(t)))}
              for p, t in texts.items()}
    if data and pii_cols:
        df, _, _ = load_table(data, sheet, usecols=list(pii_cols))
        # Short all-digit values (record numbers) must match a whole number in
        # the text; everything else of 5+ characters matches as a substring.
        numbers = {p: set(re.findall(r"(?<![\d.,])\d+(?![\d.,]?\d)", t)) for p, t in texts.items()}
        for c in df.columns:
            vals = {v.strip() for v in df[c].dropna().astype(str)}
            short_digits = {v for v in vals if v.isdigit() and 5 <= len(v) < 8}
            other = {v for v in vals if len(v) >= 5 and v not in short_digits}
            for p, t in texts.items():
                hits = len(short_digits & numbers[p]) + sum(1 for v in other if v in t)
                if hits:
                    report[str(p)][f"raw_values_of:{c}"] = hits
    ok = not any(report.values())
    print(json.dumps({
        "check": "OK" if ok else "FAIL",
        "hits": {k: v for k, v in report.items() if v},
        "files_scanned": len(texts),
        "not_scanned_review_by_eye": [str(p) for p in files if p not in texts],
    }, ensure_ascii=False, indent=2))
    print("CHECK OK" if ok else "CHECK FAIL - do not release these outputs")
    return ok


def cmd_check(a):
    ok = check_outputs(a.out_dir, a.data, split(a.pii_cols), a.sheet)
    sys.exit(0 if ok else 1)


def safe_error(e):
    """Exception type and line numbers only: messages often quote cell values."""
    at = [f"{Path(f.filename).name}:{f.lineno}" for f in traceback.extract_tb(e.__traceback__)]
    return f"{type(e).__name__} at {at}"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("profile")
    p.add_argument("file")
    p.add_argument("--sheet")
    p.add_argument("--scan-rows", type=int, default=5000)
    p.add_argument("--categories", action="store_true",
                   help="list labels of low-cardinality non-PII columns")
    p.add_argument("--pii", help="comma-separated columns to force as PII")
    p.add_argument("--allow", help="comma-separated columns to unflag")
    p.set_defaults(func=cmd_profile)
    c = sub.add_parser("check")
    c.add_argument("out_dir")
    c.add_argument("--data")
    c.add_argument("--pii-cols")
    c.add_argument("--sheet")
    c.set_defaults(func=cmd_check)
    a = ap.parse_args()
    try:
        a.func(a)
    except SystemExit:
        raise
    except FileNotFoundError as e:
        print(f"error: file not found: {e.filename}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"error: {safe_error(e)}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
