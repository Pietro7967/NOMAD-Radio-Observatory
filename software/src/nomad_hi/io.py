"""Reading raw I/Q recordings.

Supported format: ``.cu8`` as written by ``rtl_sdr`` (interleaved unsigned 8-bit
I,Q samples, offset binary: value 127.5 is zero).
"""
from __future__ import annotations

import numpy as np


def cu8_to_complex(raw: np.ndarray) -> np.ndarray:
    """Convert an interleaved uint8 I/Q array to complex64 in [-1, 1]."""
    if raw.size % 2:
        raw = raw[:-1]
    f = (raw.astype(np.float32) - 127.5) / 127.5
    return f[0::2] + 1j * f[1::2]


def iter_cu8_blocks(path, block_samples: int = 2**22, hasher=None):
    """Yield consecutive complex blocks from a .cu8 file (memory friendly).

    If ``hasher`` is supplied, feed it each raw byte block as it is read.
    """
    n_bytes = 2 * block_samples
    with open(path, "rb") as fh:
        while True:
            raw = np.fromfile(fh, dtype=np.uint8, count=n_bytes)
            if raw.size < 2:
                break
            if hasher is not None:
                hasher.update(raw.tobytes())
            yield cu8_to_complex(raw)
            if raw.size < n_bytes:
                break


def file_duration_s(path, sample_rate: float) -> float:
    """Duration of a .cu8 recording in seconds."""
    import os
    return os.path.getsize(path) / 2.0 / sample_rate
