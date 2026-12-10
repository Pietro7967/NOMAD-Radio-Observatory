"""Calibration helpers.

Absolute temperature calibration needs a power scale. Two approaches are provided:

* ``on_off_calibration``: (ON - OFF) / OFF * Tsys. Needs a Tsys estimate; the
  result is only as accurate as that estimate (see docs/open-questions.md).
* ``y_factor_trx``: receiver temperature from a hot/cold load measurement.
"""
from __future__ import annotations

import numpy as np


def on_off_calibration(on: np.ndarray, off: np.ndarray, tsys_k: float) -> np.ndarray:
    """Antenna temperature spectrum T_A(nu) = Tsys * (ON - OFF) / OFF."""
    on = np.asarray(on, dtype=float)
    off = np.asarray(off, dtype=float)
    if on.shape != off.shape:
        raise ValueError("ON and OFF spectra must have the same shape")
    return tsys_k * (on - off) / off


def y_factor_trx(p_hot: float, p_cold: float, t_hot_k: float, t_cold_k: float) -> float:
    """Receiver noise temperature from the Y-factor method (total powers).

    Y = P_hot / P_cold ; T_rx = (T_hot - Y T_cold) / (Y - 1)
    """
    y = p_hot / p_cold
    if y <= 1.0:
        raise ValueError("Y-factor must be > 1 (hot load must give more power)")
    return (t_hot_k - y * t_cold_k) / (y - 1.0)


def radiometer_noise_k(tsys_k: float, bandwidth_hz: float, integration_s: float) -> float:
    """Ideal radiometer equation, dT = Tsys / sqrt(B tau)."""
    return tsys_k / np.sqrt(bandwidth_hz * integration_s)


def polynomial_baseline(x: np.ndarray, y: np.ndarray, exclude: list[tuple[float, float]],
                        order: int = 3) -> np.ndarray:
    """Fit a polynomial to y(x) outside the ``exclude`` ranges; return the model.

    ``exclude`` is a list of (xmin, xmax) windows containing the line.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    keep = np.isfinite(y)
    for lo, hi in exclude:
        keep &= ~((x >= lo) & (x <= hi))
    if keep.sum() <= order + 1:
        raise ValueError("not enough baseline channels outside the excluded windows")
    xs = (x - x.mean()) / (x.max() - x.min())
    coef = np.polyfit(xs[keep], y[keep], order)
    return np.polyval(coef, xs)
