# rolling-checksum-adler

Adler-32 - built entirely from scratch - is a checksum made of two
running sums over a byte sequence. Its particular appeal for
window-based search (as used in rsync and zlib) is that sliding the
window forward by one byte can be done in O(1), without rescanning
the whole window.

## Decisions worth knowing

- **Both running sums are kept modulo 65521 (a prime), not left
  unbounded**: this keeps both sums fixed at 16 bits each and
  cheap to compute, while using a prime modulus (rather than any
  large number) keeps the modular arithmetic well-behaved for the
  difference-based window updates below.
- **`roll` updates `a` in one step as `a - old_byte + new_byte`,
  and `b` as `b - window_length*old_byte + new_a - 1`**: `a` is a
  plain running sum, so dropping one byte and adding another
  changes it by exactly their difference; `b` is the sum of `a`'s
  partial value at every position in the window, so sliding it
  drops the first partial sum entirely and reduces every remaining
  one by `old_byte`, then adds one new partial sum equal to the
  just-updated `a` - a formula that was worked out algebraically
  and verified, not assumed, since an earlier draft that applied
  the "+1" constant per byte rather than once globally was wrong.

## Usage

```python
from rolling_checksum_adler import adler32, RollingAdler32

adler32(data)  # full-buffer checksum
rolling = RollingAdler32(initial_window)
rolling.roll(old_byte, new_byte)  # O(1) slide
rolling.checksum
```

## Tests

`pytest` (4 tests, including 100 random buffers and 50 random
sliding-window scenarios) plus an end-to-end demo: a rolling-
checksum prefilter finding a 16-byte needle in a 20,000-byte
haystack with almost no full byte comparisons.

- `test_matches_the_python_standard_library_zlib_implementation`
  and `test_rolling_matches_recomputing_from_scratch_at_every_window_position`
  are the strongest available correctness checks - the full-buffer
  checksum is compared against Python's own `zlib.adler32`, and
  every rolling update is compared against fully recomputing the
  checksum of the new window from scratch.

## Known limitations

- Adler-32 is a checksum, not a cryptographic hash - it detects
  accidental corruption and serves well as a fast pre-filter, but
  offers no resistance to a deliberately crafted collision.
- For very short buffers (under ~4 bytes), Adler-32 is known to be
  a weaker checksum than for longer ones; this is a property of the
  algorithm itself, not of this implementation.
