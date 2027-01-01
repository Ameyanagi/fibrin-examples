# Fibrin examples

[Fibrin](https://github.com/Ameyanagi/fibrin) turns code written in [Blood](https://github.com/anomalyco/blood), a compiled programming language, into a Python package. You install the package, import it and call a function.

**[Download the example source](https://github.com/Ameyanagi/fibrin-examples/archive/refs/heads/main.zip)** · [Build Bloodshot](#run-the-example-on-linux-x86-64) · [Read the wrapper tutorial](bloodshot-python/README.md) · [Try Pulse with NumPy](pulse/README.md)

## Start with a frame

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

samples = np.array([0.104, 0.052, 0.110], dtype=np.float64)
pulse.gain(samples, 2.0)
print(samples)  # [0.208 0.104 0.22 ]
```

## Run the example on Linux x86-64

The GitHub ZIP contains the source code. Extract it, install [uv](https://docs.astral.sh/uv/) and the [system requirements for building from source](#system-requirements), then open a terminal in the extracted folder. A physical GPU and a display are optional.

```sh
BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 make demo \
  FIBRIN=git+https://github.com/Ameyanagi/fibrin.git@9f34ceb7af440f9896cef22f9d408af336427200
```

This downloads the pinned compiler and renderer, builds the Python package and runs [the two-line example](bloodshot-python/examples/still.py). Open `dist/cup.png`. To try your own call, start `.venv/bin/python` and paste the Python code above.

## Develop and benchmark the examples

For development, place a [Fibrin checkout](https://github.com/Ameyanagi/fibrin) beside the examples folder. The Makefile looks for `wheels/fibrin-*.whl` first, then `../fibrin`. Set `FIBRIN=/path/to/fibrin` or point it to the matching wheel to override the default. This project uses [uv](https://docs.astral.sh/uv/) and GNU Make.

```sh
make showcase
```

The first build downloads pinned inputs, prepares an isolated workspace under `.build/` and installs a release wheel into `.venv/`. It runs the extension tests, exports `dist/cup.png`, compares the CPU preview to Bloodshot’s command line, writes `dist/benchmark.json` and verifies Pulse. The build uses three compiler jobs by default. Set `BLOOD_JOBS` to change this.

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
