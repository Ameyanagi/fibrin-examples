import unittest
from array import array

import numpy as np

import pulse


class GainTests(unittest.TestCase):
    def test_same_buffer(self):
        samples = np.array([0.125, -0.25, 0.375], dtype=np.float64)
        shared = samples.view()
        pointer = samples.ctypes.data
        self.assertIsNone(pulse.gain(samples, 2.0))
        self.assertEqual(pointer, samples.ctypes.data)
        np.testing.assert_array_equal(shared, [0.25, -0.5, 0.75])

    def test_empty_and_non_numpy(self):
        pulse.gain(np.empty(0), 2.0)
        data = array("d", [1, 2, -3])
        pulse.gain(data, by=-0.5)
        self.assertEqual(data.tolist(), [-0.5, -1.0, 1.5])

    def test_rejects_incompatible_buffers(self):
        locked = np.zeros(8)
        locked.flags.writeable = False
        for x in (locked, np.zeros(4, dtype=np.float32), np.zeros(8)[::2], np.zeros((2, 2))):
            with self.subTest(x=x), self.assertRaises((BufferError, TypeError, ValueError)):
                pulse.gain(x, 2.0)
