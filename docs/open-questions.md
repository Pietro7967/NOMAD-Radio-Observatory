# Open questions where expert help is most valuable

Please answer in an Issue (label `question`) or a Discussion, citing the section of the monograph.

## Feed and matching (monograph sections 6–7)
1. The feed is a **triangular copper strip, 2 cm base × 5 cm height**, between the helix start and an SMA panel connector on a 250×250 mm reflector. Is this a sensible matching approach? How should the strip width taper, its spacing above the reflector and its orientation be chosen? Is there a better-documented design to copy?
2. The helix impedance (~140 Ω) is an **assumption**. How should it be measured reliably with a VNA with the cable and connector in the way (port extension, calibration plane)?
3. Is a **common-mode choke** needed with the SAWbird+ H1 hanging 15 cm from the feed? What construction works at 1.42 GHz (ferrites, sleeve trap, coiled cable)?
4. Is a 250 mm square reflector adequate, or should it be larger/cup-shaped? Does spacing of ~λ/4 matter?

## Receiver chain (sections 14–17)
5. Nooelec SAWbird+ H1 → NESDR SMArt v5: gain, saturation and recommended SDR gain settings? Powering the SAWbird from the micro-USB (power bank?) vs. a bias tee?
6. How to keep **USB-3 / laptop RFI** out of 1.4 GHz in practice?
7. The 8-bit RTL2832U ADC: what dynamic range can we realistically expect for H I with ~40 dB of front-end gain?

## Calibration and analysis (sections 17, 19–20)
8. Realistic **Tsys** for this chain (sky + spillover + LNA + cable)? We assumed 100 K; likely optimistic.
9. Best **baseline strategy** for a single-dish, fixed-pointing setup: off-source pointing, frequency switching (retune LO), or both?
10. Converting to brightness temperature without a noise diode: is a 50 Ω load + sky reference ("Y-factor on the sky") good enough?
11. Review of the LSR correction in `software/src/nomad_hi/doppler.py` (uses astropy barycentric correction + standard 20 km/s solar motion).

## Physics review
12. Please check the derivations (wave equation, tangent point, radiative transfer, Friis example) and the Kraus-based estimates (HPBW 23.3°, directivity ≈ 18.7 dBi).
