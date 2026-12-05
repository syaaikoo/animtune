import math
import unittest

from animtune.validation import (
    ValidationError,
    parse_bool,
    validate_factor,
    validate_threads,
)


class ValidateFactorTests(unittest.TestCase):
    def test_accepts_valid_values(self):
        self.assertEqual(validate_factor(1), 1.0)
        self.assertEqual(validate_factor("7"), 7.0)
        self.assertEqual(validate_factor(0.1), 0.1)
        self.assertEqual(validate_factor(50), 50.0)

    def test_rounds_to_three_decimals(self):
        self.assertEqual(validate_factor("1.23456"), 1.235)

    def test_rejects_out_of_range(self):
        with self.assertRaises(ValidationError):
            validate_factor(0.09)
        with self.assertRaises(ValidationError):
            validate_factor(50.01)

    def test_rejects_non_finite_values(self):
        with self.assertRaises(ValidationError):
            validate_factor(math.nan)
        with self.assertRaises(ValidationError):
            validate_factor(math.inf)

    def test_rejects_garbage(self):
        with self.assertRaises(ValidationError):
            validate_factor("slow")


class ValidateThreadsTests(unittest.TestCase):
    def test_accepts_range(self):
        self.assertEqual(validate_threads(0), 0)
        self.assertEqual(validate_threads("4"), 4)
        self.assertEqual(validate_threads(32), 32)

    def test_rejects_out_of_range(self):
        with self.assertRaises(ValidationError):
            validate_threads(-1)
        with self.assertRaises(ValidationError):
            validate_threads(33)
        with self.assertRaises(ValidationError):
            validate_threads("many")


class ParseBoolTests(unittest.TestCase):
    def test_truthy(self):
        for value in (True, "true", "yes", "on", "1", "ya"):
            self.assertTrue(parse_bool(value), value)

    def test_falsey(self):
        for value in (False, "false", "no", "off", "0", "tidak"):
            self.assertFalse(parse_bool(value), value)

    def test_rejects_other_values(self):
        with self.assertRaises(ValidationError):
            parse_bool("maybe")


if __name__ == "__main__":
    unittest.main()
