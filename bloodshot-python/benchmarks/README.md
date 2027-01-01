# What does the Python call cost?

We measured two different workloads. A frame render includes scene construction, tracing, encoding and writing the PNG. A separate timestamp conversion measures a small native call, including argument conversion, validation, computation and the return to Python.

## Celadon, frame 57

| Entry point | Preview · 480 × 270 · 2 spp | Full HD · 1920 × 1080 · 48 spp |
| --- | ---: | ---: |
| Python, already imported | **123.1 ms** | 13.08 s |
| New Python process and import | 210.7 ms | 13.31 s |
| New Bloodshot CLI process | 217.9 ms | 13.07 s |
| Timed renders per method | 12 | 6 |
| Identical decoded RGBA images, including warmups | 39 of 39 | 21 of 21 |

These are medians from a Ryzen 9 7940HS with 16 logical CPUs, Linux x86-64, CPython 3.14.4, Blood 0.0.28, Clang 21.1.8 and Fibrin 0.1.0a1. Both builds target `BLOOD_CPU=generic` in release mode. Samples per pixel (spp) are identical across methods within each column. All three use CPU tracing, the original Celadon scene, the same frame time and the same output path.

An open Python session can reuse process state. The other paths include process startup and exit. The preview difference does not isolate binding overhead. At full resolution the median CLI and already-imported Python times differed by about 16 ms over 13 seconds, inside the observed variation. The measurements give a point of reference for this machine and scene.

## One small native call

```python
import bloodshot

assert bloodshot.frame_to_ns(57) == 950_000_000
```

The preview benchmark session measured **88.3 ns per call**. This is the median of nine runs of one million calls after 10,000 warmup calls. The expression includes the module attribute lookup, Python-to-Blood conversion and checked frame arithmetic. It excludes import, file I/O and rendering. The assertion above is a correctness check outside the timed loop. The separate full-resolution session measured 90.9 ns per call.

## Reproduce

Run from the repository root.

```sh
make benchmark
make benchmark-full
```

[The runner](run.py) warms up each route once, alternates through all six orders, and uses `perf_counter_ns` for wall time. It removes the prior file before timing. After timing, it decodes each PNG, checks size and format and compares the SHA-256 of the RGBA pixels against the first image. It stops on the first mismatch. The comparison uses the upstream CLI built directly from its unmodified checkout. The Python wheel calls the engine in process.

Results go to `dist/benchmark.json` and `dist/benchmark-full.json`. The snapshots used in the film remain in [preview.json](results/preview.json) and [full.json](results/full.json). Each records all samples, dimensions, settings, source revisions and the digest of the matching pixels.
