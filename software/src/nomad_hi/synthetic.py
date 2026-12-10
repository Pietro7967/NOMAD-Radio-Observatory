"""Synthetic .cu8 recordings with a Gaussian H I line, for testing the pipeline."""
from __future__ import annotations

import numpy as np

from .constants import C_KM_S, HI_REST_FREQ_HZ


def synth_block(n, fs, center_hz, rng, noise_std=30.0, line=None):
    """One block of complex baseband noise with an optional Gaussian spectral line.

    line = dict(v_km_s, fwhm_km_s, ratio): ``ratio`` is the line peak power
    relative to the noise power (T_line / T_sys).
    """
    x = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2.0)
    if line is not None:
        f = np.fft.fftfreq(n, 1.0 / fs) + center_hz
        f_line = HI_REST_FREQ_HZ * (1.0 - line["v_km_s"] / C_KM_S)
        sig_f = line["fwhm_km_s"] / 2.3548 / C_KM_S * HI_REST_FREQ_HZ
        shape = 1.0 + line["ratio"] * np.exp(-0.5 * ((f - f_line) / sig_f) ** 2)
        x = np.fft.ifft(np.fft.fft(x) * np.sqrt(shape))
    return x * noise_std


def write_cu8(path, duration_s, fs, center_hz, line=None, seed=0, noise_std=30.0,
              block=2**20):
    """Write a synthetic .cu8 file; returns the number of complex samples."""
    rng = np.random.default_rng(seed)
    total = int(duration_s * fs)
    done = 0
    with open(path, "wb") as fh:
        while done < total:
            n = min(block, total - done)
            x = synth_block(n, fs, center_hz, rng, noise_std, line)
            out = np.empty(2 * n, dtype=np.uint8)
            out[0::2] = np.clip(np.round(x.real + 127.5), 0, 255)
            out[1::2] = np.clip(np.round(x.imag + 127.5), 0, 255)
            out.tofile(fh)
            done += n
    return total
