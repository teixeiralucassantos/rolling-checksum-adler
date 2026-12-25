"""Adler-32 - built from scratch - is a checksum made of two
running sums over a byte sequence: `a`, the sum of every byte plus
one, and `b`, the running sum of `a` after each byte is added. Its
particular appeal for window-based search (as used in rsync and
zlib) is that sliding the window forward by one byte - dropping the
oldest byte and adding a new one - can be done in O(1), without
rescanning the whole window, which is exactly what a byte-by-byte
search over a long buffer needs to stay fast.

## Why both running sums are kept modulo 65521 (the largest prime
below 65536) rather than left to grow without bound

Computing the checksum of a long buffer one byte at a time would
let `a` and `b` grow arbitrarily large if they were never reduced,
eventually requiring big-integer arithmetic that defeats the point
of a cheap, fixed-size checksum. Reducing modulo a fixed prime after
every byte keeps both sums bounded to 16 bits each, cheap to compute
and to pack into a single 32-bit checksum, while 65521 being prime
(not just "a large number") is what keeps the modular arithmetic
well-behaved for the kind of difference-based window updates
described next - a non-prime modulus can introduce unwanted shared
factors between the modulus and byte values that make certain
differences behave inconsistently.

## Why `roll` updates `a` in one step as `a - old_byte + new_byte`,
and `b` as `b - window_length * old_byte + new_a - 1`, rather than
removing the old byte and adding the new one as two separate,
independently-modular steps

`a` is a plain running sum (plus the constant 1 from initialization),
so dropping one byte and adding another changes the total by exactly
`new_byte - old_byte`, in a single step - there's no intermediate
state that needs representing on its own. `b` is the sum, over every
position in the window, of `a`'s partial value at that position;
sliding the window drops the very first partial sum entirely (which
included the constant 1 and the old byte once) and reduces every one
of the remaining `window_length - 1` partial sums by `old_byte`
(since each of them had included it), then adds one new partial sum
equal to the just-updated `a`. Working through that bookkeeping
algebraically collapses to exactly `b - window_length*old_byte +
new_a - 1`: computing it any other way (such as updating for the
removal and the addition as two separately-reduced modular steps)
risks subtracting the constant 1 or `old_byte`'s window-wide
contribution more or fewer times than the definition of `b` actually
requires.
"""

from __future__ import annotations

__all__ = ["adler32", "RollingAdler32"]

_MODULUS = 65521


def adler32(data):
    """Computes the Adler-32 checksum of `data` (bytes) from
    scratch, in one pass."""
    a, b = 1, 0
    for byte in data:
        a = (a + byte) % _MODULUS
        b = (b + a) % _MODULUS
    return (b << 16) | a


class RollingAdler32:
    """An Adler-32 checksum over a sliding window, supporting O(1)
    updates as the window slides forward by one byte at a time."""

    def __init__(self, initial_window: bytes):
        self._window_length = len(initial_window)
        self._a, self._b = 1, 0
        for byte in initial_window:
            self._a = (self._a + byte) % _MODULUS
            self._b = (self._b + self._a) % _MODULUS

    @property
    def checksum(self):
        return (self._b << 16) | self._a

    def roll(self, old_byte, new_byte):
        """Slides the window forward by one byte: removes
        `old_byte` from the front and adds `new_byte` at the back,
        in O(1)."""
        new_a = (self._a - old_byte + new_byte) % _MODULUS
        new_b = (self._b - self._window_length * old_byte + new_a - 1) % _MODULUS
        self._a = new_a
        self._b = new_b
