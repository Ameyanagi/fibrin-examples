"""Double two stereo frames from the promo, rounded to three decimal places."""

import numpy as np

import pulse

# Each row contains the left and right channels at one instant.
stereo = np.array([[0.104, 0.052], [0.110, 0.054]], dtype=np.float64)
print("Before", stereo, sep="\n")

# Write into the original NumPy array. Its shape stays (2, 2).
result = pulse.gain(stereo, 2.0)
print("After", stereo, sep="\n")
assert result is None
np.testing.assert_array_equal(stereo, [[0.208, 0.104], [0.220, 0.108]])

# Keep stereo unchanged by writing the next result into a separate array.
quiet = np.empty_like(stereo)
assert pulse.gain_into(stereo, 0.5, out=quiet) is quiet
np.testing.assert_array_equal(quiet, [[0.104, 0.052], [0.110, 0.054]])
