"""Compare the same Celadon render through three entry points. Verify every image."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import itertools
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import timeit
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / ".build"
CLI = BUILD / "celadon"
FRAME = 57
CASES = {"preview": (480, 270, 2), "full": (1920, 1080, 48)}
REPEAT = 9
CALLS = 1_000_000
PATHS = ("python", "cli", "fresh_python")


def revision(path: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=path).strip()


def system() -> dict:
    cpu = next(
        line.split(":", 1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines()
        if line.startswith("model name")
    )
    return {
        "cpu": cpu,
        "logical_cpus": len(os.sched_getaffinity(0)),
        "os": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "fibrin": importlib.metadata.version("fibrin"),
        "bloodshot_python": importlib.metadata.version("bloodshot-python"),
        "bloodshot": revision(BUILD / "bloodshot"),
        "blood": (BUILD / "bloodshot/scripts/BLOOD_SHA").read_text().strip(),
        "compiler": subprocess.check_output(["clang", "--version"], text=True).splitlines()[0],
        "build": "release, BLOOD_CPU=generic",
    }


def digest(path: Path, size: tuple[int, int]) -> str:
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != size:
            raise ValueError(f"Unexpected output at {path}")
        return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def summary(times: list[float]) -> dict:
    return {
        "median": statistics.median(times),
        "min": min(times),
        "max": max(times),
        "samples": times,
    }


def render_case(name: str, rounds: int) -> dict:
    width, height, spp = CASES[name]
    os.environ["BLOODSHOT_SPP"] = str(spp)
    import bloodshot

    # Cycle through every order so no path systematically runs first or last.
    orders = itertools.cycle(itertools.permutations(PATHS))
    timings: dict[str, list[float]] = {name: [] for name in PATHS}
    expected = None
    with tempfile.TemporaryDirectory(dir=BUILD) as folder:
        path = Path(folder) / "cup.png"
        file = str(path)
        cli = [str(CLI), "--still", file, "--at", f"f{FRAME}", "--size", f"{width}x{height}"]
        fresh = [
            sys.executable,
            "-I",
            "-c",
            (
                f"import sys, bloodshot; bloodshot.still(sys.argv[1], frame={FRAME}, "
                f"width={width}, height={height})"
            ),
            file,
        ]

        def run(route: str) -> float:
            nonlocal expected
            path.unlink(missing_ok=True)
            start = time.perf_counter_ns()
            if route == "python":
                bloodshot.still(file, frame=FRAME, width=width, height=height)
            else:
                subprocess.run(
                    cli if route == "cli" else fresh, check=True, stdout=subprocess.DEVNULL
                )
            duration_ms = (time.perf_counter_ns() - start) / 1e6
            # PNG decoding, hashing and cleanup stay outside the timed interval.
            pixels = digest(path, (width, height))
            if expected is None:
                expected = pixels
            elif expected != pixels:
                raise ValueError(f"RGBA differs via {route} for {name}: {pixels} != {expected}")
            return duration_ms

        for route in PATHS:
            run(route)
        for i in range(rounds):
            for route in next(orders):
                timings[route].append(run(route))
            print(f"{name} {i + 1}/{rounds}", flush=True)
    return {
        "width": width,
        "height": height,
        "spp": spp,
        "frame": FRAME,
        "renderer": "cpu",
        "warmups_per_path": 1,
        "rounds": rounds,
        "checked_images": (rounds + 1) * len(PATHS),
        "rgba_sha256": expected,
        "ms": {key: summary(times) for key, times in timings.items()},
    }


def tiny_call() -> dict:
    import bloodshot

    if bloodshot.frame_to_ns(FRAME) != 950_000_000:
        raise ValueError("Unexpected frame timestamp")
    statement = "bloodshot.frame_to_ns(57)"
    timer = timeit.Timer(statement, globals={"bloodshot": bloodshot})
    timer.timeit(number=10_000)
    samples = [duration * 1e9 / CALLS for duration in timer.repeat(REPEAT, CALLS)]
    return {"expression": statement, "calls_per_sample": CALLS, "ns": summary(samples)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/benchmark.json")
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument(
        "--case", choices=CASES, default="preview", help="full uses 1080p at 48 spp"
    )
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    if not CLI.is_file():
        parser.error("Build the reference CLI with 'make .build/celadon'.")
    for key in list(os.environ):
        if key.startswith("BLOODSHOT_") or key == "DISPLAY":
            os.environ.pop(key)
    os.environ["BLOODSHOT_TRACE"] = "cpu"
    data = render_case(args.case, args.rounds)
    report = {"system": system(), "render": {args.case: data}}
    for path, timing in data["ms"].items():
        print(f"{args.case} / {path:<12} {timing['median']:8.2f} ms")
    print(f"All {data['checked_images']} RGBA images match.")
    call = report["call"] = tiny_call()
    print(f"{call['expression']}   {call['ns']['median']:.1f} ns/call")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
