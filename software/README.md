# NOMAD Observatory software

`nomad-hi` provides analysis tools for the NOMAD 21 cm hydrogen-line observatory:
raw RTL-SDR I/Q (`.cu8`) → averaged spectrum → RFI flagging → ON/OFF calibration →
velocity axis → baseline → Gaussian fit → H I column density (optically thin).

**Status:** tested on synthetic data only. It has never been run on real observations.
The desktop interface and live RTL-SDR capture are implemented as a first phase but have not yet been validated against the physical receiver.

## Install and test

Requires Python 3.9 or later. From this directory:

```bash
python -m pip install -e ".[astro,dev]"  # astro enables optional LSR correction via astropy
python -m pytest
```

For desktop application development, install the additional `gui` extra:

```bash
python -m pip install -e ".[gui,astro,dev]"
```

## Linux desktop application

The optional Qt application provides a dashboard, RTL-SDR capture controls, a live spectrum view, file-based spectrum inspection and a local session catalogue. On Debian/Ubuntu, install the system SDR library before starting a live capture:

```bash
sudo apt install rtl-sdr librtlsdr0
python -m pip install -e ".[gui]"
nomad-observatory
```

To add the launcher to the desktop applications menu:

```bash
install -Dm644 packaging/linux/nomad-observatory.desktop \
  ~/.local/share/applications/nomad-observatory.desktop
install -Dm644 packaging/linux/nomad-observatory.svg \
  ~/.local/share/icons/hicolor/scalable/apps/nomad-observatory.svg
```

Captures preserve raw I/Q and write a JSON sidecar aligned with the session fields in monograph section 19.1. Completed captures are indexed at `~/NOMAD/data/nomad_archive.sqlite3`; the original `.cu8` and sidecar remain authoritative. The app does not yet provide a waterfall, dropped-sample verification, calibration, H I line fitting or FITS products. Linux device permissions and driver setup vary by distribution. See the [monographs and implementation map](../docs/README.md).

To support the project, see the [NOMAD GoFundMe campaign](https://gofund.me/8a8d8307a).

## Synthetic demo (no hardware)

Run from this directory so generated files stay in `examples/`:

```bash
cd examples
bash quickstart.sh
```

The script simulates ON/OFF recordings, generates spectra, fits the synthetic line and saves a plot. It requires Bash and creates intermediate files in the current directory; these generated example outputs are ignored by Git. Run it in the same environment where you installed the package (for WSL, install it inside WSL).

## Commands
```bash
nomad-hi simulate on.cu8 --duration 20 --v 0 --fwhm 12 --line-ratio 0.3
nomad-hi spectrum on.cu8 on.csv --fs 2.4e6 --fc 1420.4058e6 --nfft 4096
nomad-hi analyze on.csv off.csv --tsys 100 --line-lo -60 --line-hi 100
```
`--tsys` is an **assumed** value: the temperature scale is only as good as that number.

## Modules
| Module | Purpose |
|---|---|
| `io` | read `.cu8` I/Q |
| `spectrum` | averaged FFT spectra, frequency axis, DC-spike masking |
| `doppler` | frequency↔velocity (radio definition), LSRK correction |
| `calibration` | ON/OFF, Y-factor, radiometer equation, polynomial baseline |
| `rfi` | running-median outlier flagging |
| `fit` | Gaussian fits, column density |
| `synthetic` | simulated recordings for tests |
| `archive` | local SQLite index for capture sessions |

Conventions: see [`../docs/data_format.md`](../docs/data_format.md).
Architecture and implementation stages: see [`../docs/software-architecture.md`](../docs/software-architecture.md).
