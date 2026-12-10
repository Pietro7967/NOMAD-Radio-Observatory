"""Very simple RFI flagging. Real RFI mitigation needs more than this."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import median_filter


def flag_outliers(spec: np.ndarray, kernel: int = 31, nsigma: float = 5.0) -> np.ndarray:
    """Boolean mask (True = flagged) of channels deviating from a running median.

    Uses the median absolute deviation as a robust noise estimate. Narrow
    spikes are caught; a broad H I line is not (it is wider than the kernel
    in a well-chosen setup, but check this for your resolution).
    """
    spec = np.asarray(spec, dtype=float)
    smooth = median_filter(spec, size=kernel, mode="nearest")
    resid = spec - smooth
    sigma = 1.4826 * np.median(np.abs(resid - np.median(resid)))
    if sigma == 0:
        return np.zeros_like(spec, dtype=bool)
    return np.abs(resid) > nsigma * sigma


def interpolate_flagged(spec: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Replace flagged channels by linear interpolation."""
    out = np.asarray(spec, dtype=float).copy()
    idx = np.arange(out.size)
    good = ~mask
    out[mask] = np.interp(idx[mask], idx[good], out[good])
    return out
