import random
import zlib

from rolling_checksum_adler import RollingAdler32, adler32


class TestAdler32:
    def test_matches_the_python_standard_library_zlib_implementation(self):
        """The strongest available correctness check for the
        full-buffer checksum: results are compared against
        Python's own battle-tested zlib.adler32, the canonical
        reference implementation of this exact algorithm."""
        rng = random.Random(71)
        for _ in range(100):
            length = rng.randint(0, 500)
            data = bytes(rng.randint(0, 255) for _ in range(length))
            assert adler32(data) == zlib.adler32(data)

    def test_empty_data_matches_the_known_initial_value(self):
        assert adler32(b"") == 1


class TestRollingAdler32:
    def test_rolling_matches_recomputing_from_scratch_at_every_window_position(self):
        """The strongest available correctness check for the
        rolling update: after each O(1) roll, the checksum is
        compared against fully recomputing the checksum of the new
        window from scratch, across many random buffers and window
        sizes - any drift in the incremental formula would surface
        immediately as a mismatch."""
        rng = random.Random(71)
        for _ in range(50):
            buffer_len = rng.randint(5, 300)
            window_len = rng.randint(1, buffer_len)
            buffer = bytes(rng.randint(0, 255) for _ in range(buffer_len))

            rolling = RollingAdler32(buffer[:window_len])
            assert rolling.checksum == adler32(buffer[:window_len])

            for start in range(1, buffer_len - window_len + 1):
                rolling.roll(buffer[start - 1], buffer[start + window_len - 1])
                assert rolling.checksum == adler32(buffer[start:start + window_len])

    def test_rolling_matches_zlib_across_a_long_sliding_window(self):
        buf = bytes(range(256)) * 3
        window = 50
        rolling = RollingAdler32(buf[:window])
        for start in range(1, len(buf) - window + 1):
            rolling.roll(buf[start - 1], buf[start + window - 1])
            assert rolling.checksum == zlib.adler32(buf[start:start + window])
