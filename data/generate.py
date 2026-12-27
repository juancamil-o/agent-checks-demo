"""Builds the made-up world of this demo from one fixed seed.

It writes the applicant list, the files we sent to each agency, the agencies'
replies (with their hash manifests and cover letters), and the inputs that the
selection team built from those replies.

No real person is behind any row. There are no names, and the ID numbers are
random. Running it twice gives the same bytes, so the hash manifests stay valid.

    python data/generate.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import random
import re
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
SEED = 2026
CLOSING_DATE = date(2026, 9, 30)
N_APPLICANTS = 400

PROGRAMS = {"nursing": 110, "software": 130, "accounting": 70, "civil": 90}
DISTRICTS = ["North Hill", "Riverside", "East Bank", "Old Mill", "Lakeview", "South Field", "Harbor", "Central"]
APPLICATIONS_OPEN = datetime(2026, 8, 1, 8, 0, 0)
APPLICATIONS_CLOSE = datetime(2026, 9, 30, 17, 0, 0)

# Every zip entry and every workbook gets this time, so the bytes never change.
FIXED_TIME = (2026, 10, 3, 9, 0, 0)

# Positions in the applicant list (A0123 and A0311) whose profiles are fixed by hand.
HAND_FIXED = (122, 310)


# ----------------------------------------------------------------------------
# Applicants
# ----------------------------------------------------------------------------

def new_id(rng: random.Random, id_type: str, taken: set[str]) -> str:
    while True:
        if id_type == "NID":
            value = "90" + "".join(rng.choice("0123456789") for _ in range(8))
        elif id_type == "FID":
            value = "E" + "".join(rng.choice("0123456789") for _ in range(6))
        else:
            value = "P" + "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(7))
        if value not in taken:
            taken.add(value)
            return value


def birth_date_for_age(rng: random.Random, age: int) -> date:
    """A birth date that gives exactly `age` whole years on the closing date."""
    latest = date(CLOSING_DATE.year - age, CLOSING_DATE.month, CLOSING_DATE.day)
    earliest = date(CLOSING_DATE.year - age - 1, CLOSING_DATE.month, CLOSING_DATE.day) + timedelta(days=1)
    while True:
        d = earliest + timedelta(days=rng.randrange((latest - earliest).days + 1))
        if not (d.month == 2 and d.day == 29):
            return d


def make_applicants(rng: random.Random) -> list[dict]:
    id_types = ["NID"] * 360 + ["FID"] * 28 + ["PP"] * 12
    rng.shuffle(id_types)
    programs = [p for p, k in PROGRAMS.items() for _ in range(k)]
    rng.shuffle(programs)

    # Ages on the closing date: most are 18 to 25, a few are near the limit.
    ages = [29] * 7 + [30] * 3 + [31] * 1
    ages += [rng.choice([16, 17]) for _ in range(12)]
    while len(ages) < N_APPLICANTS:
        ages.append(rng.choice([18, 18, 19, 19, 20, 20, 21, 21, 22, 22, 23, 24, 25, 26, 27, 28]))
    rng.shuffle(ages)

    # The two profiles fixed by hand in make_records hold national IDs and are 18 to 28.
    for i in HAND_FIXED:
        if id_types[i] != "NID":
            j = next(k for k, t in enumerate(id_types) if t == "NID" and k not in HAND_FIXED)
            id_types[i], id_types[j] = id_types[j], id_types[i]
        if not 18 <= ages[i] <= 28:
            j = next(k for k, age in enumerate(ages) if 20 <= age <= 24 and k not in HAND_FIXED)
            ages[i], ages[j] = ages[j], ages[i]

    window = int((APPLICATIONS_CLOSE - APPLICATIONS_OPEN).total_seconds())
    taken: set[str] = set()
    applicants = []
    for i in range(N_APPLICANTS):
        applicants.append(
            {
                "applicant_id": f"A{i + 1:04d}",
                "id_type": id_types[i],
                "id_number": new_id(rng, id_types[i], taken),
                "birth_date": birth_date_for_age(rng, ages[i]).isoformat(),
                "district": rng.choice(DISTRICTS),
                "program": programs[i],
                "application_time": (APPLICATIONS_OPEN + timedelta(seconds=rng.randrange(window))).isoformat(),
            }
        )
    return applicants


def age_on_closing(birth_iso: str) -> int:
    b = date.fromisoformat(birth_iso)
    return CLOSING_DATE.year - b.year - ((CLOSING_DATE.month, CLOSING_DATE.day) < (b.month, b.day))


# ----------------------------------------------------------------------------
# What each agency has on record (the "truth" behind their replies)
# ----------------------------------------------------------------------------

def make_records(rng: random.Random, applicants: list[dict]) -> dict:
    residents, tests, benefits, migration = {}, {}, {}, {}
    for a in applicants:
        idn = a["id_number"]
        residents[idn] = rng.choices(["RESIDENT", "NON-RESIDENT", "PENDING", "NOT FOUND"], [86, 6, 5, 3])[0]

        sittings = rng.choices([0, 1, 2, 3], [5, 60, 28, 7])[0]
        tests[idn] = []
        for _ in range(sittings):
            score = int(min(500, max(150, rng.gauss(330, 60))))
            sat = date(rng.choice([2023, 2024, 2025, 2026]), rng.choice([3, 8]), rng.choice([10, 17, 24]))
            tests[idn].append({"score": score, "sitting_date": sat.isoformat()})

        if rng.random() < 0.62:
            benefits[idn] = {
                "income_group": rng.choices([1, 2, 3, 4], [25, 30, 30, 15])[0],
                "household_size": rng.randint(1, 7),
                "registered_since": date(rng.randint(2015, 2025), rng.randint(1, 12), rng.randint(1, 28)).isoformat(),
                "district_code": f"D{DISTRICTS.index(a['district']) + 1:02d}",
                "benefit_status": rng.choices(["ACTIVE", "SUSPENDED"], [92, 8])[0],
            }

        if a["id_type"] != "NID":
            status = rng.choices(["REGULAR", "IRREGULAR", "NOT FOUND"], [85, 10, 5])[0]
            valid = "" if status == "NOT FOUND" else date(rng.randint(2027, 2030), rng.randint(1, 12), 15).isoformat()
            migration[idn] = {"status": status, "valid_until": valid}

    # A few profiles fixed by hand, so every rule in the call has cases to look at.
    for i, score in zip(HAND_FIXED, (488, 479)):
        idn = applicants[i]["id_number"]
        residents[idn] = "RESIDENT"
        tests[idn] = [{"score": score, "sitting_date": "2026-03-17"}]
    for a in applicants:
        if age_on_closing(a["birth_date"]) == 29 and a["id_type"] == "NID":
            residents[a["id_number"]] = "RESIDENT"
            tests[a["id_number"]] = [{"score": rng.randint(452, 492), "sitting_date": "2026-03-10"}]
    pending = [a for a in applicants if residents[a["id_number"]] == "PENDING"]
    for a in pending[:6]:
        tests[a["id_number"]] = [{"score": rng.randint(440, 486), "sitting_date": "2026-03-24"}]

    return {"residents": residents, "tests": tests, "benefits": benefits, "migration": migration}


# ----------------------------------------------------------------------------
# Writers that always produce the same bytes
# ----------------------------------------------------------------------------

def write_csv(path: Path, columns: list[str], rows: list[dict], sep: str = ",", bom: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, delimiter=sep, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)


def xlsx_bytes(sheets: dict[str, list[list]], author: str, modified_by: str | None = None) -> bytes:
    """An .xlsx with fixed timestamps and no compression, so its hash is stable."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
    wb.properties.creator = author
    if modified_by:
        wb.properties.lastModifiedBy = modified_by
    raw = io.BytesIO()
    wb.save(raw)

    stamp = datetime(*FIXED_TIME).strftime("%Y-%m-%dT%H:%M:%SZ")
    later = datetime(*FIXED_TIME[:3], 16, 42, 0).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = io.BytesIO()
    with zipfile.ZipFile(raw) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                text = data.decode("utf-8")
                text = re.sub(r"(<dcterms:created[^>]*>)[^<]*(</dcterms:created>)", rf"\g<1>{stamp}\g<2>", text)
                modified = later if modified_by else stamp
                text = re.sub(r"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)", rf"\g<1>{modified}\g<2>", text)
                data = text.encode("utf-8")
            entry = zipfile.ZipInfo(info.filename, date_time=FIXED_TIME)
            entry.compress_type = zipfile.ZIP_STORED
            dst.writestr(entry, data)
    return out.getvalue()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_manifest(path: Path, entries: dict[str, str]) -> None:
    path.write_text("".join(f"{digest}  {name}\n" for name, digest in entries.items()), encoding="utf-8")


# ----------------------------------------------------------------------------
# The files we sent
# ----------------------------------------------------------------------------

SENT_COLUMNS = ["id_type", "id_number", "birth_date"]


def transpose_digits(value: str, rng: random.Random) -> str:
    """Swaps two neighbouring digits that differ: a typical typing slip."""
    positions = [i for i in range(2, len(value) - 1) if value[i] != value[i + 1]]
    i = rng.choice(positions)
    return value[:i] + value[i + 1] + value[i] + value[i + 2 :]


def write_sent_files(root: Path, rng: random.Random, applicants: list[dict]) -> dict[str, list[dict]]:
    everyone = [{k: a[k] for k in SENT_COLUMNS} for a in applicants]
    foreign = [row for row in everyone if row["id_type"] != "NID"]

    testing = [dict(row) for row in everyone]
    slip = rng.choice([i for i, a in enumerate(applicants) if a["id_type"] == "NID" and i not in HAND_FIXED])
    testing[slip]["id_number"] = transpose_digits(testing[slip]["id_number"], rng)

    sent = {
        "residents_registry.csv": everyone,
        "testing_board.csv": testing,
        "generic.csv": everyone,
        "migration_office.csv": foreign,
    }
    folder = root / "data" / "sent"
    digests = {}
    for name, rows in sent.items():
        write_csv(folder / name, SENT_COLUMNS, rows)
        digests[name] = sha256_bytes((folder / name).read_bytes())
    write_manifest(folder / "hashes.txt", digests)
    return sent


REQUESTS = {
    "REQ-101": {
        "agency": "residents-registry",
        "sent_file": "residents_registry.csv",
        "requested_fields": ["resident_status"],
        "sent_on": "2026-09-30",
        "due": "2026-10-07",
    },
    "REQ-102": {
        "agency": "testing-board",
        "sent_file": "testing_board.csv",
        "requested_fields": ["score", "sitting_date", "match"],
        "sent_on": "2026-09-30",
        "due": "2026-10-07",
    },
    "REQ-103": {
        "agency": "social-benefits",
        "sent_file": "generic.csv",
        "requested_fields": ["income_group", "household_size", "registered_since", "district_code", "benefit_status"],
        "sent_on": "2026-09-30",
        "due": "2026-10-07",
    },
    "REQ-104": {
        "agency": "migration-office",
        "sent_file": "migration_office.csv",
        "requested_fields": ["migration_status", "valid_until"],
        "sent_on": "2026-09-30",
        "due": "2026-10-07",
    },
}


def write_requests(root: Path, sent: dict[str, list[dict]]) -> None:
    folder = root / "data" / "requests"
    folder.mkdir(parents=True, exist_ok=True)
    for req, spec in REQUESTS.items():
        lines = [f"# What we asked the agency for, as written in the request letter {req}."]
        lines.append(f"request: {req}")
        lines.append(f"agency: {spec['agency']}")
        lines.append(f"sent_file: {spec['sent_file']}")
        lines.append(f"records_sent: {len(sent[spec['sent_file']])}")
        lines.append("requested_fields:")
        lines += [f"  - {field}" for field in spec["requested_fields"]]
        lines.append(f"sent_on: {spec['sent_on']}")
        lines.append(f"due: {spec['due']}")
        (folder / f"{req}.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------
# The agencies' replies
# ----------------------------------------------------------------------------

LETTERS = {
    "REQ-101-residents-registry": """# Residents Registry · reply to request REQ-101

We return the 400 records you sent, each with its residency status as of 2 October 2026.

Status values:
- RESIDENT: lives in the city.
- NON-RESIDENT: registered address outside the city.
- PENDING: a change of address is being processed.
- NOT FOUND: no record with that ID.

The file is a CSV separated by semicolons. Its SHA-256 is in hashes.txt.
""",
    "REQ-102-testing-board": """# National Testing Board · reply to request REQ-102

Attached are the results of every test sitting since 2023 for the people you sent.
Each row is one sitting. People with no sitting appear once, with match = N.

Columns: ID type, ID number, birth date as we have it on record, sitting date, score (0 to 500) and match (Y or N).
""",
    "REQ-103-social-benefits": """# Social Benefits Registry · reply to request REQ-103

Only people registered with us are included.

For each person we send the income group (1 is the lowest income), household size,
registration date, district code and the current status of their benefit.
""",
    "REQ-104-migration-office": """# Migration Office · reply to request REQ-104

We return the 40 records you sent, with their migration status and the date it is valid until.
This information is confidential under the Migration Records Act (fictional) and may only be used for this call.
""",
}


def write_replies(root: Path, rng: random.Random, applicants: list[dict], records: dict, sent: dict) -> dict:
    base = root / "data" / "replies"
    by_id = {a["id_number"]: a for a in applicants}
    rows_used = {}

    # REQ-101 · Residents Registry: one row per person, CSV with semicolons.
    folder = base / "REQ-101-residents-registry"
    reply = [
        {"ID_TYPE": r["id_type"], "ID_NUMBER": r["id_number"], "BIRTH_DATE": r["birth_date"], "STATUS": records["residents"][r["id_number"]]}
        for r in sent["residents_registry.csv"]
    ]
    fixed = {applicants[i]["applicant_id"] for i in HAND_FIXED}
    candidates = [i for i, r in enumerate(reply) if by_id[r["ID_NUMBER"]]["applicant_id"] not in fixed]
    dropped = sorted(rng.sample(candidates, 2), reverse=True)
    for i in dropped:
        reply.pop(i)
    twice = rng.randrange(len(reply))
    reply.insert(twice + 1, dict(reply[twice]))
    write_csv(folder / "RR_reply_2026-10-03.csv", ["ID_TYPE", "ID_NUMBER", "BIRTH_DATE", "STATUS"], reply, sep=";", bom=True)
    write_manifest(folder / "hashes.txt", {"RR_reply_2026-10-03.csv": sha256_bytes((folder / "RR_reply_2026-10-03.csv").read_bytes())})
    rows_used["residents"] = reply

    # REQ-102 · National Testing Board: one row per sitting, Excel.
    folder = base / "REQ-102-testing-board"
    header = ["id_type", "id_number", "birth_date", "sitting_date", "score", "match"]
    rows = [header]
    sent_rows = sent["testing_board.csv"]
    with_sittings = [r for r in sent_rows if r["id_number"] in by_id and records["tests"][r["id_number"]]]
    swapped = set()
    for r in rng.sample(with_sittings, 30):
        d = date.fromisoformat(r["birth_date"])
        if d.day <= 12 and d.day != d.month and len(swapped) < 3:
            swapped.add(r["id_number"])
    no_flag = {r["id_number"] for r in rng.sample([r for r in with_sittings if r["id_number"] not in swapped], 4)}
    test_rows = []
    for r in sent_rows:
        idn = r["id_number"]
        sittings = records["tests"].get(idn, []) if idn in by_id else []
        if not sittings:
            rows.append([r["id_type"], idn, None, None, None, "N"])
            continue
        birth = r["birth_date"]
        if idn in swapped:
            d = date.fromisoformat(birth)
            birth = date(d.year, d.day, d.month).isoformat()
        for k, s in enumerate(sittings):
            flag = None if (idn in no_flag and k == 0) else "Y"
            rows.append([r["id_type"], idn, birth, s["sitting_date"], s["score"], flag])
            test_rows.append({"id_number": idn, "score": s["score"]})
    original = xlsx_bytes({"results": rows}, author="NTB records")
    resaved = xlsx_bytes({"results": rows}, author="NTB records", modified_by="NTB quality team")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "NTB_results.xlsx").write_bytes(resaved)
    # The manifest was made before the file was saved again: same values, other bytes.
    write_manifest(folder / "hashes.txt", {"NTB_results.xlsx": sha256_bytes(original)})
    rows_used["tests"] = test_rows

    # REQ-103 · Social Benefits Registry: only people it has on record, Excel.
    folder = base / "REQ-103-social-benefits"
    header = ["doc_type", "doc_number", "income_group", "household_size", "benefit_status"]
    rows = [header]
    benefit_rows = []
    for r in sent["generic.csv"]:
        b = records["benefits"].get(r["id_number"])
        if b:
            rows.append([r["id_type"], r["id_number"], b["income_group"], None, b["benefit_status"]])
            benefit_rows.append({"id_number": r["id_number"], "income_group": b["income_group"]})
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SBR_matches.xlsx").write_bytes(xlsx_bytes({"matches": rows}, author="SBR exports"))
    write_manifest(folder / "hashes.txt", {"SBR_matches.xlsx": sha256_bytes((folder / "SBR_matches.xlsx").read_bytes())})
    rows_used["benefits"] = benefit_rows

    # REQ-104 · Migration Office: two header rows, Excel. This reply has no problems.
    folder = base / "REQ-104-migration-office"
    rows = [
        ["SENT BY THE CITY", None, None, "MIGRATION OFFICE RECORD", None],
        ["ID TYPE", "ID NUMBER", "BIRTH DATE", "MIGRATION STATUS", "VALID UNTIL"],
    ]
    migration_rows = []
    for r in sent["migration_office.csv"]:
        m = records["migration"][r["id_number"]]
        rows.append([r["id_type"], r["id_number"], r["birth_date"], m["status"], m["valid_until"] or None])
        migration_rows.append({"id_number": r["id_number"], "migration_status": m["status"]})
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "MO_validation.xlsx").write_bytes(xlsx_bytes({"validation": rows}, author="MO data desk"))
    write_manifest(folder / "hashes.txt", {"MO_validation.xlsx": sha256_bytes((folder / "MO_validation.xlsx").read_bytes())})
    rows_used["migration"] = migration_rows

    for name, text in LETTERS.items():
        (base / name / "letter.md").write_text(text, encoding="utf-8")
    return rows_used


# ----------------------------------------------------------------------------
# What the selection team built from the replies
# ----------------------------------------------------------------------------

def write_selection_inputs(root: Path, applicants: list[dict], rows_used: dict) -> None:
    folder = root / "selection" / "input"
    write_csv(folder / "applicants.csv", list(applicants[0].keys()), applicants)
    status = {"RESIDENT": "resident", "NON-RESIDENT": "non_resident", "PENDING": "pending", "NOT FOUND": "not_found"}
    write_csv(
        folder / "residents.csv",
        ["id_number", "resident_status"],
        [{"id_number": r["ID_NUMBER"], "resident_status": status[r["STATUS"]]} for r in rows_used["residents"]],
    )
    write_csv(folder / "tests.csv", ["id_number", "score"], rows_used["tests"])
    write_csv(folder / "benefits.csv", ["id_number", "income_group"], rows_used["benefits"])
    write_csv(
        folder / "migration.csv",
        ["id_number", "migration_status"],
        [{"id_number": r["id_number"], "migration_status": r["migration_status"].lower().replace(" ", "_")} for r in rows_used["migration"]],
    )


def main(root: Path = ROOT) -> None:
    rng = random.Random(SEED)
    applicants = make_applicants(rng)
    records = make_records(rng, applicants)
    write_csv(root / "data" / "applicants.csv", list(applicants[0].keys()), applicants)
    sent = write_sent_files(root, rng, applicants)
    write_requests(root, sent)
    rows_used = write_replies(root, rng, applicants, records, sent)
    write_selection_inputs(root, applicants, rows_used)


if __name__ == "__main__":
    main()
