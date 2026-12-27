"""The made-up data: the same seed always gives the same files."""

import importlib.util
from pathlib import Path

from checks.common import read_table

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("generate", ROOT / "data" / "generate.py")
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def files(root: Path) -> dict[str, Path]:
    """The data files, leaving out the generator itself and Python's bytecode cache."""
    paths = sorted((root / "data").rglob("*")) + sorted((root / "selection" / "input").rglob("*"))
    return {str(p.relative_to(root)): p for p in paths if p.is_file() and p.suffix not in (".py", ".pyc") and "__pycache__" not in p.parts}


def test_two_runs_give_the_same_bytes(tmp_path):
    generate.main(tmp_path / "a")
    generate.main(tmp_path / "b")
    a, b = files(tmp_path / "a"), files(tmp_path / "b")
    assert a.keys() == b.keys()
    assert all(a[k].read_bytes() == b[k].read_bytes() for k in a)


def test_the_committed_data_is_what_the_generator_makes(tmp_path):
    generate.main(tmp_path)
    made, committed = files(tmp_path), files(ROOT)
    assert made.keys() == committed.keys()
    for name, path in made.items():
        if path.suffix == ".xlsx" or name.endswith("hashes.txt") and "REQ-10" in name:
            # Excel bytes depend on the openpyxl version, and so do their hashes: compare the values.
            if path.suffix == ".xlsx":
                assert read_table(path).equals(read_table(committed[name])), name
            continue
        assert path.read_bytes() == committed[name].read_bytes(), name
