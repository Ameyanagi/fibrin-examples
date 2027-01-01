# Fibrin examples

**[Bloodshot](bloodshot-python/README.md)** calls a real renderer written in Blood. **[Pulse](pulse/README.md)** shows the smaller case of a numeric loop working on a buffer Python already owns.

## Start with a frame

```python
import bloodshot

bloodshot.still("cup.png", frame=57)
```

![Frame 57 of Bloodshot’s Celadon study, a jade ceramic cup with a metallic foot](bloodshot-python/media/cup.png)

[Watch the two-second camera move](bloodshot-python/media/celadon.mp4) · [Read the Blood wrapper](bloodshot-python/bridge/src/still.blood) · [See the measured results](bloodshot-python/benchmarks/README.md)

The binding exposes the Celadon study from [Bloodshot](https://github.com/anomalyco/bloodshot/tree/7a3ff70e380fd9d62ac6f72aba1c99cf128e4891). It uses Fibrin to load the renderer in CPython. The Python example has no third-party Python runtime dependencies.

## Run the zip on Linux x86-64

The download includes a native wheel built on Ubuntu 26.04 for standard CPython 3.11 or later. Its **Python** ABI is stable. The wheel still depends on compatible Linux libraries, including FFmpeg 8, the font and graphics stack and a Vulkan implementation. See [system requirements](#system-requirements) before installation. A physical GPU and a display are optional.

From the extracted `fibrin-examples` directory, run the following in a fresh virtual environment.

```sh
python3 -m venv .demo
.demo/bin/python -m pip install --no-index wheels/bloodshot_python-*.whl
.demo/bin/python bloodshot-python/examples/timing.py
BLOODSHOT_TRACE=cpu BLOODSHOT_SPP=2 .demo/bin/python bloodshot-python/examples/still.py
```

Open `cup.png` in that directory. The last command uses two samples per pixel for a quick render. Omit both environment variables for Bloodshot’s automatic renderer selection and the scene’s authored 48 samples per pixel. Running `.demo/bin/python bloodshot-python/examples/movie.py` exports the entire silent movie. It uses the `ffmpeg` executable and may take several minutes.

## Build from source

The checkout uses a sibling [Fibrin](https://github.com/Ameyanagi/fibrin) checkout with dependency service resolution and `native-inputs` support. The zip includes the matching Fibrin build wheel in `wheels/`. Set `FIBRIN=/path/to/fibrin` or point it to that wheel to override the default. This project uses [uv](https://docs.astral.sh/uv/) and GNU Make.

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

The [source preparation script](bloodshot-python/scripts/prepare.py) pins Bloodshot, Blood 0.0.28 and wgpu-native v29.0.1.1. Celadon’s scene, camera and material come from [the upstream study](https://github.com/anomalyco/bloodshot/blob/7a3ff70e380fd9d62ac6f72aba1c99cf128e4891/src/examples/flagship/celadon.blood). The checked-in PNG and MP4 came from this extension using Vulkan at the authored settings. Both benchmark reports use CPU tracing. The wheel includes the upstream notices. System libraries and the FFmpeg executable are supplied by the host.
