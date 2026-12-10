"""Command-line interface: ``nomad-hi simulate | spectrum | analyze``."""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from . import __version__
from .calibration import on_off_calibration, polynomial_baseline, radiometer_noise_k
from .doppler import freq_to_velocity, velocity_resolution_km_s
from .fit import column_density_thin, fit_gaussians
from .io import iter_cu8_blocks
from .rfi import flag_outliers, interpolate_flagged
from .spectrum import averaged_spectrum, bin_width_hz, freq_axis, mask_dc_spike
from .synthetic import write_cu8


def _save_spectrum(path, freq, psd, meta):
    np.savetxt(path, np.column_stack([freq, psd]), delimiter=",",
               header="freq_hz,power_arb_per_hz", comments="")
    with open(path.rsplit(".", 1)[0] + ".json", "w") as fh:
        json.dump(meta, fh, indent=2)


def cmd_simulate(a):
    line = None
    if a.line_ratio > 0:
        line = dict(v_km_s=a.v, fwhm_km_s=a.fwhm, ratio=a.line_ratio)
    n = write_cu8(a.out, a.duration, a.fs, a.fc, line=line, seed=a.seed)
    print(f"wrote {a.out}: {n} samples ({a.duration:.1f} s at {a.fs:.0f} S/s)")


def cmd_spectrum(a):
    psd, n_avg = averaged_spectrum(iter_cu8_blocks(a.input), a.nfft, a.fs, a.window)
    if a.mask_dc:
        psd = mask_dc_spike(psd)
    freq = freq_axis(a.fc, a.fs, a.nfft)
    meta = dict(tool="nomad-hi", version=__version__, input=a.input, sample_rate_hz=a.fs,
                center_hz=a.fc, nfft=a.nfft, window=a.window, n_avg=n_avg,
                bin_hz=bin_width_hz(a.fs, a.nfft), dc_masked=bool(a.mask_dc),
                notes="power in arbitrary units; not calibrated")
    _save_spectrum(a.out, freq, psd, meta)
    print(f"{n_avg} FFTs averaged, bin = {meta['bin_hz']:.2f} Hz -> {a.out}")


def _load(path):
    d = np.loadtxt(path, delimiter=",", skiprows=1)
    return d[:, 0], d[:, 1]


def cmd_analyze(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    f_on, p_on = _load(a.on)
    f_off, p_off = _load(a.off)
    if not np.allclose(f_on, f_off):
        sys.exit("ON and OFF spectra must share the same frequency axis")
    for name, p in (("ON", p_on), ("OFF", p_off)):
        m = flag_outliers(p)
        if m.any():
            print(f"{name}: flagged {m.sum()} channel(s) as RFI")
    p_on = interpolate_flagged(p_on, flag_outliers(p_on))
    p_off = interpolate_flagged(p_off, flag_outliers(p_off))
    ta = on_off_calibration(p_on, p_off, a.tsys)
    v = freq_to_velocity(f_on)
    order = np.argsort(v)
    v, ta = v[order], ta[order]
    sel = (v >= a.vmin) & (v <= a.vmax)
    v, ta = v[sel], ta[sel]
    excl = [(a.line_lo, a.line_hi)]
    base = polynomial_baseline(v, ta, excl, a.order)
    ta0 = ta - base
    win = (v >= a.line_lo) & (v <= a.line_hi)
    comps = fit_gaussians(v[win], ta0[win], a.ncomp)
    print("Fit results (Tsys assumed = %.1f K):" % a.tsys)
    for c in comps:
        print(f"  T = {c.amp_k:.3f} +/- {c.amp_err:.3f} K, v = {c.v0_km_s:.2f} +/- {c.v0_err:.2f} km/s, "
              f"FWHM = {c.fwhm_km_s:.2f} +/- {c.fwhm_err:.2f} km/s")
    print(f"  N_HI (thin) = {column_density_thin(v[win], ta0[win]):.3e} cm^-2 "
          "(valid only if optically thin and the temperature scale is calibrated)")
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(v, ta0, lw=0.8, label="data (baseline subtracted)")
    ax.axvspan(a.line_lo, a.line_hi, color="orange", alpha=0.15, label="line window")
    ax.set_xlabel("v_radio (km/s, topocentric unless corrected)")
    ax.set_ylabel("T_A (K, assumes Tsys)")
    ax.legend(); fig.tight_layout(); fig.savefig(a.plot, dpi=150)
    print(f"plot -> {a.plot}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="nomad-hi", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("simulate", help="write a synthetic .cu8 file")
    s.add_argument("out"); s.add_argument("--duration", type=float, default=20.0)
    s.add_argument("--fs", type=float, default=480e3); s.add_argument("--fc", type=float, default=1420.4058e6)
    s.add_argument("--v", type=float, default=0.0, help="line velocity, km/s")
    s.add_argument("--fwhm", type=float, default=12.0, help="line FWHM, km/s")
    s.add_argument("--line-ratio", type=float, default=0.3, help="peak T_line/Tsys (0 = no line)")
    s.add_argument("--seed", type=int, default=0); s.set_defaults(fn=cmd_simulate)

    s = sub.add_parser("spectrum", help=".cu8 -> averaged spectrum CSV (+JSON metadata)")
    s.add_argument("input"); s.add_argument("out")
    s.add_argument("--fs", type=float, required=True, help="sample rate, Hz")
    s.add_argument("--fc", type=float, required=True, help="centre frequency, Hz")
    s.add_argument("--nfft", type=int, default=4096); s.add_argument("--window", default="hann")
    s.add_argument("--mask-dc", action="store_true"); s.set_defaults(fn=cmd_spectrum)

    s = sub.add_parser("analyze", help="ON/OFF spectra -> calibrated spectrum, baseline, Gaussian fit")
    s.add_argument("on"); s.add_argument("off")
    s.add_argument("--tsys", type=float, required=True, help="assumed system temperature, K")
    s.add_argument("--vmin", type=float, default=-200.0); s.add_argument("--vmax", type=float, default=200.0)
    s.add_argument("--line-lo", type=float, default=-60.0); s.add_argument("--line-hi", type=float, default=100.0)
    s.add_argument("--order", type=int, default=3, help="baseline polynomial order")
    s.add_argument("--ncomp", type=int, default=1); s.add_argument("--plot", default="analysis.png")
    s.set_defaults(fn=cmd_analyze)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
