import unittest

import tickets


class TicketTests(unittest.TestCase):
    def test_python_help_lists_the_error_details(self):
        self.assertIn("InputError", tickets.count.__doc__)
        self.assertIn("code", tickets.count.__doc__)

    def test_python_conversion_happens_before_validation(self):
        with self.assertRaises(TypeError):
            tickets.count(True)
        with self.assertRaises(OverflowError):
            tickets.count(2**63)

    def test_success(self):
        for number in (0, 3, 2**63 - 1):
            self.assertEqual(tickets.count(number), number)

    def test_rejected_number(self):
        for number in (-3, -11, -(2**63)):
            with self.assertRaises(ValueError) as caught:
                tickets.count(number)
            error = caught.exception
            self.assertIs(type(error), tickets.InputError)
            self.assertEqual(str(error), "Count cannot be negative")
            self.assertIs(type(error.code), int)
            self.assertEqual(error.code, number)
