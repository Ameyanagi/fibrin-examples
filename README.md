# Fibrin examples

[Fibrin](https://github.com/Ameyanagi/fibrin) turns code written in [Blood](https://github.com/anomalyco/blood), a compiled programming language, into a Python package. You install the package, import it and call a function.

**[Download the example source](https://github.com/Ameyanagi/fibrin-examples/archive/refs/heads/main.zip)** · [Build Bloodshot](#run-the-example-on-linux-x86-64) · [Read the wrapper tutorial](bloodshot-python/README.md) · [Try Pulse with NumPy](pulse/README.md)

## Pick a Python call

| Python | What to learn | Run the checks |
| --- | --- | --- |
| [`tickets.count(-3)`](tickets/README.md) | Catch a Blood failure as a Python exception and read its fields | `make tickets` |
| [`pulse.gain(stereo, 2.0)`](pulse/README.md) | Change a two-dimensional NumPy buffer in place or reuse an output array | `make pulse` |
| [`bloodshot.still("cup.png", frame=57)`](bloodshot-python/README.md) | Wrap a renderer, test the result against its CLI and measure the overhead | `make check` |

Tickets and Pulse each have standalone instructions. Both work without the renderer. The Makefile commands use the [development setup](#develop-and-benchmark-the-examples).

With Blood 0.0.30, Git, Clang and Python development headers installed, you can also build both examples directly from the extracted source. Their build requirements point to the tested Fibrin commit. Pip installs the build tools in temporary environments.

```sh
python3 -m venv .demo
.demo/bin/python -m pip install ./tickets ./pulse
.demo/bin/python tickets/book.py
.demo/bin/python pulse/example.py
```

Run `make check-consumers` to build wheels from both source archives and test them in a fresh environment.

## Catch an error in Python

```python
import tickets

try:
    tickets.count(-3)
except tickets.InputError as error:
    print(error)       # Count cannot be negative
    print(error.code)  # -3
```

The [Blood function](tickets/src/tickets.blood) supplies the message and rejected quantity. Fibrin exposes them on a subclass of `ValueError`. Run `help(tickets.count)` to see what the caller can catch.

## Render a frame

[Bloodshot](https://github.com/anomalyco/bloodshot/tree/a4ad8321fb685638162e38f2cd6b572f6c2b6d7e) is a 3D renderer written in Blood. In this example a camera moves around a ceramic cup over 120 frames. Once you’ve installed the example, you can save one frame from Python.

```python
import bloodshot

bloodshot.still("cup.png", frame=57)
```

![Frame 57 of Bloodshot’s Celadon study, a jade ceramic cup with a metallic foot](bloodshot-python/media/cup.png)

[Watch the two-second camera move](bloodshot-python/media/celadon.mp4) · [Read the Blood wrapper](bloodshot-python/bridge/src/still.blood) · [See the measured results](bloodshot-python/benchmarks/README.md)

The cup scene is part of the example. `"cup.png"` names the output file and `frame=57` picks a view. Change it to `frame=119` to see the last frame. The [wrapper](bloodshot-python/bridge/src/still.blood) is a small function that takes those arguments and calls Bloodshot. Fibrin makes it available to Python as `bloodshot.still`.

## Try the soundtrack example

[Pulse](pulse/README.md) doubles the amplitude of a NumPy array in place. [See the Blood loop](pulse/src/lib.blood), [run the Python example](pulse/README.md#run-pulse-on-its-own) or [follow the arguments through the wrapper](pulse/README.md#what-you-call-in-python). Pulse builds independently of Bloodshot.

```python
import numpy as np
import pulse

stereo = np.array([[0.104, 0.052], [0.110, 0.054]], dtype=np.float64)
pulse.gain(stereo, 2.0)
assert stereo[0, 0] == 0.208
```

## Run the example on Linux x86-64

The GitHub ZIP contains the source code. Extract it, install [uv](https://docs.astral.sh/uv/) and the [system requirements for building from source](#system-requirements), then open a terminal in the extracted folder. A physical GPU and a display are optional.

```sh
BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 make demo \
  FIBRIN=git+https://github.com/Ameyanagi/fibrin.git@c7ad42be9f0d6470f4f130660f2df46cb0394c52
```

This downloads the pinned compiler and renderer, builds the Python package and runs [the two-line example](bloodshot-python/examples/still.py). Open `dist/cup.png`. To try your own call, start `.venv/bin/python` and paste the Python code above.

## Develop and benchmark the examples

For development, place a [Fibrin checkout](https://github.com/Ameyanagi/fibrin) beside the examples folder. The Makefile looks for `wheels/fibrin-*.whl` first, then `../fibrin`. Set `FIBRIN=/path/to/fibrin` or point it to the matching wheel to override the default. This project uses [uv](https://docs.astral.sh/uv/) and GNU Make.

```sh
make showcase
```

The first build downloads pinned inputs, prepares an isolated workspace under `.build/` and installs a release wheel into `.venv/`. It runs the extension tests, exports `dist/cup.png`, compares the CPU preview to Bloodshot’s command line and writes `dist/benchmark.json`. It also checks the Python bindings for Pulse, Tickets and Bloodshot’s frame clock against direct Blood calls. The build uses three compiler jobs by default. Set `BLOOD_JOBS` to change this.

To run just `make pulse` or `make tickets` before setting up the renderer, install Blood 0.0.30 with `blood toolchain install 0.0.30`. After `make setup`, these commands reuse the pinned compiler in `.build/`.

| Goal | Command |
| --- | --- |
| Prepare the workspace and toolchain | `make setup` |
| Build and install only the extension | `make install` |
| Write one frame | `make demo` |
| Write all 120 frames | `make movie` |
| Test the API, reference renders and wheel | `make check` |
| Rebuild the source archive in a clean directory | `make check-sdist` |
| Time a 480 × 270 preview | `make benchmark` |
| Time a 1920 × 1080 render | `make benchmark-full` |
| Test the borrowed-array example | `make pulse` |
| Check the message and code of a Blood failure | `make tickets` |
| Verify Bloodshot’s frame conversion against a direct Blood call | `make verify-bloodshot` |
| Package this example and both wheels | `make package` |

After `make install`, try `.venv/bin/python -c 'import bloodshot; help(bloodshot.still)'`. Edit the files in [bridge/src](bloodshot-python/bridge/src), then run `make install` again. Files under `.build/workspace` are replaced on the next prepare.

## Install a locally built kit

Use these steps only if you have `bloodshot-python.zip` from `make package`. That kit contains a `wheels/` directory. For the GitHub source download, [build the example first](#run-the-example-on-linux-x86-64). The included wheel targets standard CPython 3.11 or later on Linux x86-64 with compatible libraries, including FFmpeg 8. See the [runtime requirements](#system-requirements) first.

From the extracted `fibrin-examples` directory, run the following in a fresh virtual environment.

```sh
python3 -m venv .demo
.demo/bin/python -m pip install --no-index wheels/bloodshot_python-*.whl
.demo/bin/python bloodshot-python/examples/timing.py
BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 .demo/bin/python bloodshot-python/examples/still.py
```

Open `cup.png` in that directory. The last command uses two samples per pixel for a quick render. Omit both environment variables for Bloodshot’s automatic renderer selection and the scene’s authored 48 samples per pixel. Running `.demo/bin/python bloodshot-python/examples/movie.py` exports the entire silent movie. It uses the `ffmpeg` executable and may take several minutes.

## System requirements

Tested on Ubuntu 26.04 x86-64. On that system the prebuilt example uses these runtime packages.

```sh
sudo apt-get install -y python3-venv ffmpeg libvulkan1 mesa-vulkan-drivers \
  libwayland-client0 libxcb1 libxcb-randr0 libxkbcommon0 libdbus-1-3 \
  libglu1-mesa libfribidi0 libcairo2 libharfbuzz0b libfontconfig1 \
  libfreetype6 libpng16-16t64 zlib1g
```

Source builds also need development headers. On Ubuntu 26.04 use the following packages.

```sh
sudo apt-get install -y make git curl clang pkg-config python3-dev glslc \
  libvulkan-dev libavcodec-dev libavformat-dev libavutil-dev libswscale-dev \
  libavfilter-dev libswresample-dev libpng-dev zlib1g-dev libcairo2-dev \
  libfreetype-dev libfontconfig-dev libharfbuzz-dev libfribidi-dev \
  libglu1-mesa-dev libicu-dev libwayland-dev libxcb1-dev libxcb-randr0-dev \
  libxkbcommon-dev libdbus-1-dev fonts-dejavu-core
```

If your system uses different shared-library versions, rebuild against your installed libraries. This example targets Linux x86-64. Its native wheel does not claim a manylinux or free-threaded Python ABI.

## Provenance

The [source preparation script](bloodshot-python/scripts/prepare.py) pins Bloodshot, Blood 0.0.30 and wgpu-native v29.0.1.1. Celadon’s scene, camera and material come from [the upstream study](https://github.com/anomalyco/bloodshot/blob/a4ad8321fb685638162e38f2cd6b572f6c2b6d7e/src/examples/flagship/celadon.blood). The checked-in PNG and MP4 came from this extension using Vulkan at the authored settings. Both benchmark reports use CPU tracing. The wheel includes the upstream notices. System libraries and the FFmpeg executable are supplied by the host.
