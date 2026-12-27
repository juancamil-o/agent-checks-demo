"""Code review, step 1: what each script reads and writes, and which version of the code this is.

    python -m checks.review.inventory --code selection --out output/code-review/<date>
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

from ..common import md_table, sha256_file, write_json

READERS = ("read.csv", "readLines", "readRDS", "source")
WRITERS = ("write.csv", "writeLines", "saveRDS")
FILE = re.compile(r"""["']([^"']+\.(?:csv|txt|rds|R))["']""")


def calls(text: str, names: tuple[str, ...]) -> list[str]:
    """File names inside each call to one of `names`, however deep its parentheses go."""
    found = []
    for match in re.finditer(r"\b(" + "|".join(re.escape(n) for n in names) + r")\(", text):
        depth, i = 1, match.end()
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        found += FILE.findall(text[match.end() : i])
    return found


def inventory(code_dir: Path) -> dict:
    scripts = sorted(code_dir.glob("*.R"))
    digest = hashlib.sha256()
    rows = []
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        digest.update(script.name.encode() + b"\0" + text.encode())

        def files(names: tuple[str, ...]) -> list[dict]:
            out = []
            for name in dict.fromkeys(calls(text, names)):
                path = code_dir / name
                out.append({"file": name, "exists": path.exists(), "sha256": sha256_file(path)[:12] if path.exists() else ""})
            return out

        rows.append({"script": script.name, "lines": len(text.splitlines()), "sha256": sha256_file(script)[:12], "reads": files(READERS), "writes": files(WRITERS)})
    return {"code_dir": str(code_dir), "version": digest.hexdigest()[:8], "scripts": rows}


def render(inv: dict) -> str:
    lines = [f"# Inventory · code version `{inv['version']}`", "", "The version is a hash of every R script, so a new delivery of the code gets a new version.", ""]
    rows = [[s["script"], s["lines"], f"`{s['sha256']}`", ", ".join(r["file"] for r in s["reads"]) or "–", ", ".join(w["file"] for w in s["writes"]) or "–"] for s in inv["scripts"]]
    lines += [md_table(["Script", "Lines", "SHA-256", "Reads", "Writes"], rows), ""]
    missing = [f["file"] for s in inv["scripts"] for f in s["reads"] + s["writes"] if not f["exists"]]
    lines += [f"Files named in the code that do not exist: {', '.join(sorted(set(missing)))}." if missing else "Every file the code names exists.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    inv = inventory(args.code)
    args.out.mkdir(parents=True, exist_ok=True)
    write_json(args.out / "inventory.json", inv)
    (args.out / "inventory.md").write_text(render(inv), encoding="utf-8")
    print(f"inventory  {len(inv['scripts'])} scripts · code version {inv['version']} · {args.out / 'inventory.md'}")


if __name__ == "__main__":
    main()
