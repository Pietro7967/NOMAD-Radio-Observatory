# NOMAD software architecture and roadmap

NOMAD is intended to be a Linux radio-astronomy workstation with three connected areas: **Acquisition**, **Analysis** and **Archive**. These are phases of one application, not separate products. This document distinguishes implemented behavior from planned work.

## Current architecture

```text
RTL-SDR ──> acquisition worker ──> raw .cu8 + JSON metadata
                                      ├──> SQLite session catalogue
                                      └──> chunked FFT/PSD ──> Qt spectrum display

Existing .cu8 / spectrum CSV ──> analysis worker ──> spectrum display
SQLite catalogue ──> Archive page ──> reopen source recording
```

- `nomad-hi` contains the reusable numerical pipeline and command-line interface.
- The optional `nomad-observatory` desktop application uses PySide6 for the UI and PyQtGraph for interactive spectra.
- Blocking SDR reads and file processing run outside the GUI thread.
- `pyrtlsdr` provides the RTL-SDR adapter. On Linux, `librtlsdr` and device permissions must also be configured.
- The GUI is a presentation and control layer; signal processing continues to use the package's shared spectrum functions.
- Completed captures are indexed in a local SQLite catalogue; the `.cu8` and JSON sidecar remain the authoritative data.

## Data integrity and scientific status

- Captures preserve the driver's raw unsigned 8-bit interleaved I/Q bytes in `.cu8`; processing does not overwrite the source recording.
- Each completed capture includes a JSON sidecar with requested and effective tuning values, sample count, time, clipping indicators and a SHA-256 checksum.
- Sidecars also carry the session identifier, software version and optional observation fields from monograph section 19.1. Unknown or unentered values remain null.
- A local SQLite catalogue indexes the capture path and key metadata. Moving a raw file does not move or rewrite its contents; the catalogue path must be updated by re-indexing in a future version.
- The recorded sample rate is a nominal complex-sample bandwidth, not a measured usable passband.
- The current synchronous RTL-SDR API does not provide a trustworthy dropped-sample counter. NOMAD records that limitation instead of reporting zero losses.
- Power is uncalibrated and shown in arbitrary units. The GUI does not claim brightness temperature, system temperature or an astronomical detection.
- Live SDR capture has not yet been validated against the physical NOMAD receiver. See [project status](status.md).

## Development phases

| Phase | Scope | Status |
|---|---|---|
| 1. Acquisition and spectrum | Configure RTL-SDR, preserve I/Q, inspect `.cu8` / spectrum CSV, display a live spectrum | Implemented; hardware validation pending |
| 2. Observation integrity | Monograph-aligned optional metadata and SQLite capture catalogue | Basic capture index implemented; waterfall and stream diagnostics planned |
| 3. H I analysis | RFI review, ON/OFF calibration, baseline, line fitting, integrated intensity and uncertainty | Planned; reuse and validate the existing `nomad-hi` functions |
| 4. Astronomical context | Coordinate handling, explicit topocentric/LSR conventions and longitude-velocity views | Planned |
| 5. Scientific products | FITS/HDF5 export, session comparison and reproducible reports | Planned |

Features move from planned to implemented only when their data conventions, failure behavior and tests are defined. A visual feature must not imply a calibration or quality check that the software has not actually performed.

## Monograph alignment

The English and Italian revision 1 monographs are indexed in [`docs/`](README.md). Their section 19.1 session fields are represented in capture sidecars and indexed where applicable. Section 19.2 products such as calibrated spectra, FITS and reports remain future work. The current Phase 1/2 software uses `pyrtlsdr` with NumPy/SciPy rather than requiring the monograph's proposed SDR++/GNU Radio stack; this is a deliberate implementation choice, not a claim that the scientific validation steps are complete.

## Running the desktop application

Install the optional GUI dependencies from [`software/`](../software/README.md), configure the Linux RTL-SDR library for live acquisition, then run `nomad-observatory`. The application can also open saved files without connected hardware. Its launcher and icon are in [`software/packaging/linux/`](../software/packaging/linux/).
