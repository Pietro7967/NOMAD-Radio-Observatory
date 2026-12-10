# NOMAD-Radio-Observatory
NOMAD Radio Observatory: amateur radio telescope project to detect and analyze the neutral hydrogen (H I) 21 cm line (~1420.4 MHz) using a 20-turn helical antenna, SAWbird+ H1 LNA/filter, SDR, GNU Radio, and Python with reproducible calibration and FITS/SQLite metadata.


# NOMAD Radio Observatory

**NOMAD Radio Observatory** is an independent experimental radio astronomy project designed to detect, calibrate, and analyze the neutral hydrogen (H I) 21 cm hyperfine line at **1420.4057518 MHz** (~1420.4 MHz) and explore large-scale Milky Way kinematics.

> **Project Status:** Design, architecture, and pre-measurement specification phase. Unmeasured performance figures in the documentation are explicitly treated as calculations, assumptions, or targets—not experimental measurements.

---

## Project Overview

Rather than functioning only as a spectrum viewer, NOMAD is planned as a reproducible personal observatory that preserves raw I/Q data, logs acquisition metadata, and produces traceable scientific outputs.

Planned capabilities include:
* Detecting H I emission along selected Galactic directions and comparing spectra across Galactic longitudes
* Measuring line center frequency, width, and profile shape, and converting frequency shifts into radial / LSR velocities
* Estimating brightness temperature, column density (under explicit optical-depth assumptions), and low-resolution longitude–velocity ($l\text{–}v$) diagrams
* Maintaining a reproducible pipeline separating raw capture, calibration, analysis, metadata, and reporting[span_0](start_span)[span_0](end_span)[span_1](start_span)[span_1](end_span)[span_2](start_span)[span_2](end_span)[span_3](start_span)[span_3](end_span)[span_4](start_span)[span_4](end_span)

---

## Baseline Hardware & Software Architecture

| Layer | Planned / Reference Choice | Notes |
| :--- | :--- | :--- |
| Antenna | 20-turn axial-mode helix (~3 mm Cu wire, $250 \times 250 \times 1.5\text{ mm}$ reflector) | Nominal ~1420.4 MHz design; feed, matching, and dielectric effects to be verified/measured |
| RF Front-End | Nooelec SAWbird+ H1 (1420 MHz H I filter + LNA) | Powered via bias-tee; non-H I modules (such as SAWbird GOES at ~1688 MHz) are excluded |
| SDR | RTL-SDR Blog V4 (with SMA/RF chain verification) | Manual gain control, frequency stability, and RFI checks required |
| Host OS | Lenovo laptop running Kubuntu | Primary development and acquisition environment |
| DSP & Control | SDR++, GNU Radio | Initial monitoring, DSP flowgraphs, and acquisition control |
| Scientific Stack | Python (NumPy, SciPy, Matplotlib, Astropy), PySide6 / PyQtGraph | Spectral processing, fitting, coordinate/LSR conversions, GUI, and plotting |
| Storage & Metadata | Raw I/Q files, FITS products, SQLite catalog | Raw data preserved with checksums, acquisition parameters, and provenance[span_5](start_span)[span_5](end_span)[span_6](start_span)[span_6](end_span)[span_7](start_span)[span_7](end_span)[span_8](start_span)[span_8](end_span)[span_9](start_span)[span_9](end_span)[span_10](start_span)[span_10](end_span)[span_11](start_span)[span_11](end_span)[span_12](start_span)[span_12](end_span) |

---

## Repository Layout

```text
nomad-radio-observatory/
├── README.md
├── LICENSE
├── .gitignore
├── docs/          # Technical specification, assumptions, roadmap, and calibration notes
├── hardware/      # Helical antenna geometry, RF chain notes, and future VNA/noise measurements
├── dsp/           # GNU Radio flowgraphs and SDR configuration notes
├── pipeline/      # Acquisition, calibration, analysis scripts, and FITS/SQLite schemas
├── observations/  # Session catalog and lightweight metadata/products (heavy raw I/Q excluded)
└── tests/         # Tests on synthetic or small sample data
