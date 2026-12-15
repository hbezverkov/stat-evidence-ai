"""V3-R-14: numbers are read as the decimals they show, computed on exactly and rounded once when reported.

The references here are independent of the engine's code: Python's decimal module at 60 digits for square
roots, and Fraction built from the text for the values."""
import decimal
import math
import random
import unittest
from fractions import Fraction

import support  # noqa: F401  makes the engine importable
from statevidence.exact_numbers import as_fraction, in_supported_range, read_decimal, sqrt_to_float, to_float


class ReadDecimal(unittest.TestCase):
    def test_numbers_are_read_as_the_decimals_they_show(self):
        cases = (('10000000.1', 'decimal_point', (100000001, -1)), ('1,234.5', 'decimal_point', (12345, -1)),
                 ('1.234,5', 'decimal_comma', (12345, -1)), ('-2.5e-3', 'decimal_point', (-25, -4)),
                 ('(1.5)', 'decimal_point', (-15, -1)), ('$1.5', 'decimal_point', (15, -1)),
                 ('1e400', 'decimal_point', (1, 400)), ('.5', 'decimal_point', (5, -1)),
                 ('5.', 'decimal_point', (5, 0)), ('+7', 'decimal_point', (7, 0)), ('0', 'decimal_comma', (0, 0)),
                 ('1 234 567,25', 'decimal_comma', (123456725, -2)), ('1E+2', 'decimal_point', (1, 2)),
                 ('−3', 'decimal_point', (-3, 0)), ('0.000', 'decimal_point', (0, 0)),
                 ('0e-99999999999', 'decimal_point', (0, 0)))  # zero has one form, whatever its exponent
        for text, number_format, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(read_decimal(text, number_format), expected)

    def test_text_that_is_not_a_number_in_the_format_is_refused(self):
        for text, number_format in (('abc', 'decimal_point'), ('1.2.3', 'decimal_point'), ('1,5', 'decimal_point'),
                                    ('1.5', 'decimal_comma'), ('--1', 'decimal_point'), ('', 'decimal_point'),
                                    ('1e', 'decimal_point'), ('1,23', 'decimal_point')):
            with self.subTest(text=text):
                self.assertIsNone(read_decimal(text, number_format))

    def test_the_shortest_text_of_a_float_gives_its_decimal_value(self):
        generator = random.Random(20261215)
        for _ in range(2000):
            value = generator.uniform(-1e6, 1e6) * 10 ** generator.randint(-30, 30)
            digits, exponent = read_decimal(repr(value), 'decimal_point')
            self.assertEqual(Fraction(digits) * Fraction(10) ** exponent, Fraction(decimal.Decimal(repr(value))))

    def test_only_numbers_of_a_bounded_size_are_computed_with(self):
        for reading, supported in (((0, 0), True), ((1, 400), True), ((1, 401), False), ((12, 399), True), ((10, 400), False),
                                   ((1, -400), True), ((1, -401), False), ((-15, -401), True),
                                   ((-15, -402), False), ((1, -99999999999), False)):
            with self.subTest(reading=reading):
                self.assertEqual(in_supported_range(reading), supported)

    def test_as_fraction(self):
        self.assertEqual(as_fraction((12345, -2)), Fraction(12345, 100))
        self.assertEqual(as_fraction((3, 2)), 300)

    def test_one_decimal_place_is_an_exact_tenth_not_a_binary_approximation(self):
        for reading, expected in (((1, -1), Fraction(1, 10)), ((-3, -1), Fraction(-3, 10)), ((7, 0), Fraction(7)),
                                  ((-25, -4), Fraction(-25, 10000))):
            with self.subTest(reading=reading):
                self.assertEqual(as_fraction(reading), expected)
        self.assertNotEqual(as_fraction((1, -1)), Fraction(0.1))  # 0.1 as a float is not one tenth


class Rounding(unittest.TestCase):
    def test_a_fraction_is_rounded_once_to_the_nearest_float(self):
        self.assertEqual(to_float(Fraction(1, 3)), (1 / 3, None))
        self.assertEqual(to_float(Fraction(0)), (0.0, None))
        self.assertEqual(to_float(Fraction(-7, 2)), (-3.5, None))

    def test_values_beyond_the_range_of_floats_are_reported_not_rounded(self):
        self.assertEqual(to_float(Fraction(10) ** 400), (None, 'too_large_to_represent'))
        self.assertEqual(to_float(-Fraction(10) ** 400), (None, 'too_large_to_represent'))
        self.assertEqual(to_float(Fraction(1, 10 ** 400)), (None, 'too_small_to_represent'))
        self.assertEqual(to_float(Fraction(5, 10 ** 324)), (5e-324, None))  # the smallest float is kept

    def test_negative_values_too_small_for_a_float_are_reported_not_rounded_to_zero(self):
        self.assertEqual(to_float(Fraction(-1, 10 ** 400)), (None, 'too_small_to_represent'))
        self.assertEqual(to_float(Fraction(-5, 10 ** 324)), (-5e-324, None))


class SquareRoot(unittest.TestCase):
    def reference(self, value):
        with decimal.localcontext() as context:
            context.prec = 300
            root = (decimal.Decimal(value.numerator) / decimal.Decimal(value.denominator)).sqrt()
        return float(root)  # converting a decimal to float rounds correctly

    def test_square_roots_are_correctly_rounded(self):
        generator = random.Random(15)
        for _ in range(3000):
            value = Fraction(generator.randint(1, 10 ** generator.randint(1, 40)),
                             generator.randint(1, 10 ** generator.randint(1, 40)))
            self.assertEqual(sqrt_to_float(value), (self.reference(value), None), value)

    def test_exact_squares_and_halfway_cases(self):
        for value, expected in ((Fraction(4), 2.0), (Fraction(1, 4), 0.5), (Fraction(0), 0.0),
                                (Fraction(10 ** 200), 1e100), (Fraction(2), math.sqrt(2)),
                                (Fraction(1, 10 ** 600), 1e-300)):
            with self.subTest(value=value):
                self.assertEqual(sqrt_to_float(value), (expected, None))
        just_above = (Fraction(2 ** 53 + 1) / 2 ** 53) ** 2 + Fraction(1, 2 ** 300)
        self.assertEqual(sqrt_to_float(just_above), (self.reference(just_above), None))

    def test_roots_beyond_the_range_of_floats(self):
        self.assertEqual(sqrt_to_float(Fraction(10) ** 700), (None, 'too_large_to_represent'))
        self.assertEqual(sqrt_to_float(Fraction(10) ** 616), (1e308, None))
        self.assertEqual(sqrt_to_float(Fraction(1, 10 ** 900)), (None, 'too_small_to_represent'))
        self.assertEqual(sqrt_to_float(Fraction(1, 10 ** 646)), (1e-323, None))

    def test_negative_values_have_no_root(self):
        with self.assertRaises(ValueError):
            sqrt_to_float(Fraction(-1))

    def test_every_negative_value_is_refused_with_the_reason(self):
        for value in (Fraction(-1), Fraction(-1, 2), Fraction(-1, 10 ** 30), Fraction(-10 ** 30)):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'negative number has no square root'):
                sqrt_to_float(value)

    def test_an_exact_root_halfway_between_two_floats_is_rounded_to_even(self):
        # Each root is exact and lies exactly midway between two adjacent floats, so it rounds to the one whose
        # last bit is zero; marking an exact root as inexact would push it to the other one.
        for root, below, above, expected in (
                (Fraction(2 ** 53 + 1, 2 ** 53), 1.0, 1.0 + 2 ** -52, 1.0),
                (Fraction(2 ** 53 + 3, 2 ** 53), 1.0 + 2 ** -52, 1.0 + 2 ** -51, 1.0 + 2 ** -51),
                (Fraction((2 ** 53 + 1) * 2 ** 100), 2.0 ** 153, 2.0 ** 153 + 2.0 ** 101, 2.0 ** 153)):
            with self.subTest(root=root):
                self.assertEqual(root, (Fraction(below) + Fraction(above)) / 2)
                self.assertEqual(sqrt_to_float(root ** 2), (expected, None))
                self.assertEqual(self.reference(root ** 2), expected)


if __name__ == '__main__':
    unittest.main()
