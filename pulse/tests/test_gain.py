import runpy
import unittest
from array import array
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np

import pulse


class GainTests(unittest.TestCase):
    def test_promo_example(self):
        with redirect_stdout(StringIO()):
            demo = runpy.run_path(str(Path(__file__).resolve().parents[1] / "example.py"))
        self.assertIsNone(demo["result"])
        self.assertFalse(np.shares_memory(demo["quiet"], demo["stereo"]))
        np.testing.assert_array_equal(demo["stereo"], [[0.208, 0.104], [0.220, 0.108]])

    def test_multichannel_and_reusable_destination(self):
        x = np.arange(24, dtype=np.float64).reshape(3, 4, 2)
        original = x.copy()
        dest = np.empty_like(x)
        self.assertIs(pulse.gain_into(x, 2, out=dest), dest)
        np.testing.assert_array_equal(dest, original * 2)
        fresh = pulse.gain_into(x, 3)
        self.assertFalse(np.shares_memory(x, fresh))
        np.testing.assert_array_equal(fresh, original * 3)
        np.testing.assert_array_equal(x, original)
        with self.assertRaises(BufferError):
            pulse.gain_into(x, 2, out=x)
        with self.assertRaises(ValueError):
            pulse.gain_into(x, 2, out=dest.reshape(-1))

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
        unaligned = np.ndarray(4, dtype=np.float64, buffer=bytearray(33), offset=1)
        swapped = np.zeros(4, dtype=np.dtype(np.float64).newbyteorder("S"))
        for x in (
            locked,
            np.zeros(4, dtype=np.float32),
            np.zeros(8)[::2],
            np.zeros((2, 2)).T,
            unaligned,
            swapped,
        ):
            with self.subTest(x=x), self.assertRaises((BufferError, TypeError, ValueError)):
                pulse.gain(x, 2.0)
