# Wrap Bloodshot with Fibrin

This example makes three functions available from the native `bloodshot._native` module. They are re-exported by `bloodshot`. The scope is the [Celadon study](https://github.com/anomalyco/bloodshot/blob/a4ad8321fb685638162e38f2cd6b572f6c2b6d7e/src/examples/flagship/celadon.blood) and Bloodshot’s frame clock. The renderer, geometry and timeline stay in Blood.

## 1. Pick the Python API

```python
import bloodshot

bloodshot.still("cup.png", frame=57)
assert bloodshot.frame_to_ns(57) == 950_000_000
frames = bloodshot.movie("clip.mp4", start=54, stop=60, width=640, height=360)
assert frames == 6
```

| Python signature | Result |
| --- | --- |
| `still(path, frame=57, width=1920, height=1080)` | Writes a PNG and returns `None` |
| `movie(path, *, start=0, stop=120, width=1920, height=1080)` | Writes a silent MP4 and returns the frame count |
| `frame_to_ns(frame, fps=60)` | Returns the integer frame timestamp in nanoseconds, rounded down |

Pass a string path in an existing directory. Celadon runs at 60 fps, from frame 0 through 119. Movie ranges exclude `stop`. Both dimensions must be even integers between 16 and 7680 inclusive. `frame_to_ns` is independent of the scene and accepts frame rates from 1 to 240. Unsigned conversion and timestamp overflow raise `OverflowError`. Invalid ranges or path suffixes raise `ValueError`. A renderer failure raises `RuntimeError` with the native diagnostic.

## 2. Write the Blood boundary

This is the complete exported function from [still.blood](bridge/src/still.blood).

```rust
namespace pyshot

/// Write a Celadon frame (0–119) to a PNG. Both dimensions must be even.
/// @py(nogil)
pub fn still(path: str, frame: u64 = 57, width: u32 = 1920, height: u32 = 1080)
    needs { std.sys.Fs, ui.WindowHost, bloodshot.Host }
    fails { py.Error } {
    check_path(path, ".png")?
    if frame >= 120 { fail py.value_error("frame must be in 0..119") }
    let (w, h) = (pixels(width)?, pixels(height)?)
    try {
        let scene = bloodshot.celadon.celadon_scene()?
        let spec = scene.spec.with_size_px(w, h)
        let t = bloodshot.frame_to_ns(frame, spec.fps)
        bloodshot.render_still(scene, spec, t, path)?
    } catch { e => fail py.runtime_error(e.detail) }
}
```

- `pub fn` gives Fibrin the types, parameter names and defaults. The doc comment becomes a Python docstring.
- With `explicit = true`, `@py` selects which public functions to export. `nogil` releases the interpreter lock for the native work. Leave it off when a function uses `py.Python`. The short [time conversion](bridge/src/time.blood) stays attached.
- `needs` declares services. Fibrin supplies the system host and the extern services declared by `ui` and `bloodshot`. The [package manifest](bridge/package.blood) grants their capabilities and lists the Linux libraries required for linking.
- [Private validators](bridge/src/validation.blood) check paths and construct Bloodshot’s refined `EvenPx` values before entering the renderer. `fails { py.Error }` makes failure a Python exception.
- The [movie wrapper](bridge/src/movie.blood) uses `@py(signature=...)` to make the range and resolution keyword-only. The native renderer invokes FFmpeg for encoding on Linux.

## 3. Select the module and package

The [project configuration](pyproject.toml) maps a Blood namespace to a Python extension.

```toml
[tool.fibrin]
module-name = "bloodshot._native"
namespace = "pyshot"
manifest-path = "bridge/package.blood"
native-inputs = ["src/**/*.h", "src/**/*.inc", "pkg/ui/linux/**/*.c", "pkg/ui/mac/shaders.metallib"]
toolchain = "0.0.30"
explicit = true
```

`native-inputs` stages files referenced by native includes or embedded data. Blood’s manifests still select which compilation units to build. [The Python package](python/bloodshot/__init__.py) re-exports the native functions. Fibrin generates the extension, its `.pyi` type stub and the `py.typed` marker.

## 4. Build and import

From the examples repository, run `make install`. The build uses [Bloodshot a4ad832](https://github.com/anomalyco/bloodshot/tree/a4ad8321fb685638162e38f2cd6b572f6c2b6d7e), pinned to the same Blood 0.0.30 compiler as Fibrin. [Preparation](scripts/prepare.py) copies the workspace into a build directory, replaces the tools member with the bridge, omits executable entry points and enables position-independent C code. The renderer and scene logic remain unchanged.

The build step shown in the film runs inside this prepared environment with the pinned compiler and wgpu-native paths. For a standard pip environment the essential commands are `fibrin build --release` followed by `pip install dist/*.whl`. [The automation](scripts/build.sh) also uses `--offline` for Blood, requests a source archive and places the results in the repository’s `dist/`. The Makefile installs that exact wheel with uv.

On Linux x86-64 the supplied wheel targets standard CPython 3.11+ and needs compatible host libraries. Use `BLOODSHOT_TRACE=cpu` for CPU tracing and `BLOODSHOT_SPP=2` for a fast preview. For concurrent calls use separate output paths. The tests exercise independent CPU renders from two Python threads.

## 5. Check the result

Run `make check` to compare frames 0, 57 and 119 with an independently built release CLI. Run `make benchmark` for the preview and `make benchmark-full` for the 1080p comparison. [Read the timing method and raw samples](benchmarks/README.md).

Run `make verify-bloodshot` to check the [timestamp calculation](bridge/src/time_tests.blood) in Blood, compare `frame_to_ns` with direct Blood calls and run the Python tests against a freshly built wheel. In the prepared build environment this uses the following command.

```sh
fibrin verify .build/workspace -k 'pyshot.' --binding frame_to_ns --offline --release
```

`-k` selects the wrapper’s Blood tests from the full renderer workspace. The generated cases check timestamps, the default frame rate and Python exceptions for invalid rates and overflow. `still` and `movie` write files and use system services, so the [Python tests](tests/test_bloodshot.py) exercise them with explicit paths, dimensions and frame ranges.
