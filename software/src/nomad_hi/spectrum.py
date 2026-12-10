"""Averaged power spectra from I/Q data."""
from __future__ import annotations

import numpy as np
from scipy.signal import get_window


class SpectrumAccumulator:
    """Incrementally average power spectra from streamed complex samples."""

    def __init__(self, nfft: int, sample_rate: float, window: str = "hann"):
        self.nfft = nfft
        self.sample_rate = sample_rate
        self.window = get_window(window, nfft)
        self._norm = sample_rate * np.sum(self.window ** 2)
        self._power_sum = np.zeros(nfft, dtype=np.float64)
        self._segments = 0
        self._leftover = np.empty(0, dtype=np.complex64)

    def update(self, block):
        """Add samples and return the current averaged spectrum, if available."""
        block = np.asarray(block)
        if self._leftover.size:
            block = np.concatenate([self._leftover, block])
        segment_count = block.size // self.nfft
        self._leftover = block[segment_count * self.nfft:]
        if not segment_count:
            return None

        segments = block[:segment_count * self.nfft].reshape(segment_count, self.nfft)
        spectrum = np.fft.fftshift(np.fft.fft(segments * self.window, axis=1), axes=1)
        self._power_sum += np.sum(np.abs(spectrum) ** 2, axis=0)
        self._segments += segment_count
        return self.result()

    def result(self):
        """Return the accumulated PSD and number of FFTs averaged."""
        if not self._segments:
            raise ValueError("not enough samples for a single FFT segment")
        return self._power_sum / (self._segments * self._norm), self._segments

    @property
    def segment_count(self):
        return self._segments


def freq_axis(center_hz: float, sample_rate: float, nfft: int) -> np.ndarray:
    """Absolute frequency of each FFT bin (Hz), increasing, after fftshift."""
    return center_hz + np.fft.fftshift(np.fft.fftfreq(nfft, d=1.0 / sample_rate))


def averaged_spectrum(blocks, nfft: int, sample_rate: float, window: str = "hann"):
    """Average the power spectrum over all complete FFT segments.

    Parameters
    ----------
    blocks : iterable of complex arrays (e.g. ``io.iter_cu8_blocks``)
    nfft : FFT length; bin width is ``sample_rate / nfft``.
    window : any ``scipy.signal.get_window`` name.

    Returns
    -------
    psd : ndarray, uncalibrated power spectral density (arbitrary units/Hz)
    n_avg : number of FFT segments averaged
    """
    accumulator = SpectrumAccumulator(nfft, sample_rate, window)
    for blk in blocks:
        accumulator.update(blk)
    return accumulator.result()


def mask_dc_spike(psd: np.ndarray, width: int = 3) -> np.ndarray:
    """Replace the central DC-spike bins by linear interpolation.

    RTL-SDR dongles show a spike at the tuned centre frequency. Prefer tuning
    the LO away from the line (offset tuning) and use this only as a fallback.
    """
    out = psd.copy()
    c = psd.size // 2
    lo, hi = c - width, c + width + 1
    out[lo:hi] = np.interp(np.arange(lo, hi), [lo - 1, hi], [out[lo - 1], out[hi]])
    return out


def bin_width_hz(sample_rate: float, nfft: int) -> float:
    return sample_rate / nfft
