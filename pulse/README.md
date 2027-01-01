# Pulse

This is the smaller example in the Fibrin promo. A single native loop scales an existing vector in place. It accepts a writable, one-dimensional, aligned, C-contiguous buffer of native doubles.

```python
from array import array
import pulse

samples = array("d", [0.125, -0.25, 0.375])
pulse.gain(samples, 2.0)
assert samples.tolist() == [0.25, -0.5, 0.75]
```

`borrow` lets the loop work on the caller’s memory. `nogil` lets other Python threads run. Give this call exclusive access to the buffer until it returns, including access via aliases.

Run `make pulse` from the repository root to verify the Blood tests on both engines and run the Python tests with NumPy and `array.array`. To import the module in a shell with Blood 0.0.28 and Fibrin installed, activate the environment, enter this directory, then run `fibrin develop --offline`.
