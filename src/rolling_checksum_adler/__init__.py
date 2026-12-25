"""Adler-32 checksum with O(1) rolling-window updates, built from scratch."""

from .adler32 import RollingAdler32, adler32

__version__ = "0.1.0"

__all__ = ["RollingAdler32", "adler32"]
