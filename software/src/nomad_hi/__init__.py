"""NOMAD H I analysis tools.

Pipeline: raw RTL-SDR I/Q (.cu8) -> averaged spectrum -> RFI flagging ->
ON/OFF calibration -> velocity axis (optionally LSR) -> baseline -> Gaussian fit.

All results are only as good as the calibration behind them. See docs/status.md
in the repository: no real measurements have been published yet.
"""
__version__ = "0.1.0"
