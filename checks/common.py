"""Small helpers that both agents share: hashes, tables, CSV files and number formats."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

import openpyxl
import pandas as pd

LEVELS = ["ALERT", "REVIEW", "PENDING", "INFO", "OK"]  # ALERT asks a person to decide


def nfc(text: str) -> str:
    """macOS can write accented file names in another Unicode form; compare in NFC."""
    return unicodedata.normalize("NFC", text)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    """A hash manifest in sha256sum format: '<sha256>  <file name>' per line."""
    entries = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            digest, name = line.strip().split(maxsplit=1)
            entries[nfc(name.lstrip("*"))] = digest.lower()
    return entries


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_table(path: Path, header_rows: int = 1, sheet: str | None = None) -> pd.DataFrame:
    """Any reply as a table of text. Empty cells become ''. With two header rows,
    the column names come from the second one."""
    if path.suffix.lower() == ".xlsx":
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = [[_cell(v) for v in row] for row in ws.iter_rows(values_only=True)]
        wb.close()
    else:
        text = path.read_text(encoding="utf-8-sig")
        first = text.splitlines()[0] if text else ""
        sep = ";" if first.count(";") > first.count(",") else ","
        rows = [[v.strip() for v in row] for row in csv.reader(text.splitlines(), delimiter=sep)]
    header = rows[header_rows - 1]
    body = [r for r in rows[header_rows:] if any(v != "" for v in r)]
    width = len(header)
    body = [(r + [""] * width)[:width] for r in body]
    return pd.DataFrame(body, columns=[h.strip() for h in header], dtype=str)


def norm_id(value: str) -> str:
    return "".join(str(value).split()).replace(".", "").upper()


PERSONAL_COLUMNS = ["applicant_id", "id_number", "birth_date"]


def personal_values(paths: list[Path]) -> set[str]:
    """Every value that points at one person in these files: applicant IDs, ID numbers, birth dates."""
    values = set()
    for path in paths:
        if path.exists():
            table = read_table(path)
            values |= {norm_id(v) for c in PERSONAL_COLUMNS if c in table.columns for v in table[c] if v}
    return values


def personal_data_in(text: str, values: set[str]) -> int:
    """How many words of a text are values from those files. Anything people read must give 0."""
    return sum(1 for word in re.findall(r"[\w-]+", text) if norm_id(word) in values)


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    """CSV for people: comma separated, UTF-8 with a BOM so Excel shows accents."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in columns})


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def fmt(n: int | float) -> str:
    """Whole numbers with a thousands comma: 1,490."""
    return f"{n:,.0f}"


def plural(n: int, one: str, many: str) -> str:
    return f"{fmt(n)} {one if n == 1 else many}"


def pct(part: int, whole: int) -> str:
    return "–" if not whole else f"{100 * part / whole:.1f}%"


def md_table(header: list[str], rows: list[list]) -> str:
    def clean(v) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(clean(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)
