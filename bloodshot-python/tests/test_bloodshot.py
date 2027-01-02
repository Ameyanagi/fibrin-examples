"""Exercise the installed native module without importing from a build directory."""

from __future__ import annotations

import inspect
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image

os.environ["BLOODSHOT_TRACE"] = "cpu"
os.environ["BLOODSHOT_SPP"] = "2"

import bloodshot

CLI = Path(os.environ.get("BLOODSHOT_CLI", Path(__file__).resolve().parents[2] / ".build/celadon"))


def test_api_and_typing():
    assert set(bloodshot.__all__) == {"still", "movie", "frame_to_ns"}
    assert inspect.isbuiltin(bloodshot.still)
    assert str(inspect.signature(bloodshot.still)) == "(path, frame=57, width=1920, height=1080)"
    assert str(inspect.signature(bloodshot.movie)) == (
        "(path, *, start=0, stop=120, width=1920, height=1080)"
    )
    assert str(inspect.signature(bloodshot.frame_to_ns)) == "(frame, fps=60)"
    pkg = Path(bloodshot.__file__).parent
    assert (pkg / "py.typed").exists()
    stub = (pkg / "_native.pyi").read_text()
    for name in bloodshot.__all__:
        assert f"def {name}(" in stub


@pytest.mark.parametrize("fps", [1, 24, 30, 60, 120, 240])
def test_exact_timestamps_and_last_representable_frame(fps):
    last = (2**64 * fps - 1) // 1_000_000_000
    for i in (0, 1, 57, 119, 10_000_000, last):
        assert bloodshot.frame_to_ns(i, fps=fps) == i * 1_000_000_000 // fps
    with pytest.raises(OverflowError, match="timestamp"):
        bloodshot.frame_to_ns(last + 1, fps)


@pytest.mark.parametrize("fps", [0, 241])
def test_invalid_rate(fps):
    with pytest.raises(ValueError, match="fps"):
        bloodshot.frame_to_ns(1, fps)


@pytest.mark.parametrize("frame", [-1, 2**64])
def test_unsigned_conversion(frame):
    with pytest.raises(OverflowError):
        bloodshot.frame_to_ns(frame)


@pytest.mark.parametrize("frame", [0, 57, 119])
def test_still_matches_cli(tmp_path, frame):
    ours = tmp_path / "お茶 cup.png"
    expected = tmp_path / "reference.png"
    assert bloodshot.still(str(ours), frame=frame, width=320, height=180) is None
    with Image.open(ours) as image:
        assert image.format == "PNG" and image.size == (320, 180)
        pixels = image.convert("RGBA")
        assert pixels.getextrema()[1][1] - pixels.getextrema()[1][0] > 50
    if "BLOODSHOT_CLI" in os.environ or CLI.is_file():
        subprocess.run(
            [CLI, "--still", expected, "--at", f"f{frame}", "--size", "320x180"], check=True
        )
        with Image.open(expected) as image:
            assert pixels.tobytes() == image.convert("RGBA").tobytes()


def test_still_does_not_need_the_cli_or_compiler(tmp_path):
    # The verifier unpacks a fresh wheel outside site-packages. Pass that same
    # import root to the isolated process, even when an older wheel is installed.
    root = Path(bloodshot.__file__).resolve().parent.parent
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); "
        'import bloodshot; bloodshot.still("cup.png", width=160, height=90); '
        "assert bloodshot.frame_to_ns(57) == 950000000"
    )
    subprocess.run(
        [sys.executable, "-I", "-c", code, str(root)],
        cwd=tmp_path,
        check=True,
        env={"PATH": "", "HOME": str(tmp_path), "BLOODSHOT_TRACE": "cpu", "BLOODSHOT_SPP": "1"},
    )
    with Image.open(tmp_path / "cup.png") as image:
        assert image.size == (160, 90)


def test_threads_with_independent_outputs(tmp_path):
    def render(index):
        path = tmp_path / f"take-{index}.png"
        bloodshot.still(str(path), frame=(index % 2) * 95, width=160, height=90)
        with Image.open(path) as image:
            return image.convert("RGBA").tobytes()

    expected = [render(i) for i in range(2)]
    assert expected[0] != expected[1]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(render, range(2, 6))) == expected * 2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"frame": 120},
        {"frame": 2**64 - 1},
        {"width": 15},
        {"width": 17},
        {"width": 7682},
        {"height": 0},
        {"height": 271},
        {"height": 7682},
    ],
)
def test_bad_still_arguments(tmp_path, kwargs):
    output = tmp_path / "cup.png"
    with pytest.raises(ValueError):
        bloodshot.still(str(output), **kwargs)
    assert not output.exists()


@pytest.mark.parametrize("name", ["", "no-extension", "clip.mp4", "still.png\x00.png"])
def test_bad_path(tmp_path, name):
    with pytest.raises(ValueError):
        bloodshot.still(str(tmp_path / name))
    assert not list(tmp_path.iterdir())


def test_error_from_renderer(tmp_path):
    with pytest.raises(RuntimeError, match="PNG"):
        bloodshot.still(str(tmp_path / "absent/cup.png"), width=160, height=90)


@pytest.mark.parametrize("start,stop", [(0, 0), (13, 12), (0, 121), (120, 121)])
def test_bad_movie_range(tmp_path, start, stop):
    with pytest.raises(ValueError, match="start"):
        bloodshot.movie(str(tmp_path / "clip.mp4"), start=start, stop=stop)
    assert not list(tmp_path.iterdir())


def test_movie(tmp_path):
    path = tmp_path / "clip.mp4"
    assert bloodshot.movie(str(path), start=56, stop=59, width=320, height=180) == 3
    streams = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                path,
            ]
        )
    )["streams"]
    assert len(streams) == 1
    video = streams[0]
    assert (video["width"], video["height"], video["nb_read_frames"]) == (320, 180, "3")
    assert video["avg_frame_rate"] == "60/1"
    assert video["codec_name"] == "h264"
