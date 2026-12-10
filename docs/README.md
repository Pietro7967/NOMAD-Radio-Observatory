# Technical documentation and monographs

The project specification is maintained in two equivalent language editions:

- [Monografia tecnica in italiano, revisione 1 (PDF)](NOMAD_Radio_Observatory_Monografia_Rev1_IT.pdf)
- [English technical monograph, revision 1 (PDF)](NOMAD_Radio_Observatory_Monograph_Rev1_EN.pdf)

The monographs describe the scientific goals, receiver and antenna assumptions, observing protocol, minimum session metadata, validation plan and roadmap. They are evolving specifications, not evidence that the hardware has been measured or that the proposed observations have been achieved. See [current project status](status.md) before interpreting any performance estimate.

## Connecting the specification to the repository

| Monograph topic | Repository implementation |
|---|---|
| Software architecture and reproducibility (section 18) | [Software architecture](software-architecture.md) and the `nomad-hi` package |
| Minimum session metadata (section 19.1) | Capture JSON sidecars and the local SQLite session index |
| Raw data integrity | Immutable `.cu8` capture files, SHA-256 metadata and [data conventions](data_format.md) |
| Engineering validation and observing plans (section 20) | [Open questions](open-questions.md), measurement templates and [project status](status.md) |

The first desktop implementation deliberately uses `pyrtlsdr` and the package's NumPy/SciPy processing rather than requiring the monograph's proposed SDR++/GNU Radio stack. This keeps initial capture and inspection self-contained; it does not change the monograph's validation requirements.

The local archive currently indexes raw capture files and their metadata. Calibrated spectra, FITS products, scientific reports, hardware telemetry and a validated dropped-sample counter are not yet implemented. Metadata that was not entered or measured is kept explicitly empty; it is never inferred from the monograph's design estimates.

The PDFs and text in `docs/` are licensed under [CC BY 4.0](LICENSE.md).
