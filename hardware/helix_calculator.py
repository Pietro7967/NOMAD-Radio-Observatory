#!/usr/bin/env python3
"""Axial-mode helix calculator (Kraus empirical formulas).

Reproduces the numbers in the NOMAD monograph, section 6. All outputs are
EMPIRICAL ESTIMATES, not simulations or measurements. Valid roughly for
12 deg <= pitch angle <= 14 deg and 3/4 <= C/lambda <= 4/3.

Example:  python helix_calculator.py --turns 20 --wire-mm 3
"""
import argparse
import math

C0 = 299_792_458.0


def helix(freq_hz=1_420_405_751.768, turns=20, pitch_factor=0.25, wire_mm=3.0):
    lam = C0 / freq_hz
    circ = lam                          # C ~ lambda
    pitch = pitch_factor * lam          # S ~ 0.25 lambda
    n = turns
    d_mean = circ / math.pi
    alpha = math.degrees(math.atan(pitch / circ))
    turn_len = math.hypot(circ, pitch)
    root = circ * math.sqrt(n * pitch)
    hpbw = 52.0 * lam ** 1.5 / root
    fnbw = 115.0 * lam ** 1.5 / root
    d0 = 15.0 * n * circ ** 2 * pitch / lam ** 3
    return dict(
        wavelength_mm=lam * 1e3, circumference_mm=circ * 1e3, mean_diameter_mm=d_mean * 1e3,
        outer_diameter_mm=d_mean * 1e3 + wire_mm, inner_diameter_mm=d_mean * 1e3 - wire_mm,
        pitch_mm=pitch * 1e3, pitch_angle_deg=alpha, wire_per_turn_mm=turn_len * 1e3,
        wire_total_m=n * turn_len, length_centers_mm=(n - 1) * pitch * 1e3,
        length_nominal_mm=n * pitch * 1e3,
        hpbw_deg=hpbw, fnbw_deg=fnbw, directivity_linear=d0,
        directivity_dbi=10 * math.log10(d0),
        axial_ratio_ideal=(2 * n + 1) / (2 * n),
        far_field_m=2 * (n * pitch) ** 2 / lam,
        match_strip_height_quarter_wave_mm=lam / 4 * 1e3,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--freq", type=float, default=1_420_405_751.768, help="Hz")
    p.add_argument("--turns", type=int, default=20)
    p.add_argument("--pitch-factor", type=float, default=0.25, help="S / lambda")
    p.add_argument("--wire-mm", type=float, default=3.0)
    a = p.parse_args()
    for k, v in helix(a.freq, a.turns, a.pitch_factor, a.wire_mm).items():
        print(f"{k:38s} {v:12.4f}")


if __name__ == "__main__":
    main()
