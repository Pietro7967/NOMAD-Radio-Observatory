# Data format

* **Raw I/Q:** `.cu8` (as written by `rtl_sdr`): interleaved unsigned 8-bit I,Q; 127.5 = zero. Keep raw files unchanged. Each desktop capture has a JSON sidecar with SHA-256, UTC start/end, requested and effective SDR settings, software version, calibration status and optional observing metadata.
* **Spectrum:** CSV `freq_hz,power_arb_per_hz` plus a JSON sidecar with sample rate, centre frequency, FFT size, window, number of averages, bin width, tool version. Power is **uncalibrated**.
* **Session catalogue:** completed desktop captures are indexed in `~/NOMAD/data/nomad_archive.sqlite3`. The database stores metadata and an absolute path to the source recording; it does not copy or modify raw data. Back up the `.cu8` and JSON sidecar together. If the files are moved, the catalogue pointer becomes stale; the current GUI does not yet include a re-indexing tool.
* **Still planned:** FITS products with full headers, calibrated/normalised spectra, uncertainty products and session reports (see monograph section 19.2).
* **Velocity convention:** radio definition v = c(ν₀−ν)/ν₀; positive = receding; ν₀ = 1 420 405 751.768 Hz. Topocentric unless an LSR correction is applied and stated.

The capture sidecar follows the minimum metadata in monograph section 19.1. Operator, target, coordinates, pointing, antenna/RF-chain description, ambient conditions and notes are optional inputs. Blank values mean **not supplied**; they are not filled from design assumptions. Coordinate values use degrees: RA/Dec are labelled ICRS, Galactic coordinates use the Galactic frame, and azimuth/elevation use the local horizontal frame.

The recorded sample rate is also stored as the **nominal complex-sample bandwidth**. The usable analogue passband has not been measured, so this value must not be interpreted as a characterized receiver bandwidth. The pipeline commit is null unless a revision identifier is explicitly available.
