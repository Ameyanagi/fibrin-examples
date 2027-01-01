# Pulse · Change NumPy audio in place

Pulse is the small [Blood](https://github.com/anomalyco/blood) module in the Fibrin promo. It doubles the amplitude of a stereo recording with one Python call. The example uses the first two stereo frames of the clip, rounded to three decimal places.

## Run Pulse on its own

Install [Blood](https://github.com/anomalyco/blood#get-started), Clang 16 or newer, Git and Python 3.11+ with development headers and `venv`. From the root of the [example source](https://github.com/Ameyanagi/fibrin-examples/archive/refs/heads/main.zip), run the following commands. Pulse needs no renderer or GPU.

```sh
cd pulse
blood toolchain install 0.0.30
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy 'git+https://github.com/Ameyanagi/fibrin.git@9f34ceb7af440f9896cef22f9d408af336427200'
fibrin develop --offline
python example.py
```

`fibrin develop` builds the native extension and installs it in this environment. [The script](example.py) prints the same four values before and after the call.

```text
Before: [0.104 0.052 0.11  0.054]
After:  [0.208 0.104 0.22  0.108]
```

## What you write in Blood

This is the function in [src/lib.blood](src/lib.blood). `mut` lets the loop write to `x`. Each `f64` is a 64-bit floating-point number. The line above `gain` tells [Fibrin](https://github.com/Ameyanagi/fibrin) to generate a Python wrapper.

```rust
namespace pulse

/// @py(borrow, nogil)
pub fn gain(mut x: [f64], by: f64) {
    for i in 0..x.len {
        x[i] *= by
    }
}
```

## What you call in Python

```python
import numpy as np
import pulse

stereo = np.array([[0.104, 0.052], [0.110, 0.054]], dtype=np.float64)
samples = stereo.reshape(-1)
assert np.shares_memory(samples, stereo)

result = pulse.gain(samples, 2.0)

assert result is None
np.testing.assert_array_equal(stereo, [[0.208, 0.104], [0.220, 0.108]])
```

Each row is a left and right channel pair. For this C-contiguous input, `reshape(-1)` makes a one-dimensional view of the same storage. `flatten()` would make a copy.

1. The wrapper requests a writable buffer from `samples` using Python’s buffer protocol. It checks for one dimension, C-contiguous storage, alignment and native-endian `float64` values. It rejects incompatible inputs.
2. With `borrow`, the wrapper passes the starting address and element count to Blood as `x`. NumPy owns the data throughout. No sample values are copied. The scalar `2.0` becomes `by`.
3. The loop doubles each value in place. When the call returns `None`, both `samples` and `stereo` already show the changes.

`nogil` lets other Python threads run during the loop. Give Pulse exclusive access to this memory until it returns. That includes every view of the array.

To test both Blood engines and the Python wrapper, run `fibrin verify --engine both --offline` from this directory in the active environment. The [tests](tests/test_gain.py) also cover `array.array("d")`, empty input and incompatible buffers.
