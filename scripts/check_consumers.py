"""Exercise both small examples as downloaded sources and ordinary Python wheels."""

import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = """
import importlib.util
import numpy as np
import pulse
import tickets

assert importlib.util.find_spec("fibrin") is None
x = np.array([[0.25, -0.5]])
np.testing.assert_array_equal(pulse.gain_into(x, 2), [[0.5, -1.0]])
try:
    tickets.count(-3)
except tickets.InputError as error:
    assert error.code == -3
else:
    raise AssertionError("expected tickets.InputError")
"""


def main():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for name in ("tickets", "pulse"):
            # build first creates an sdist, then builds the wheel from that archive.
            subprocess.run(
                [sys.executable, "-m", "build", "--outdir", work, ROOT / name],
                cwd=work,
                check=True,
            )
        venv.create(work / "runtime", with_pip=True)
        python = work / "runtime/bin/python"
        subprocess.run([python, "-m", "pip", "install", *work.glob("*.whl")], cwd=work, check=True)
        subprocess.run([python, "-I", "-c", SMOKE], cwd=work, check=True)


if __name__ == "__main__":
    main()
