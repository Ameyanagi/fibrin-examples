"""Double two stereo frames from the promo, rounded to three decimal places."""

import numpy as np

import pulse

# Each row contains the left and right channels at one instant.
stereo = np.array([[0.104, 0.052], [0.110, 0.054]], dtype=np.float64)
samples = stereo.reshape(-1)
assert np.shares_memory(samples, stereo)

print("Before:", samples)
result = pulse.gain(samples, 2.0)
print("After: ", samples)

assert result is None
np.testing.assert_array_equal(stereo, [[0.208, 0.104], [0.220, 0.108]])
