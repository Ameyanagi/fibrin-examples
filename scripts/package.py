"""Create a self-contained handoff with sample code, timings and prebuilt wheels."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "dist/bloodshot-python.zip"


def builder(project: Path) -> Path:
    if project.is_file():
        wheel = project
    else:
        name = f"fibrin-{metadata.version('fibrin')}-py3-none-any.whl"
        wheel = project / "dist" / name
        if not wheel.is_file():
            dest = ROOT / ".build/kit"
            subprocess.run(["uv", "build", "--wheel", project, "--out-dir", dest], check=True)
            wheel = dest / name
    # A stale wheel with the same alpha version can lack the manifest support.
    installed = metadata.distribution("fibrin")
    with ZipFile(wheel) as bundle:
        names = {name for name in bundle.namelist() if name.startswith("fibrin/")}
        files = {
            path.as_posix(): path.locate()
            for path in installed.files or []
            if path.parts[0] == "fibrin" and path.suffix != ".pyc"
        }
        if (
            not names
            or names != set(files)
            or any(bundle.read(name) != path.read_bytes() for name, path in files.items())
        ):
            raise ValueError(f"Rebuild {wheel} to match the installed Fibrin package")
    return wheel


def inputs():
    for name in ("Makefile", "README.md", "pyproject.toml", "uv.lock", ".gitignore"):
        yield ROOT / name
    for parent in ("bloodshot-python", "pulse", "tickets", "scripts"):
        for path in sorted((ROOT / parent).rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            if any(
                part.startswith(".") or part in ("dist", "build", "__pycache__")
                for part in path.relative_to(ROOT).parts
            ):
                continue
            if path.suffix in {
                ".py",
                ".sh",
                ".toml",
                ".blood",
                ".lock",
                ".md",
                ".json",
                ".txt",
            } or (path.parent.name in {"media", "notices"}):
                yield path


def package(project: Path, native: Path) -> None:
    files = {p.relative_to(ROOT).as_posix(): p for p in inputs()}
    for path in (builder(project), native):
        files["wheels/" + path.name] = path
    sums = []
    part = DEST.with_suffix(".tmp")
    with ZipFile(part, "w") as out:
        for name, path in sorted(files.items()):
            entry = ZipInfo(f"fibrin-examples/{name}")
            entry.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
            entry.compress_type = (
                ZIP_STORED if path.suffix in (".whl", ".png", ".mp4") else ZIP_DEFLATED
            )
            data = path.read_bytes()
            out.writestr(entry, data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        out.writestr(ZipInfo("fibrin-examples/SHA256SUMS"), "".join(sums))
    with ZipFile(part) as bundle:
        if bundle.testzip() is not None:
            raise ValueError("Broken example archive")
    part.replace(DEST)
    print(DEST)


if __name__ == "__main__":
    package(Path(sys.argv[1]), Path(sys.argv[2]))
