"""Numbers as they are written, computed on exactly, and rounded once when a result is reported.

A number in a file, such as 0.1 or 10000000.2, is read as the decimal it shows: an integer and a power of
ten. The statistics of a column are formed from these with integers and fractions, so neither the binary
rounding of each value on reading nor the cancellation in a floating-point sum affects them. Each result is
rounded once, to the nearest floating-point number, when it is reported; a result outside the range of
floating-point numbers is reported as such, never as infinity or as zero.

The engine computes only with numbers of at most MAX_LENGTH characters whose power of ten, in scientific
notation, lies between -400 and 400, as in 1.2e400. Every finite floating-point number lies well inside that
range. The bound keeps the exact arithmetic small: a number such as 1e-99999999999 would otherwise make every
other value an integer with billions of digits.
"""
import math
from fractions import Fraction

from .amounts import DECIMAL_MARKS, PATTERNS, separate_marks, thousands_marks

MAX_LENGTH = 100
LARGEST_EXPONENT = 400


def read_decimal(text, number_format):
    """(digits, exponent) for a number written in number_format, so that its value is digits * 10**exponent;
    None if the text is not such a number. The marks around the number follow the rules of the amounts."""
    sign, _, body = separate_marks(text.strip())
    if not sign or not PATTERNS[number_format].fullmatch(body):
        return None
    decimal_mark = DECIMAL_MARKS[number_format]
    plain = ''.join(character for character in body if character not in thousands_marks(decimal_mark))
    mantissa, _, exponent = plain.lower().partition('e')
    whole, _, fraction = mantissa.partition(decimal_mark)
    digits = sign * int(whole + fraction or '0')
    return (digits, int(exponent or '0') - len(fraction)) if digits else (0, 0)


def in_supported_range(reading):
    """Whether the engine computes with this number: zero, or a power of ten from -400 to 400 in scientific
    notation."""
    digits, exponent = reading
    return not digits or -LARGEST_EXPONENT <= exponent + len(str(abs(digits))) - 1 <= LARGEST_EXPONENT


def as_fraction(reading):
    digits, exponent = reading
    return Fraction(digits * 10 ** exponent) if exponent >= 0 else Fraction(digits, 10 ** -exponent)


def to_float(value):
    """(the nearest float, None), or (None, reason) if the value is beyond the range of floats."""
    try:
        result = float(value)  # an exact fraction is converted with a single, correct rounding
    except OverflowError:
        return None, 'too_large_to_represent'
    if result == 0 and value != 0:
        return None, 'too_small_to_represent'
    return result, None


def sqrt_to_float(value):
    """The square root of a fraction that is not negative, correctly rounded, in the form of to_float.

    The integer square root is taken with at least 55 significant bits; if it is not exact, its last bit is
    set, which keeps the rounding to 53 bits correct."""
    if value < 0:
        raise ValueError('A negative number has no square root')
    if value == 0:
        return 0.0, None
    numerator, denominator = value.numerator, value.denominator
    shift = 110 - (numerator.bit_length() - denominator.bit_length())
    shift += shift % 2
    if shift >= 0:
        whole, remainder = divmod(numerator << shift, denominator)
    else:
        whole, remainder = divmod(numerator, denominator << -shift)
    root = math.isqrt(whole)
    if remainder or root * root != whole:
        root |= 1
    return to_float(Fraction(root, 1 << shift // 2) if shift >= 0 else Fraction(root << -shift // 2))
