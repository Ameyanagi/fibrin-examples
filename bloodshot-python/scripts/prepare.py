"""Fetch pinned sources and assemble a private Blood workspace beside the example."""

from __future__ import annotations

import hashlib
import importlib.metadata
import platform
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[1]
BUILD = EXAMPLE.parent / ".build"
UPSTREAM = BUILD / "bloodshot"
WORK = BUILD / "workspace"
REVISION = "7a3ff70e380fd9d62ac6f72aba1c99cf128e4891"
TOOLCHAIN = UPSTREAM / ".toolchain/blood-0.0.28-c3b7430d1"
WGPU = "https://github.com/gfx-rs/wgpu-native/releases/download/v29.0.1.1/wgpu-linux-x86_64-release.zip"
WGPU_HASH = "95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a"


def fetch_bloodshot() -> None:
    if not UPSTREAM.exists():
        with tempfile.TemporaryDirectory(dir=BUILD) as name:
            path = Path(name) / "checkout"
            subprocess.run(["git", "init", "-q", path], check=True)
            subprocess.run(
                [
                    "git",
                    "fetch",
                    "-q",
                    "--depth=1",
                    "https://github.com/anomalyco/bloodshot.git",
                    REVISION,
                ],
                cwd=path,
                check=True,
            )
            subprocess.run(["git", "checkout", "-q", "--detach", REVISION], cwd=path, check=True)
            path.rename(UPSTREAM)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=UPSTREAM, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=UPSTREAM)
    if head != REVISION or dirty:
        raise SystemExit(
            f"Expected clean Bloodshot {REVISION} in {UPSTREAM}. Move it aside to fetch again."
        )
    # This script verifies SHA-256 for the compiler and its matching Blood package snapshot.
    subprocess.run(["scripts/install-toolchain.sh"], cwd=UPSTREAM, check=True)


def fetch_wgpu() -> None:
    archive = BUILD / "wgpu.zip"
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        candidate = archive if archive.exists() else Path(tmp) / "download"
        if candidate != archive:
            subprocess.run(
                ["curl", "-fsSL", "--proto", "=https", "--retry", "3", WGPU, "-o", candidate],
                check=True,
            )
        with candidate.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != WGPU_HASH:
            raise SystemExit(f"Invalid wgpu-native archive. Check and replace {candidate}")
        if candidate != archive:
            candidate.rename(archive)
    with zipfile.ZipFile(archive) as files:
        for name in ("include/webgpu/wgpu.h", "include/webgpu/webgpu.h", "lib/libwgpu_native.a"):
            files.extract(name, BUILD / "wgpu")


def replace_once(path: Path, old: str, new: str) -> None:
    data = path.read_text()
    if data.count(old) != 1:
        raise ValueError(f"Unexpected upstream source in {path}. Check the Bloodshot revision.")
    path.write_text(data.replace(old, new))


def stage_library(work: Path) -> None:
    """Keep the library and Celadon. Omit standalone entry points and compile C as PIC."""
    for name in ("bridge", "python", "examples", "tests", "notices", "benchmarks", "scripts"):
        shutil.copytree(
            EXAMPLE / name, work / name, ignore=shutil.ignore_patterns("__pycache__", "*.so")
        )
    for name in ("pyproject.toml", "README.md"):
        shutil.copyfile(EXAMPLE / name, work / name)
    shutil.copyfile(UPSTREAM / "workspace.blood", work / "workspace.blood")
    replace_once(work / "workspace.blood", '"tools"', '"bridge"')
    shutil.copytree(TOOLCHAIN / "pkg", work / "pkg")
    src = work / "src"
    shutil.copytree(UPSTREAM / "src", src)
    shutil.rmtree(src / "cli")
    (src / "bloodshot_tests.blood").unlink()
    (src / "examples/flagship/copper_relay.blood").unlink()
    scene = src / "examples/flagship/celadon.blood"
    library, main, _ = scene.read_text().partition("\npub fn main()")
    if not main or "pub fn celadon_scene()" not in library:
        raise ValueError("Unexpected Celadon source")
    scene.write_text(library.rstrip() + "\n")
    replace_once(
        src / "package.blood",
        '["src/examples/**/*.blood", "src/cli/*.blood", "src/bloodshot_tests.blood"]',
        '["src/examples/**/*.blood"]',
    )
    for path in (src / "package.blood", work / "pkg/ui/package.blood"):
        before, section, rest = path.read_text().partition("linux: Link {")
        flags = 'c_flags: ["-std=c23",'
        if not section or flags not in rest.partition("}")[0]:
            raise ValueError(f"Missing Linux C flags in {path}")
        path.write_text(before + section + rest.replace(flags, flags + ' "-fPIC",', 1))


def notices(out: Path) -> None:
    for prefix, root in (("bloodshot", UPSTREAM), ("blood", TOOLCHAIN / "bin")):
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md"):
            shutil.copyfile(root / name, out / f"{prefix}-{name}")
    shutil.copyfile(TOOLCHAIN / "bin/UNICODE-LICENSE.txt", out / "blood-UNICODE-LICENSE.txt")
    dist = importlib.metadata.distribution("fibrin")
    license_file = next(path for path in dist.files or [] if path.name == "LICENSE-MIT")
    shutil.copyfile(dist.locate_file(license_file), out / "fibrin-MIT.txt")


def prepare() -> None:
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise SystemExit("The pinned wgpu-native archive targets Linux x86-64.")
    BUILD.mkdir(exist_ok=True)
    fetch_bloodshot()
    fetch_wgpu()
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        work = Path(temp) / "workspace"
        stage_library(work)
        notices(work / "notices")
        if WORK.exists():
            shutil.rmtree(WORK)
        work.rename(WORK)
    print(f"Prepared {WORK}")


if __name__ == "__main__":
    prepare()
