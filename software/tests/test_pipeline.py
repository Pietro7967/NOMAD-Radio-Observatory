import numpy as np

from nomad_hi.calibration import on_off_calibration, polynomial_baseline, radiometer_noise_k, y_factor_trx
from nomad_hi.constants import C_KM_S, HI_REST_FREQ_HZ
from nomad_hi.doppler import (freq_to_velocity, solar_motion_lsrk_km_s, velocity_resolution_km_s,
                              velocity_to_freq)
from nomad_hi.fit import column_density_thin, fit_gaussians, gaussian
from nomad_hi.io import iter_cu8_blocks
from nomad_hi.rfi import flag_outliers
from nomad_hi.spectrum import SpectrumAccumulator, averaged_spectrum, bin_width_hz, freq_axis
from nomad_hi.synthetic import write_cu8


def test_one_khz_is_0p211_kms():
    assert abs(velocity_resolution_km_s(1000.0) - 0.2110) < 1e-3


def test_sign_convention_receding_is_positive():
    f = HI_REST_FREQ_HZ - 10_000.0
    assert abs(freq_to_velocity(f) - 2.11) < 0.01


def test_roundtrip():
    v = np.array([-100.0, 0.0, 55.5])
    assert np.allclose(freq_to_velocity(velocity_to_freq(v)), v)


def test_bin_widths_match_documentation():
    assert abs(bin_width_hz(2.4e6, 4096) - 585.9375) < 1e-9
    assert abs(velocity_resolution_km_s(bin_width_hz(2.4e6, 4096)) - 0.1237) < 5e-4


def test_radiometer_examples_from_monograph():
    assert abs(radiometer_noise_k(100.0, 586.0, 600.0) - 0.1687) < 1e-3
    assert abs(radiometer_noise_k(100.0, 586.0, 1200.0) - 0.1193) < 1e-3


def test_y_factor():
    # Trx = 100 K, hot 300 K, cold 77 K -> P ~ (Trx + T)
    assert abs(y_factor_trx(400.0, 177.0, 300.0, 77.0) - 100.0) < 1e-9


def test_lsrk_apex_gives_full_solar_speed():
    ra = (18 + 3 / 60 + 50.29 / 3600) * 15.0
    dec = 30 + 16.8 / 3600
    assert abs(solar_motion_lsrk_km_s(ra, dec) - 20.0) < 1e-6
    assert abs(solar_motion_lsrk_km_s(ra + 180.0, -dec) + 20.0) < 1e-6


def test_lsrk_correction_with_astropy_is_bounded():
    pytest = __import__("pytest")
    pytest.importorskip("astropy")
    from nomad_hi.doppler import lsrk_correction_km_s
    c = lsrk_correction_km_s(30.0, 0.0, "2026-12-10T12:00:00", 45.0, 9.0)
    assert abs(c) < 20.0 + 31.0  # |solar motion| + Earth orbital speed bound


def test_baseline_and_fit_recover_gaussian():
    v = np.linspace(-200, 200, 800)
    truth = gaussian(v, 20.0, 15.0, 5.0)
    base = 0.01 * v + 2.0
    rng = np.random.default_rng(1)
    data = truth + base + rng.normal(0, 0.2, v.size)
    model = polynomial_baseline(v, data, [(-20.0, 50.0)], order=1)
    comp = fit_gaussians(v, data - model, 1)[0]
    assert abs(comp.v0_km_s - 15.0) < 0.3
    assert abs(comp.amp_k - 20.0) < 0.5
    assert abs(comp.fwhm_km_s - 5.0 * 2.3548) < 0.5


def test_column_density_matches_monograph_example():
    v = np.linspace(-100, 100, 4001)
    sigma = 10.0 / 2.3548
    t = gaussian(v, 30.0, 0.0, sigma)
    n = column_density_thin(v, t)
    assert abs(n - 5.82e20) / 5.82e20 < 0.01


def test_rfi_flags_narrow_spike_not_broad_line():
    x = np.arange(2000)
    spec = 1.0 + 0.5 * np.exp(-0.5 * ((x - 1000) / 40.0) ** 2)
    spec = spec + np.random.default_rng(0).normal(0, 0.01, x.size)
    spec[300] += 3.0
    m = flag_outliers(spec)
    assert m[300] and not m[1000]


def test_end_to_end_synthetic_line_detection(tmp_path):
    fs, fc = 480e3, 1420.4058e6
    on, off = tmp_path / "on.cu8", tmp_path / "off.cu8"
    write_cu8(on, 20.0, fs, fc, line=dict(v_km_s=0.0, fwhm_km_s=12.0, ratio=0.3), seed=1)
    write_cu8(off, 20.0, fs, fc, line=None, seed=2)
    nfft = 1024
    p_on, _ = averaged_spectrum(iter_cu8_blocks(on), nfft, fs)
    p_off, _ = averaged_spectrum(iter_cu8_blocks(off), nfft, fs)
    f = freq_axis(fc, fs, nfft)
    ta = on_off_calibration(p_on, p_off, 100.0)
    v = freq_to_velocity(f)
    order = np.argsort(v)
    v, ta = v[order], ta[order]
    sel = (v > -45) & (v < 45)
    v, ta = v[sel], ta[sel]
    base = polynomial_baseline(v, ta, [(-25.0, 25.0)], order=2)
    win = (v > -25) & (v < 25)
    comp = fit_gaussians(v[win], (ta - base)[win], 1)[0]
    assert abs(comp.v0_km_s - 0.0) < 1.0
    assert abs(comp.fwhm_km_s - 12.0) < 3.0
    assert 20.0 < comp.amp_k < 40.0   # 0.3 * Tsys = 30 K


def test_streaming_spectrum_matches_complete_fft_segments_across_chunks():
    from scipy.signal import get_window

    nfft, sample_rate = 256, 96_000.0
    samples = (np.random.default_rng(42).standard_normal(1700)
               + 1j * np.random.default_rng(43).standard_normal(1700)).astype(np.complex64)
    window = get_window("hann", nfft)
    segments = samples[:samples.size // nfft * nfft].reshape(-1, nfft)
    transformed = np.fft.fftshift(np.fft.fft(segments * window, axis=1), axes=1)
    expected = np.sum(np.abs(transformed) ** 2, axis=0) / (
        len(segments) * sample_rate * np.sum(window ** 2)
    )

    accumulator = SpectrumAccumulator(nfft, sample_rate)
    for start, end in ((0, 123), (123, 700), (700, 1025), (1025, 1700)):
        accumulator.update(samples[start:end])
    actual, averages = accumulator.result()

    assert averages == samples.size // nfft
    assert np.allclose(actual, expected)


def test_streaming_spectrum_rejects_input_shorter_than_one_fft():
    accumulator = SpectrumAccumulator(256, 96_000.0)
    accumulator.update(np.ones(255, dtype=np.complex64))
    with np.testing.assert_raises_regex(ValueError, "not enough samples"):
        accumulator.result()
