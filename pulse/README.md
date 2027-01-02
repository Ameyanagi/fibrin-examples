# Pulse · Change NumPy audio in place

Pulse is the small [Blood](https://github.com/anomalyco/blood) module in the Fibrin promo. It doubles the amplitude of a stereo recording with one Python call. The example uses the first two stereo frames of the clip, rounded to three decimal places.

## Run Pulse on its own

Install [Blood](https://github.com/anomalyco/blood#get-started), Clang 16 or newer, Git and Python 3.11+ with development headers and `venv`. From the root of the [example source](https://github.com/Ameyanagi/fibrin-examples/archive/refs/heads/main.zip), run the following commands. Pulse needs no renderer or GPU.

```sh
cd pulse
blood toolchain install 0.0.30
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy 'git+https://github.com/Ameyanagi/fibrin.git@966a2b5a50920506b1cd5afc381d566b5248fb13'
fibrin verify --bindings --engine both --offline
fibrin develop --offline
python example.py
```

`fibrin develop` builds the native extension and installs it in this environment. [The script](example.py) prints the same four values before and after the call.

```text
Before
[[0.104 0.052]
 [0.11  0.054]]
After
[[0.208 0.104]
 [0.22  0.108]]
```

## What you write in Blood

This is the function in [src/lib.blood](src/lib.blood). `mut` lets the loop write to `x`. Each `f64` is a 64-bit floating-point number. The line above `gain` tells [Fibrin](https://github.com/Ameyanagi/fibrin) to generate a Python wrapper.

```rust
namespace pulse

/// Scale every channel in place.
/// @py(borrow, nd, nogil)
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
result = pulse.gain(stereo, 2.0)
assert result is None
np.testing.assert_array_equal(stereo, [[0.208, 0.104], [0.220, 0.108]])
```

Each row holds the left and right channels at one instant. With `nd`, the wrapper accepts the two-dimensional array directly.

1. The wrapper converts `by` to a double, then requests a writable buffer from `stereo`. It checks for aligned, C-contiguous, native-endian `float64` data.
2. `borrow` passes the address and element count to Blood as `x`. The loop sees four consecutive numbers. NumPy keeps ownership and the two-by-two shape. No sample values are copied.
3. `nogil` lets other Python threads run during the loop. Give Pulse exclusive access to the data, including every alias, until it returns. The wrapper releases the buffer even if a call raises.

## Keep the original recording

The second [Blood function](src/lib.blood) names the destination and the input that determines its shape.

```rust
/// @py(borrow, nd, nogil, out="dest", like="x")
pub fn gain_into(x: [f64], by: f64, mut dest: [f64]) {
    for i in 0..x.len {
        dest[i] = x[i] * by
    }
}
```

Python callers can let Fibrin allocate a result or pass a reusable buffer. Supply a writable, contiguous destination with the same shape and dtype, separate from the input.

```python
quiet = pulse.gain_into(stereo, 0.5)
scratch = np.empty_like(stereo)
assert pulse.gain_into(stereo, 0.5, out=scratch) is scratch
np.testing.assert_array_equal(scratch, quiet)
```

Try `help(pulse.gain_into)` to see the generated contract. The [tests](tests/test_gain.py) cover multichannel audio, `array.array("d")`, empty input, aliasing and incompatible buffers. To try more generated cases, run `fibrin verify --binding gain_into --seed 42 --trials 100 --offline`.
