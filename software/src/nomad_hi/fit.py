"""Gaussian line fitting and derived quantities."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import curve_fit

from .constants import HI_COLUMN_COEFF


def gaussian(v, amp, v0, sigma):
    return amp * np.exp(-0.5 * ((v - v0) / sigma) ** 2)


def multi_gaussian(v, *p):
    out = np.zeros_like(np.asarray(v, dtype=float))
    for i in range(0, len(p), 3):
        out += gaussian(v, p[i], p[i + 1], p[i + 2])
    return out


@dataclass
class GaussianComponent:
    amp_k: float
    v0_km_s: float
    fwhm_km_s: float
    amp_err: float
    v0_err: float
    fwhm_err: float


def fit_gaussians(v, t, n_components: int = 1, p0=None, sigma_noise=None):
    """Least-squares fit of ``n_components`` Gaussians.

    Returns a list of :class:`GaussianComponent`. When no initial guess is
    given, the first component starts at the spectrum peak.
    """
    v = np.asarray(v, dtype=float)
    t = np.asarray(t, dtype=float)
    if p0 is None:
        i = int(np.nanargmax(t))
        dv = abs(np.median(np.diff(v)))
        p0 = []
        for k in range(n_components):
            p0 += [t[i] / (k + 1), v[i] + 5.0 * k, max(5.0 * dv, 5.0)]
    popt, pcov = curve_fit(multi_gaussian, v, t, p0=p0, sigma=sigma_noise,
                           absolute_sigma=sigma_noise is not None, maxfev=20000)
    perr = np.sqrt(np.diag(pcov))
    k = 2.0 * np.sqrt(2.0 * np.log(2.0))
    comps = []
    for i in range(0, len(popt), 3):
        comps.append(GaussianComponent(
            amp_k=popt[i], v0_km_s=popt[i + 1], fwhm_km_s=abs(popt[i + 2]) * k,
            amp_err=perr[i], v0_err=perr[i + 1], fwhm_err=perr[i + 2] * k))
    return comps


def column_density_thin(v_km_s, tb_k) -> float:
    """N_HI in cm^-2 in the optically thin limit: 1.823e18 * integral(T_B dv)."""
    return float(HI_COLUMN_COEFF * np.trapezoid(tb_k, v_km_s)
                 if hasattr(np, "trapezoid") else HI_COLUMN_COEFF * np.trapz(tb_k, v_km_s))
