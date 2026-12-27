"""Agent 1 · cross-checks: checks each agency's reply before it reaches the selection.

The script does every calculation. Claude reads result.json (never the data
files), writes a short note per reply, and a person decides each alert in
decisions.csv. It also checks the files we sent, because a slip on our side
looks just like a slip on theirs.

    python -m checks.cross_checks                 # new or changed replies
    python -m checks.cross_checks --force         # every reply again
    python -m checks.cross_checks --report-only   # rebuild reports, for example after writing notes
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import yaml

from . import decisions
from .common import (
    fmt,
    md_table,
    nfc,
    norm_id,
    pct,
    personal_data_in,
    personal_values,
    plural,
    read_json,
    read_manifest,
    read_table,
    sha256_file,
    write_json,
)

VERSION = "1.0"
ROOT = Path(__file__).resolve().parent.parent
DATA_SUFFIXES = {".csv", ".xlsx"}

CHECKS = {
    "hash": "1 · Hash",
    "count": "2 · Records returned",
    "ids": "3 · IDs we sent",
    "variable": "4 · Variable",
    "flag": "4 · Match flag",
    "fields": "Requested fields",
    "empty": "Empty columns",
    "duplicates": "Repeated IDs",
    "echo": "Data we sent",
    "identity": "Agency's record",
    "constant": "Filler values",
    "sent": "Files we sent",
}

PROFILES = {
    "all": "returns everyone we sent, one row per person",
    "all_multiple": "returns everyone we sent, with several rows per person when needed",
    "matches_only": "returns only the people it has on record",
}


@dataclass
class Finding:
    key: str  # stable name of the finding inside its check, used to keep its ID
    check: str
    level: str
    text: str
    people: int | None = None
    detail: pd.DataFrame | None = None  # the rows behind it: personal data, never in a report
    id: str = ""

    def public(self) -> dict:
        row = {"id": self.id, "key": self.key, "check": CHECKS[self.check], "level": self.level, "text": self.text}
        if self.people is not None:
            row["people"] = self.people
        return row


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------

def norm_date(value: str) -> str:
    value = str(value).strip()
    for fmt_ in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value, fmt_).date().isoformat()
        except ValueError:
            continue
    return value


def swapped(a: str, b: str) -> bool:
    """True when two ISO dates differ only because day and month changed places."""
    try:
        x, y = date.fromisoformat(a), date.fromisoformat(b)
    except ValueError:
        return False
    return x.year == y.year and x.month == y.day and x.day == y.month


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def fingerprint(paths: list[Path], extra: str) -> str:
    digest = hashlib.sha256(extra.encode("utf-8"))
    for p in sorted(paths):
        digest.update(nfc(p.name).encode("utf-8"))
        digest.update(sha256_file(p).encode("ascii"))
    return digest.hexdigest()[:16]


def data_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in DATA_SUFFIXES)


# ----------------------------------------------------------------------------
# One agency reply
# ----------------------------------------------------------------------------

def check_reply(folder: Path, agency: dict, request: dict, sent: pd.DataFrame) -> tuple[dict, list[Finding]]:
    out: list[Finding] = []
    files = data_files(folder)

    # 1 · Hash: each data file against the agency's manifest
    manifest_path = folder / "hashes.txt"
    manifest = read_manifest(manifest_path) if manifest_path.exists() else {}
    file_rows = []
    if not manifest_path.exists():
        out.append(Finding("hash:manifest", "hash", "ALERT", "The reply has no hash manifest, so we cannot prove it is the file the agency sent."))
    for f in files:
        digest, expected = sha256_file(f), manifest.get(nfc(f.name))
        status = "OK" if expected == digest else ("NO HASH" if expected is None else "MISMATCH")
        file_rows.append({"name": nfc(f.name), "sha256": digest, "hash": status, "bytes": f.stat().st_size})
        if status == "MISMATCH":
            out.append(Finding(f"hash:{f.name}", "hash", "ALERT", f"{f.name} does not match the SHA-256 in the agency's manifest: it changed after the manifest was made, or it is not the file they sent."))
        elif status == "NO HASH" and manifest_path.exists():
            out.append(Finding(f"hash:{f.name}", "hash", "ALERT", f"{f.name} has no line in the agency's manifest."))
    if files and all(r["hash"] == "OK" for r in file_rows):
        out.append(Finding("hash:ok", "hash", "OK", f"{len(files)} of {len(files)} data files match the agency's manifest."))

    result = {"files": file_rows}
    if len(files) != 1:
        out.append(Finding("files:count", "hash", "PENDING", f"Expected one data file and found {len(files)}. Say which one to check."))
        return result, out

    df = read_table(files[0], header_rows=int(agency.get("header_rows", 1)))
    id_col = agency["id_column"]
    if id_col not in df.columns:
        out.append(Finding("ids:column", "ids", "ALERT", f"The ID column {id_col} is not in the reply. Columns found: {', '.join(df.columns)}."))
        return result, out

    ids = df[id_col].map(norm_id)
    sent = sent.assign(_id=sent["id_number"].map(norm_id))
    sent_ids = set(sent["_id"])
    returned = set(ids[ids != ""])
    profile = agency["profile"]
    result.update({"rows": len(df), "people": len(returned), "sent": len(sent_ids), "columns": list(df.columns)})

    # 2 · Records returned
    if len(df) == 0:
        out.append(Finding("count:none", "count", "ALERT", "The reply has no rows."))
    elif profile in ("all", "all_multiple"):
        missing = sent_ids - returned
        if missing:
            rows = sent[sent["_id"].isin(missing)].drop(columns="_id")
            out.append(Finding("count:missing", "count", "ALERT", f"{fmt(len(missing))} of the {fmt(len(sent_ids))} people we sent did not come back.", len(missing), rows))
        else:
            out.append(Finding("count:ok", "count", "OK", f"All {fmt(len(sent_ids))} people we sent came back, in {fmt(len(df))} rows."))
    else:
        out.append(Finding("count:matches", "count", "INFO", f"{fmt(len(returned))} of the {fmt(len(sent_ids))} people we sent are on the agency's record ({pct(len(returned), len(sent_ids))})."))

    # 3 · Every returned ID was sent
    extra = returned - sent_ids
    if extra:
        out.append(Finding("ids:extra", "ids", "ALERT", f"{fmt(len(extra))} IDs in the reply were never sent.", len(extra), df[ids.isin(extra)]))
    else:
        out.append(Finding("ids:ok", "ids", "OK", "Every ID in the reply is one we sent."))
    blank = int((ids == "").sum())
    if blank:
        out.append(Finding("ids:blank", "ids", "REVIEW", f"{fmt(blank)} rows have no ID.", None, df[ids == ""]))

    # 4 · The agency's variable and its match flag
    variable = agency.get("variable")
    if variable and variable not in df.columns:
        out.append(Finding("variable:missing", "variable", "ALERT", f"The column {variable}, which we count for this agency, is not in the reply."))
    elif variable:
        counts = df[variable].replace("", "(empty)").value_counts()
        result["variable"] = {
            "column": variable,
            "values": int(len(counts)),
            "top": [{"value": str(v), "rows": int(n), "share": pct(int(n), len(df))} for v, n in counts.head(10).items()],
        }
        out.append(Finding("variable:frequency", "variable", "INFO", f"{variable} has {len(counts)} distinct values; the most common is {counts.index[0]} ({pct(int(counts.iloc[0]), len(df))} of rows)."))
    flag = agency.get("flag_column")
    if flag:
        if flag not in df.columns:
            out.append(Finding("flag:missing", "flag", "ALERT", f"The match flag {flag} is not in the reply."))
        else:
            values = agency["flag_values"]
            bad = ~df[flag].isin(values)
            if bad.any():
                out.append(Finding("flag:empty", "flag", "ALERT", f"{fmt(int(bad.sum()))} rows have no {' or '.join(values)} in {flag}: every row must say whether the person matched.", int(ids[bad].nunique()), df[bad]))
            else:
                out.append(Finding("flag:ok", "flag", "OK", f"Every row has {' or '.join(values)} in {flag}."))

    # Fields we asked for in the request
    fields = agency.get("fields", {})
    requested = request.get("requested_fields", [])
    absent = [f for f in requested if fields.get(f, f) not in df.columns]
    if absent:
        out.append(Finding("fields:missing", "fields", "ALERT", f"{len(absent)} of the {len(requested)} fields we asked for did not arrive: {', '.join(absent)}."))
    elif requested:
        out.append(Finding("fields:ok", "fields", "OK", f"All {len(requested)} fields we asked for arrived."))

    # Columns that came back empty
    echo = agency.get("echo", {})
    for col in df.columns:
        if (df[col] == "").all():
            if col in echo and (sent[echo[col]] == "").all():
                continue  # we sent it empty ourselves
            out.append(Finding(f"empty:{col}", "empty", "REVIEW", f"The column {col} is empty in every row."))

    # Repeated IDs where the agency should send one row per person
    if profile in ("all", "matches_only"):
        counts = ids[ids != ""].value_counts()
        repeated = counts[counts > 1]
        if len(repeated):
            extra_rows = int(repeated.sum() - len(repeated))
            out.append(Finding("duplicates", "duplicates", "REVIEW", f"{plural(len(repeated), 'person appears', 'people appear')} more than once ({plural(extra_rows, 'extra row', 'extra rows')}).", len(repeated), df[ids.isin(repeated.index)]))

    # Data we sent, as it came back, and the agency's own record of the same fact
    ours = sent.rename(columns={c: f"sent__{c}" for c in sent.columns if c != "_id"})
    merged = df.assign(_id=ids).merge(ours, on="_id", how="inner")
    for col, mine in echo.items():
        if col not in df.columns or (df[col] == "").all():
            continue
        got, want = merged[col], merged[f"sent__{mine}"]
        emptied = (got == "") & (want != "")
        if emptied.any():
            n = merged.loc[emptied, "_id"].nunique()
            out.append(Finding(f"echo:{col}:empty", "echo", "REVIEW", f"The agency sent {col} back empty for {fmt(n)} people, though we sent it.", n, merged[emptied]))
        differs = (got != "") & (want != "") & (got.map(norm_date) != want.map(norm_date))
        if differs.any():
            n = merged.loc[differs, "_id"].nunique()
            out.append(Finding(f"echo:{col}:differs", "echo", "REVIEW", f"{col} came back different from what we sent for {fmt(n)} people.", n, merged[differs]))
    for col, mine in agency.get("identity", {}).items():
        if col not in df.columns:
            continue
        got, want = merged[col].map(norm_date), merged[f"sent__{mine}"].map(norm_date)
        differs = (got != "") & (want != "") & (got != want)
        if differs.any():
            people = merged.loc[differs, ["_id"]].assign(got=got[differs], want=want[differs]).drop_duplicates("_id")
            flipped = sum(swapped(g, w) for g, w in zip(people["got"], people["want"]))
            parts = [f"{flipped} with day and month swapped"] if flipped else []
            if len(people) - flipped:
                parts.append(f"{len(people) - flipped} with another date")
            out.append(Finding(f"identity:{col}", "identity", "REVIEW", f"{fmt(len(people))} people have a different {col} in the agency's record than in ours ({', '.join(parts)}).", len(people), merged[differs]))

    # The same value in every row without a match can be filler
    if flag and flag in df.columns:
        no_match = df[df[flag] == agency["flag_values"][-1]]
        skip = {id_col, flag, variable, *echo}
        for col in df.columns:
            vals = no_match[col]
            if col not in skip and len(no_match) >= 5 and (vals != "").all() and vals.nunique() == 1:
                out.append(Finding(f"constant:{col}", "constant", "REVIEW", f"{col} is {vals.iloc[0]} in all {len(no_match)} rows without a match: it may be filler, not data."))

    return result, out


# ----------------------------------------------------------------------------
# The files we sent
# ----------------------------------------------------------------------------

def check_sent_files(sent_dir: Path, applicants: pd.DataFrame, config: dict) -> tuple[dict, list[Finding]]:
    out: list[Finding] = []
    manifest = read_manifest(sent_dir / "hashes.txt") if (sent_dir / "hashes.txt").exists() else {}
    master = set(applicants["id_number"].map(norm_id))
    foreign = set(applicants.loc[applicants["id_type"] != "NID", "id_number"].map(norm_id))
    rows = []
    for name, spec in config.get("sent_files", {}).items():
        path = sent_dir / name
        if not path.exists():
            out.append(Finding(f"sent:{name}:missing", "sent", "PENDING", f"{name} is not in data/sent."))
            continue
        digest = sha256_file(path)
        if manifest.get(name) != digest:
            out.append(Finding(f"sent:{name}:hash", "sent", "ALERT", f"{name} does not match the hash we recorded when we sent it."))
        df = read_table(path)
        ids = df["id_number"].map(norm_id)
        expected = master if spec.get("covers") == "all" else foreign
        stray, missing = set(ids) - master, expected - set(ids)
        rows.append({"file": name, "rows": len(df), "covers": spec.get("covers"), "hash": "OK" if manifest.get(name) == digest else "MISMATCH"})
        if stray or missing:
            near = sum(1 for s in stray if any(edit_distance(s, m) <= 2 for m in missing))
            text = f"{name}: {len(stray)} ID{'s' if len(stray) != 1 else ''} not in the applicant list, and {len(missing)} applicant{'s' if len(missing) != 1 else ''} missing."
            if near:
                text += f" {near} of the stray IDs {'is' if near == 1 else 'are'} 1 or 2 characters away from a missing applicant: probably a typing slip in our file."
            detail = pd.concat([df[ids.isin(stray)].assign(problem="not in the applicant list"), applicants[applicants["id_number"].map(norm_id).isin(missing)].assign(problem="missing from the file")])
            out.append(Finding(f"sent:{name}:ids", "sent", "ALERT", text, len(stray) + len(missing), detail))
        repeated = ids.value_counts()
        if (repeated > 1).any():
            out.append(Finding(f"sent:{name}:repeated", "sent", "REVIEW", f"{name}: {int((repeated > 1).sum())} IDs appear more than once."))
    if not [f for f in out if f.level in ("ALERT", "REVIEW", "PENDING")]:
        out.append(Finding("sent:ok", "sent", "OK", f"The {len(rows)} files we sent match their hashes and the applicant list."))
    return {"files": rows}, out


# ----------------------------------------------------------------------------
# IDs that never move, outputs, reports
# ----------------------------------------------------------------------------

def assign_ids(findings: list[Finding], previous: dict | None, prefix: str) -> None:
    """A finding keeps its ID across runs; new findings take the next free number."""
    known = {f["key"]: f["id"] for f in (previous or {}).get("findings", []) if f.get("id")}
    used = [int(i.rsplit("-", 1)[1]) for i in known.values()]
    nxt = max(used, default=0) + 1
    for f in findings:
        if f.level not in ("ALERT", "REVIEW", "PENDING"):
            continue
        if f.key in known:
            f.id = known[f.key]
        else:
            f.id = f"{prefix}-{nxt:02d}"
            known[f.key] = f.id
            nxt += 1


def write_check(out_dir: Path, result: dict, findings: list[Finding]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    detail = out_dir / "detail"
    if detail.exists():
        shutil.rmtree(detail)
    for f in findings:
        if f.id and f.detail is not None and len(f.detail):
            detail.mkdir(exist_ok=True)
            f.detail.drop(columns=[c for c in f.detail.columns if c.startswith("_")], errors="ignore").to_csv(detail / f"{f.id}.csv", index=False)
    result["findings"] = [f.public() for f in findings]
    write_json(out_dir / "result.json", result)
    decisions.update(
        out_dir / "decisions.csv",
        [{"alert_id": f.id, "level": f.level, "check": CHECKS[f.check], "finding": f.text, "people": "" if f.people is None else f.people} for f in findings if f.id],
    )


def render_report(result: dict, note: str | None, sheet: list[dict]) -> str:
    decided = {r["alert_id"]: r for r in sheet}
    open_rows, other_rows = [], []
    for f in result["findings"]:
        if f.get("id"):
            d = decided.get(f["id"], {})
            status = d.get("decision") or "pending"
            open_rows.append([f["id"], f["level"], f["check"], f["text"], f.get("people", ""), status])
        else:
            other_rows.append([f["check"], f["level"], f["text"]])

    lines = [f"# {result['title']}", ""]
    if result.get("kind") == "reply":
        lines += [
            f"**Reply:** {', '.join(x['name'] for x in result['files'])} · {fmt(result.get('rows', 0))} rows · {fmt(result.get('people', 0))} people  ",
            f"**Profile:** {result['profile']}: the agency {PROFILES[result['profile']]}  ",
            f"**What we sent:** {result['sent_file']} · {fmt(result.get('sent', 0))} people · request {result['request']}",
            "",
        ]
    lines += ["## To decide", ""]
    lines += [md_table(["ID", "Level", "Check", "What we found", "People", "Decision"], open_rows) if open_rows else "Nothing to decide: every check passed.", ""]
    if other_rows:
        lines += ["## Every other check", "", md_table(["Check", "Level", "Result"], other_rows), ""]
    var = result.get("variable")
    if var:
        lines += [f"## {var['column']}: most common values", "", md_table(["Value", "Rows", "Share"], [[t["value"], fmt(t["rows"]), t["share"]] for t in var["top"]]), ""]
    lines += ["## Agent's note", "", note.strip() if note else "_Not written yet. Claude writes it after reading result.json and the agency's letter._", ""]
    lines += [
        "## Trace",
        "",
        f"- Checked on {result['run']['at']} with cross_checks.py {result['run']['version']}.",
        f"- Fingerprint of the inputs: `{result['run']['fingerprint']}`.",
        "- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.",
        "",
    ]
    return "\n".join(lines)


def render_email(result: dict, note: str | None, sheet: list[dict], email: dict) -> str:
    pending = decisions.undecided(sheet)
    alerts = sum(1 for r in pending if r["level"] == "ALERT")
    reviews = len(pending) - alerts
    subject = f"{result['title']}: {alerts} alert{'s' if alerts != 1 else ''}, {reviews} to review" if pending else f"{result['title']}: nothing to decide"
    lines = [
        f"**To:** {', '.join(email.get('to', []))}  ",
        f"**Cc:** {', '.join(email.get('cc', []))}  ",
        f"**Subject:** {subject}",
        "",
        "Hello,",
        "",
        f"We checked {result['what']}.",
        "",
    ]
    if pending:
        lines += ["**To decide** (write your decision in decisions.csv):", ""]
        lines += [f"- {r['alert_id']} · {r['level']} · {r['finding']}" for r in pending]
        lines.append("")
    else:
        lines += ["Every check passed. There is nothing to decide.", ""]
    var = result.get("variable")
    if var:
        top = ", ".join(f"{t['value']} {fmt(t['rows'])} ({t['share']})" for t in var["top"][:5])
        lines += [f"**{var['column']}**, most common values: {top}.", ""]
    if note:
        lines += ["**Agent's note**", "", note.strip(), ""]
    lines += [
        "Attached: the report and decisions.csv. The rows behind each finding stay in the case folder and are not attached, because they hold personal data.",
        "",
        email.get("signature", ""),
        "",
    ]
    return "\n".join(lines)


def write_outputs(out_root: Path, outbox_root: Path, email: dict, personal: set[str] | None = None) -> list[dict]:
    """Rebuilds every report, the outbox and the summary from result.json, note.md and decisions.csv.
    A note that names people (a value from the applicant list or the files we sent) is held back."""
    summary = []
    for folder in sorted(p for p in out_root.iterdir() if (p / "result.json").exists()):
        result = read_json(folder / "result.json")
        note_path = folder / "note.md"
        note = note_path.read_text(encoding="utf-8") if note_path.exists() else None
        note_state = "yes" if note else "not yet"
        named = personal_data_in(note, personal or set()) if note else 0
        if named:
            print(f"held     {folder.name}/note.md names people ({plural(named, 'value', 'values')} from the applicant list). It stays out of the report and the email until it says how many, not who.")
            note, note_state = None, "held back: it names people"
        sheet = decisions.read_csv(folder / "decisions.csv")
        (folder / "report.md").write_text(render_report(result, note, sheet), encoding="utf-8")

        box = outbox_root / folder.name
        if box.exists():
            shutil.rmtree(box)
        (box / "attachments").mkdir(parents=True)
        (box / "email.md").write_text(render_email(result, note, sheet, email), encoding="utf-8")
        shutil.copy(folder / "report.md", box / "attachments" / "report.md")
        shutil.copy(folder / "decisions.csv", box / "attachments" / "decisions.csv")

        pending = decisions.undecided(sheet)
        summary.append({"folder": folder.name, "title": result["title"], "result": result, "sheet": sheet, "pending": pending, "note": note_state})

    rows = []
    for s in summary:
        levels = [f["level"] for f in s["result"]["findings"] if f.get("id")]
        rows.append([f"[{s['title']}]({s['folder']}/report.md)", levels.count("ALERT"), levels.count("REVIEW"), len(s["pending"]), s["note"]])
    open_points = [[r["alert_id"], s["title"], r["level"], r["finding"]] for s in summary for r in s["pending"]]
    lines = [
        "# Cross-checks · summary",
        "",
        "One row per reply, plus the files we sent. Each link opens its report.",
        "",
        md_table(["Reply", "Alerts", "To review", "Waiting for a decision", "Agent's note"], rows),
        "",
        "## Waiting for a decision",
        "",
        md_table(["ID", "Reply", "Level", "What we found"], open_points) if open_points else "Nothing: every alert has a decision.",
        "",
        "## Trace",
        "",
    ]
    lines += [f"- {s['title']}: checked on {s['result']['run']['at']}, inputs `{s['result']['run']['fingerprint']}`." for s in summary]
    lines.append("")
    (out_root / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


# ----------------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------------

def run(root: Path = ROOT, out_root: Path | None = None, outbox_root: Path | None = None, force: bool = False, report_only: bool = False) -> list[dict]:
    config = yaml.safe_load((root / "config" / "agencies.yaml").read_text(encoding="utf-8"))
    out_root = out_root or root / "output" / "cross-checks"
    outbox_root = outbox_root or root / "output" / "outbox"
    out_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone()
    offset = stamp.strftime("%z")
    now = stamp.strftime("%Y-%m-%d %H:%M") + f" UTC{offset[:3]}:{offset[3:]}"

    if not report_only:
        state_path = out_root / "state.json"
        state = read_json(state_path) or {}
        applicants = read_table(root / config["applicants_file"])
        sent_dir = root / "data" / "sent"
        config_text = json.dumps(config, sort_keys=True)

        jobs = []
        for folder in sorted(p for p in (root / "data" / "replies").iterdir() if p.is_dir()):
            req = "-".join(folder.name.split("-")[:2])
            request = yaml.safe_load((root / "data" / "requests" / f"{req}.yaml").read_text(encoding="utf-8"))
            sent_file = request.get("sent_file") or config["default_sent_file"]
            inputs = [p for p in folder.iterdir() if p.is_file()] + [root / "data" / "requests" / f"{req}.yaml", sent_dir / sent_file]
            jobs.append(("reply", folder, req, request, sent_file, inputs))
        jobs.append(("sent", sent_dir, "SENT", {}, "", [p for p in sent_dir.iterdir() if p.is_file()] + [root / config["applicants_file"]]))

        for kind, folder, req, request, sent_file, inputs in jobs:
            name = folder.name if kind == "reply" else "sent-files"
            print_ = fingerprint(inputs, config_text + VERSION)
            out_dir = out_root / name
            if not force and state.get(name) == print_ and (out_dir / "result.json").exists():
                continue
            if kind == "reply":
                agency_key = request["agency"]
                agency = config["agencies"][agency_key]
                sent = read_table(sent_dir / sent_file)
                result, findings = check_reply(folder, agency, request, sent)
                result.update({
                    "kind": "reply",
                    "title": f"{req} · {agency['name']}",
                    "what": f"the {agency['name']}'s reply to request {req}",
                    "request": req,
                    "agency": agency["name"],
                    "profile": agency["profile"],
                    "sent_file": sent_file,
                    "letter": "letter.md" if (folder / "letter.md").exists() else None,
                })
                prefix = f"XC-{req.split('-')[1]}"
            else:
                result, findings = check_sent_files(sent_dir, applicants, config)
                result.update({"kind": "sent", "title": "Files we sent", "what": "the files we sent to the agencies, against the applicant list"})
                prefix = "XC-SENT"
            assign_ids(findings, read_json(out_dir / "result.json"), prefix)
            result["run"] = {"at": now, "version": VERSION, "fingerprint": print_}
            write_check(out_dir, result, findings)
            state[name] = print_
            print(f"checked  {name}: " + ", ".join(f"{f.id} {f.level}" for f in findings if f.id) if any(f.id for f in findings) else f"checked  {name}: nothing to decide")
        write_json(state_path, state)

    personal = personal_values([root / config["applicants_file"], *sorted((root / "data" / "sent").glob("*.csv"))])
    summary = write_outputs(out_root, outbox_root, config.get("email", {}), personal)
    for s in summary:
        print(f"report   {out_root.relative_to(root) if out_root.is_relative_to(root) else out_root}/{s['folder']}/report.md · {len(s['pending'])} waiting for a decision")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="check every reply again, even if nothing changed")
    parser.add_argument("--report-only", action="store_true", help="rebuild the reports, outbox and summary without checking again")
    args = parser.parse_args()
    run(force=args.force, report_only=args.report_only)


if __name__ == "__main__":
    main()
