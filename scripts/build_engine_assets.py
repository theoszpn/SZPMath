"""Builds the Python side of the engine assets in app/public/py.

  deps.zip  SymPy and mpmath, precompiled to .pyc (no sources)
  core.zip  szpmath_core, precompiled to .pyc, plus its data files

Both are put on sys.path in Pyodide and imported with zipimport: nothing is unpacked
and nothing is compiled at start-up, which is what makes the engine start quickly.
The bytecode must come from the same Python minor version as Pyodide's interpreter.

Usage: python scripts/build_engine_assets.py [deps] [core]
"""

from __future__ import annotations

import compileall
import hashlib
import json
import py_compile
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHEELS = ROOT / ".cache" / "wheels"
OUT = ROOT / "app" / "public" / "py"
SKIP_DIRS = {"tests", "benchmarks", "__pycache__"}
DATA_SUFFIXES = {".json"}


def compile_tree(tree: Path) -> None:
    ok = compileall.compile_dir(
        str(tree),
        legacy=True,
        optimize=0,
        quiet=2,
        invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH,
    )
    if not ok:
        raise SystemExit(f"compilation failed in {tree}")


def zip_tree(tree: Path, target: Path) -> dict:
    count = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for file in sorted(tree.rglob("*")):
            if file.is_dir() or SKIP_DIRS & set(file.relative_to(tree).parts):
                continue
            if file.suffix == ".pyc" or file.suffix in DATA_SUFFIXES:
                archive.write(file, file.relative_to(tree).as_posix())
                count += 1
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    print(f"{target.name}: {count} files, {target.stat().st_size / 1e6:.1f} MB")
    return {"file": target.name, "sha256": digest}


def build_deps() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        for wheel in sorted(WHEELS.glob("*.whl")):
            with zipfile.ZipFile(wheel) as archive:
                archive.extractall(tree)
        for junk in list(tree.glob("*.dist-info")) + list(tree.glob("*.data")):
            shutil.rmtree(junk)
        for skipped in [d for d in tree.rglob("*") if d.is_dir() and d.name in SKIP_DIRS]:
            shutil.rmtree(skipped, ignore_errors=True)
        compile_tree(tree)
        return zip_tree(tree, OUT / "deps.zip")


def build_core() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        shutil.copytree(
            ROOT / "core" / "szpmath_core",
            tree / "szpmath_core",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        compile_tree(tree)
        return zip_tree(tree, OUT / "core.zip")


def check_python_matches_pyodide() -> None:
    lock = json.loads((ROOT / "app/public/pyodide/pyodide-lock.json").read_text(encoding="utf-8"))
    expected = ".".join(lock["info"]["python"].split(".")[:2])
    actual = f"{sys.version_info.major}.{sys.version_info.minor}"
    if expected != actual:
        raise SystemExit(
            f"Python {actual} cannot build bytecode for Pyodide's Python {expected}. "
            "Run this script with the matching interpreter (uv run --project core ...)."
        )


def main() -> None:
    targets = sys.argv[1:] or ["deps", "core"]
    check_python_matches_pyodide()
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_file = OUT / "engine.json"
    manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
    manifest["python"] = f"{sys.version_info.major}.{sys.version_info.minor}"
    if "deps" in targets:
        manifest["deps"] = build_deps()
    if "core" in targets:
        manifest["core"] = build_core()
    manifest_file.write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
