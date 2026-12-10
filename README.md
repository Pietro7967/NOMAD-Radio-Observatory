# NOMAD Radio Observatory

An open, amateur-built radio telescope project for observing the **21 cm neutral-hydrogen (H I) line** near 1420.4058 MHz. The first configuration combines an axial-mode helical antenna, a Nooelec SAWbird+ H1 front-end and an RTL-SDR receiver, with an open Python analysis package and technical monographs in [English](docs/NOMAD_Radio_Observatory_Monograph_Rev1_EN.pdf) and [Italian](docs/NOMAD_Radio_Observatory_Monografia_Rev1_IT.pdf).

> [!IMPORTANT]
> **The system has not yet been characterized or used to make an astronomical detection.** The hardware is assembled, but no VNA measurements, receiver-noise measurements or observations have been published. Performance figures are calculations, assumptions or empirical estimates, not measured results. See [project status](docs/status.md).

## Project goals

NOMAD is being developed in the open and welcomes technically grounded feedback on the antenna, receiver chain, calibration and analysis. See the [open questions](docs/open-questions.md) for specific requests.

## Repository contents

| Path | Description |
|---|---|
| [`docs/`](docs/) | [Monographs](docs/README.md), project status, open questions and data conventions |
| [`software/`](software/) | `nomad-hi`, a Python analysis package/CLI and optional Linux desktop GUI |
| [`hardware/`](hardware/) | As-built bill of materials and a Kraus-formula helix calculator |
| [`templates/`](templates/) | CSV templates for observation and VNA logs |
| [`.github/`](.github/) | CI workflow and issue templates |

## First hardware configuration

The current signal path is:

**20-turn axial helix** (3 mm copper wire, mean diameter 67.18 mm, pitch 52.77 mm, 250 × 250 mm reflector) → triangular copper matching strip (2 × 5 cm) → SMA panel connector → 15 cm cable → Nooelec SAWbird+ H1 → 1 m cable → Nooelec NESDR SMArt v5 → Kubuntu laptop.

The antenna values are **design estimates, not measurements**. Kraus-based estimates include an HPBW of approximately 23.3° and directivity of approximately 18.7 dBi. The [bill of materials](hardware/BILL_OF_MATERIALS.md) records the current build and outstanding characterization work.

## Software quick start

Requires Python 3.9 or later. From the repository root:

```bash
cd software
python -m pip install -e ".[astro,dev]"
python -m pytest
cd examples
bash quickstart.sh
```

The demo uses synthetic recordings only; it does not require the telescope or SDR hardware. It writes intermediate files and a plot in `software/examples/`, where generated outputs are ignored by Git. The shell script requires Bash (available on Linux, macOS, WSL and Git Bash); install the package in the same Python environment that Bash uses (for WSL, install it inside WSL).

For package details, CLI usage and data conventions, see the [software guide](software/README.md), [data format](docs/data_format.md) and [software architecture roadmap](docs/software-architecture.md).

### Optional Linux desktop application

The desktop application provides RTL-SDR capture, live spectrum display, offline inspection of `.cu8` / spectrum CSV files and a local SQLite index for completed sessions. On Debian or Ubuntu, install the system SDR library, then install and launch the optional GUI:

```bash
sudo apt install rtl-sdr librtlsdr0
cd software
python -m pip install -e ".[gui]"
nomad-observatory
```

For use without an SDR, the application can open existing data files. Live captures are stored as raw `.cu8` plus a JSON metadata sidecar; displayed power remains uncalibrated, and the current synchronous driver does not report a reliable dropped-sample count. The SQLite catalogue indexes files and metadata; calibrated spectra, FITS products, waterfall and H I fitting remain planned. See the [monograph alignment notes](docs/README.md).

## Support NOMAD

If you would like to support the open radio-observatory project, visit the [NOMAD GoFundMe campaign](https://gofund.me/8a8d8307a). Contributions are voluntary and handled by GoFundMe; please review the campaign details and platform terms before donating.

## Contributing and feedback

You do not need to write code to help. Please:

1. Review an item in the [open questions](docs/open-questions.md) and cite relevant evidence or references.
2. Report a software issue with the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md).
3. Suggest a correction with the [expert review template](.github/ISSUE_TEMPLATE/expert_review.md).
4. Share a result using the [measurement report template](.github/ISSUE_TEMPLATE/measurement_report.md) and the CSV templates.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and data-handling guidance. Please distinguish clearly between **measured**, **calculated** and **assumed** values.

## Citation and licenses

Citation metadata is provided in [`CITATION.cff`](CITATION.cff). Source code is licensed under the [MIT License](LICENSE); the monographs and documentation are licensed under [CC BY 4.0](docs/LICENSE.md).

Italiano: [README in italiano](README.it.md).
