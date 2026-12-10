"""Linux desktop interface for NOMAD acquisition and spectrum inspection."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QLocale, QThread, QTimer, Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QDoubleValidator, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QFormLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import __version__
from .archive import list_captures, register_capture
from .constants import HI_REST_FREQ_HZ
from .io import cu8_to_complex, iter_cu8_blocks
from .spectrum import SpectrumAccumulator, averaged_spectrum, freq_axis


_STYLE = """
QMainWindow, QWidget#Root, QWidget#Content, QWidget#Page {
    background: #0b0d10;
    color: #e7e9ed;
    font-size: 13px;
}
QLabel, QCheckBox { color: #e7e9ed; }
QFrame#Sidebar {
    background: #111419;
    border-right: 1px solid #252a32;
}
QLabel#BrandMark {
    background: #d8393e;
    color: #ffffff;
    border-radius: 9px;
    font-size: 18px;
    font-weight: 800;
}
QLabel#BrandName { font-size: 16px; font-weight: 800; letter-spacing: 1px; }
QLabel#Eyebrow { color: #89919d; font-size: 10px; font-weight: 700; letter-spacing: 1.4px; }
QLabel#PageTitle { font-size: 24px; font-weight: 700; }
QLabel#Muted { color: #929aa6; }
QLabel#Value { font-size: 20px; font-weight: 700; color: #f3f4f6; }
QLabel#StatusValue { color: #f06a6e; font-weight: 700; }
QFrame#Card {
    background: #14181e;
    border: 1px solid #252a32;
    border-radius: 11px;
}
QPushButton {
    background: #1a1f26;
    color: #e7e9ed;
    border: 1px solid #303741;
    border-radius: 7px;
    padding: 9px 13px;
    font-weight: 600;
}
QPushButton:hover { background: #242a33; border-color: #687281; }
QPushButton:disabled { color: #626a75; background: #14181e; border-color: #252a32; }
QPushButton#Primary {
    background: #d8393e;
    color: #ffffff;
    border: 1px solid #e34e53;
}
QPushButton#Primary:hover { background: #e34e53; }
QPushButton#Danger {
    background: #35191b;
    color: #ff8588;
    border: 1px solid #783238;
}
QPushButton#Nav {
    background: transparent;
    border: 0;
    text-align: left;
    padding: 11px 13px;
    color: #a4acb7;
}
QPushButton#Nav:checked {
    background: #29191c;
    color: #ff777b;
    border-left: 3px solid #e34e53;
}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    background: #0d1014;
    color: #e7e9ed;
    border: 1px solid #303741;
    border-radius: 6px;
    padding: 7px;
    selection-background-color: #a93237;
}
QTableWidget {
    background: #0d1014;
    alternate-background-color: #14181e;
    color: #e7e9ed;
    gridline-color: #303741;
    border: 1px solid #303741;
    selection-background-color: #492126;
    selection-color: #ffffff;
}
QHeaderView::section {
    background: #1a1f26;
    color: #aeb6c1;
    border: 0;
    border-right: 1px solid #303741;
    border-bottom: 1px solid #303741;
    padding: 7px;
    font-weight: 600;
}
QTableCornerButton::section { background: #1a1f26; border: 0; }
QComboBox::drop-down { border: 0; width: 22px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; }
QCheckBox::indicator:checked { background: #d8393e; border: 1px solid #ef6c70; }
QStatusBar { background: #111419; color: #929aa6; border-top: 1px solid #252a32; }
"""


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def configure_application_font(app):
    import matplotlib

    font_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    font_id = QFontDatabase.addApplicationFont(str(font_dir / "DejaVuSans.ttf"))
    if font_id < 0:
        raise RuntimeError(f"could not load the bundled application font from {font_dir}")
    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        raise RuntimeError("Qt loaded the bundled application font without registering a family")
    bold_font_id = QFontDatabase.addApplicationFont(str(font_dir / "DejaVuSans-Bold.ttf"))
    if bold_font_id < 0:
        raise RuntimeError(f"could not load the bundled bold application font from {font_dir}")
    app.setFont(QFont(families[0], 10))


class SpectrumPlot(pg.PlotWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent, background="#0d1014")
        self.showGrid(x=True, y=True, alpha=0.18)
        self.setLabel("bottom", "Frequency (MHz)", color="#aeb6c1")
        self.setLabel("left", "Power (uncalibrated, dB)", color="#aeb6c1")
        self.getAxis("bottom").setTextPen("#aeb6c1")
        self.getAxis("left").setTextPen("#aeb6c1")
        self.getAxis("bottom").setPen("#3a414c")
        self.getAxis("left").setPen("#3a414c")
        self.getViewBox().setBorder(pg.mkPen("#303741"))
        self.getPlotItem().setClipToView(True)
        self.getPlotItem().setDownsampling(auto=True, mode="peak")
        self.curve = self.plot([], [], pen=pg.mkPen("#f05b60", width=1.6))
        self.rest_line = pg.InfiniteLine(
            pos=HI_REST_FREQ_HZ / 1e6,
            angle=90,
            movable=False,
            pen=pg.mkPen("#e9a1a3", width=1, style=Qt.PenStyle.DashLine),
        )
        self.addItem(self.rest_line)
        self.empty_label = QLabel("Open a spectrum or start an RTL-SDR capture", self)
        self.empty_label.setObjectName("Muted")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.empty_label.setStyleSheet("background: transparent;")
        self.empty_label.resize(390, 34)
        self._position_empty_label()
        self.getViewBox().sigResized.connect(self._position_empty_label)
        self.empty_label.show()

    def _position_empty_label(self):
        view = self.getViewBox().sceneBoundingRect()
        if view.isValid():
            point = self.mapFromScene(view.center())
            self.empty_label.move(point.x() - self.empty_label.width() // 2,
                                  point.y() - self.empty_label.height() // 2)

    def set_spectrum(self, frequency_hz, power_db):
        frequency_mhz = np.asarray(frequency_hz, dtype=float) / 1e6
        power_db = np.asarray(power_db, dtype=float)
        if frequency_mhz.ndim != 1 or power_db.shape != frequency_mhz.shape:
            raise ValueError("spectrum frequency and power arrays must have matching one-dimensional shapes")
        if not frequency_mhz.size or not np.all(np.isfinite(frequency_mhz)) or not np.all(np.isfinite(power_db)):
            raise ValueError("spectrum contains no finite data")
        self.curve.setData(frequency_mhz, power_db)
        self.empty_label.hide()
        visible = frequency_mhz.min() <= HI_REST_FREQ_HZ / 1e6 <= frequency_mhz.max()
        self.rest_line.setVisible(visible)
        self.setXRange(float(frequency_mhz.min()), float(frequency_mhz.max()), padding=0.02)


class SpectrumFileWorker(QThread):
    loaded = Signal(object, object, int, str, object)
    failed = Signal(str)

    def __init__(self, path, center_hz, sample_rate, nfft, parent=None):
        super().__init__(parent)
        self.path = Path(path)
        self.center_hz = center_hz
        self.sample_rate = sample_rate
        self.nfft = nfft

    def run(self):
        try:
            if self.path.suffix.lower() == ".cu8":
                metadata_path = self.path.with_suffix(".json")
                metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
                if not isinstance(metadata, dict):
                    raise ValueError("metadata sidecar must contain a JSON object")
                expected_hash = metadata.get("sha256")
                if expected_hash and not isinstance(expected_hash, str):
                    raise ValueError("metadata SHA-256 must be a hexadecimal string")
                checksum = hashlib.sha256() if expected_hash else None
                if expected_hash:
                    expected_hash = expected_hash.lower()
                try:
                    center_hz = float(
                        metadata.get("center_frequency_hz", metadata.get("center_hz", self.center_hz))
                    )
                    sample_rate = float(metadata.get("sample_rate_hz", self.sample_rate))
                    nfft = int(metadata.get("nfft", metadata.get("fft_size", self.nfft)))
                except (TypeError, ValueError) as exc:
                    raise ValueError("metadata contains invalid frequency, sample rate or FFT size") from exc
                if not np.isfinite(center_hz) or center_hz <= 0:
                    raise ValueError("center frequency in metadata must be a positive finite value")
                if not np.isfinite(sample_rate) or sample_rate <= 0 or nfft < 2:
                    raise ValueError("sample rate and FFT size in metadata must be positive")

                def blocks():
                    for block in iter_cu8_blocks(
                        self.path, block_samples=2 ** 18, hasher=checksum
                    ):
                        if self.isInterruptionRequested():
                            return
                        yield block

                try:
                    psd, averages = averaged_spectrum(blocks(), nfft, sample_rate)
                except ValueError:
                    if self.isInterruptionRequested():
                        return
                    raise
                if self.isInterruptionRequested():
                    return
                if checksum is not None and checksum.hexdigest().lower() != expected_hash:
                    raise ValueError("recording SHA-256 does not match its metadata sidecar")
                frequency_hz = freq_axis(center_hz, sample_rate, nfft)
                power = 10.0 * np.log10(np.maximum(psd, np.finfo(float).tiny))
                metadata = {
                    **metadata,
                    "center_frequency_hz": center_hz,
                    "sample_rate_hz": sample_rate,
                    "nfft": nfft,
                    "averages": averages,
                    "source_format": "cu8",
                    "calibration_status": "uncalibrated",
                }
            elif self.path.suffix.lower() == ".csv":
                data = np.loadtxt(self.path, delimiter=",", skiprows=1, ndmin=2)
                if data.shape[1] != 2 or data.shape[0] < 2:
                    raise ValueError("CSV must contain at least two rows and the columns freq_hz,power_arb_per_hz")
                frequency_hz, psd = data[:, 0], data[:, 1]
                if (not np.all(np.isfinite(data)) or np.any(psd < 0)
                        or np.any(np.diff(frequency_hz) <= 0)):
                    raise ValueError("CSV frequency must increase strictly; all values must be finite and power non-negative")
                power = 10.0 * np.log10(np.maximum(psd, np.finfo(float).tiny))
                averages = 0
                metadata = {"source_format": "spectrum CSV", "calibration_status": "uncalibrated"}
            else:
                raise ValueError("supported input formats are .cu8 and NOMAD spectrum .csv")
            self.loaded.emit(frequency_hz, power, int(averages), self.path.name, metadata)
        except (OSError, TypeError, ValueError) as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")


class CaptureWorker(QThread):
    connected = Signal()
    spectrum_updated = Signal(object, object, int)
    progress = Signal(float, int)
    completed = Signal(str, dict)
    failed = Signal(str)

    chunk_samples = 2 ** 17

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.settings.setdefault("session_id", str(uuid.uuid4()))

    @staticmethod
    def _write_metadata(path, metadata):
        temp_path = path.with_suffix(path.suffix + ".tmp")
        temp_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        os.replace(temp_path, path)

    def run(self):
        sdr = None
        partial_path = None
        final_path = None
        metadata = {}
        failure = None
        start_utc = datetime.now(timezone.utc)
        start_clock = time.monotonic()
        total_samples = 0
        clipped_values = 0
        try:
            from rtlsdr import RtlSdr

            sdr = RtlSdr(device_index=self.settings["device_index"])
            sdr.sample_rate = self.settings["sample_rate_hz"]
            sdr.center_freq = self.settings["center_frequency_hz"]
            sdr.freq_correction = self.settings["frequency_correction_ppm"]
            sdr.gain = self.settings["gain_db"]
            sample_rate = float(sdr.sample_rate)
            center_hz = float(sdr.center_freq)
            actual_gain = None if self.settings["gain_db"] == "auto" else float(sdr.gain)
            actual_ppm = int(sdr.freq_correction)
            if sample_rate <= 0 or center_hz <= 0:
                raise RuntimeError("RTL-SDR returned invalid frequency or sample-rate settings")
            self.settings["requested_sample_rate_hz"] = self.settings["sample_rate_hz"]
            self.settings["requested_center_frequency_hz"] = self.settings["center_frequency_hz"]
            self.settings["requested_gain_db"] = self.settings["gain_db"]
            self.settings["sample_rate_hz"] = sample_rate
            self.settings["center_frequency_hz"] = center_hz
            self.settings["frequency_correction_ppm"] = actual_ppm
            self.settings["actual_gain_db"] = actual_gain

            output_dir = Path(self.settings["output_dir"]).expanduser()
            output_dir.mkdir(parents=True, exist_ok=True)
            start_utc = datetime.now(timezone.utc)
            start_clock = time.monotonic()
            stamp = start_utc.strftime("%Y%m%dT%H%M%S.%fZ")
            partial_path = output_dir / f"nomad_{stamp}.partial.cu8"
            final_path = output_dir / f"nomad_{stamp}.cu8"
            accumulator = SpectrumAccumulator(
                self.settings["nfft"], sample_rate, window="hann"
            )
            frequency_hz = freq_axis(center_hz, sample_rate, self.settings["nfft"])
            self.connected.emit()

            last_update = 0.0
            with partial_path.open("wb") as raw_file:
                while not self.isInterruptionRequested():
                    elapsed = time.monotonic() - start_clock
                    if elapsed >= self.settings["duration_s"]:
                        break
                    raw = np.asarray(sdr.read_bytes(self.chunk_samples * 2), dtype=np.uint8)
                    if raw.size == 0:
                        raise RuntimeError("RTL-SDR returned an empty sample block")
                    if raw.size % 2:
                        raise RuntimeError("RTL-SDR returned an odd I/Q byte count; capture stopped to preserve sample alignment")
                    raw.tofile(raw_file)
                    total_samples += raw.size // 2
                    clipped_values += int(np.count_nonzero((raw == 0) | (raw == 255)))

                    result = accumulator.update(cu8_to_complex(raw))
                    elapsed = time.monotonic() - start_clock
                    self.progress.emit(elapsed, total_samples)
                    if result is not None and elapsed - last_update >= 0.25:
                        psd, averages = result
                        power_db = 10.0 * np.log10(np.maximum(psd, np.finfo(float).tiny))
                        self.spectrum_updated.emit(frequency_hz, power_db, averages)
                        last_update = elapsed

            if accumulator.segment_count:
                psd, averages = accumulator.result()
                power_db = 10.0 * np.log10(np.maximum(psd, np.finfo(float).tiny))
                self.spectrum_updated.emit(frequency_hz, power_db, averages)
            if not total_samples:
                raise RuntimeError("no I/Q samples were captured")
        except Exception as exc:
            failure = f"{type(exc).__name__}: {exc}"
        finally:
            if sdr is not None:
                try:
                    sdr.close()
                except Exception as exc:
                    suffix = f"RTL-SDR close failed: {type(exc).__name__}: {exc}"
                    failure = f"{failure}\n{suffix}" if failure else suffix

        if failure:
            if partial_path is not None and partial_path.exists():
                metadata = self._metadata(
                    partial_path, start_utc, total_samples, clipped_values,
                    self.settings, datetime.now(timezone.utc), "interrupted by error",
                )
                try:
                    metadata["sha256"] = _sha256_file(partial_path)
                    self._write_metadata(partial_path.with_suffix(".json"), metadata)
                    failure += f"\nPartial I/Q recording preserved at {partial_path}"
                except OSError as exc:
                    failure += f"\nCould not write partial-recording metadata: {exc}"
            self.failed.emit(failure)
            return

        try:
            if partial_path is None or final_path is None or not partial_path.exists():
                raise RuntimeError("capture ended without creating a recording")
            os.replace(partial_path, final_path)
            end_utc = datetime.now(timezone.utc)
            end_reason = "stopped by user" if self.isInterruptionRequested() else "duration reached"
            metadata = self._metadata(
                final_path, start_utc, total_samples, clipped_values,
                self.settings, end_utc, end_reason,
            )
            metadata["sha256"] = _sha256_file(final_path)
            self._write_metadata(final_path.with_suffix(".json"), metadata)
            self.completed.emit(str(final_path), metadata)
        except (OSError, RuntimeError) as exc:
            retained = final_path if final_path is not None and final_path.exists() else partial_path
            self.failed.emit(f"{type(exc).__name__}: {exc}\nRecording data retained at {retained}")

    @staticmethod
    def _metadata(path, start_utc, total_samples, clipped_values, settings, end_utc, end_reason):
        duration_s = total_samples / settings["sample_rate_hz"]
        observation = settings.get("observation_metadata", {})
        return {
            "metadata_schema_version": 1,
            "session_id": settings["session_id"],
            "file": path.name,
            "format": "cu8",
            "sample_format": "unsigned 8-bit interleaved I,Q",
            "start_utc": start_utc.isoformat(),
            "end_utc": end_utc.isoformat() if end_utc else None,
            "operator": observation.get("operator"),
            "target_name": observation.get("target_name"),
            "coordinate_systems": {
                "equatorial": "ICRS",
                "galactic": "Galactic",
                "horizontal": "Alt-Az",
            },
            "coordinates": observation.get("coordinates", {}),
            "antenna_id": observation.get("antenna_id"),
            "rf_configuration": observation.get("rf_configuration"),
            "ambient_temp_c": observation.get("ambient_temp_c"),
            "weather": observation.get("weather"),
            "observing_notes": observation.get("observing_notes"),
            "sample_count": total_samples,
            "duration_s": duration_s,
            "center_frequency_hz": settings["center_frequency_hz"],
            "requested_center_frequency_hz": settings.get("requested_center_frequency_hz", settings["center_frequency_hz"]),
            "sample_rate_hz": settings["sample_rate_hz"],
            "bandwidth_hz": settings["sample_rate_hz"],
            "bandwidth_note": "Nominal complex-sample bandwidth; usable passband not measured.",
            "requested_sample_rate_hz": settings.get("requested_sample_rate_hz", settings["sample_rate_hz"]),
            "nfft": settings["nfft"],
            "window": "hann",
            "sdr_settings": {
                "device_index": settings["device_index"],
                "frequency_correction_ppm": settings["frequency_correction_ppm"],
                "gain_mode": "automatic" if settings["requested_gain_db"] == "auto" else "manual",
                "requested_gain_db": settings["requested_gain_db"],
                "actual_gain_db": settings.get("actual_gain_db"),
            },
            "gain_mode": "automatic" if settings["requested_gain_db"] == "auto" else "manual",
            "requested_gain_db": settings["requested_gain_db"],
            "gain_db": settings.get("actual_gain_db"),
            "frequency_correction_ppm": settings["frequency_correction_ppm"],
            "iq_values_at_0_or_255": clipped_values,
            "iq_rail_fraction": clipped_values / (2 * total_samples) if total_samples else 0.0,
            "sha256": None,
            "sample_loss_count": None,
            "sample_loss_note": "The synchronous RTL-SDR API does not expose a trustworthy dropped-sample counter.",
            "calibration_status": "uncalibrated",
            "calibration_parameters": None,
            "power_units": "arbitrary",
            "software_version": __version__,
            "pipeline_commit": None,
            "end_reason": end_reason,
        }


class MetricCard(QFrame):
    def __init__(self, title, value, detail="", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        eyebrow = QLabel(title.upper())
        eyebrow.setObjectName("Eyebrow")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("Value")
        self.detail_label = QLabel(detail)
        self.detail_label.setObjectName("Muted")
        layout.addWidget(eyebrow)
        layout.addSpacing(6)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)

    def set_value(self, value, detail=None):
        self.value_label.setText(value)
        if detail is not None:
            self.detail_label.setText(detail)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NOMAD Observatory")
        self.resize(1440, 900)
        self.setMinimumSize(1080, 720)
        self.setStyleSheet(_STYLE)
        self.capture_worker = None
        self.file_worker = None
        self.close_after_capture = False
        self.archive_database = Path.home() / "NOMAD" / "data" / "nomad_archive.sqlite3"
        self._build_ui()
        self._update_config_metrics()
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("Root")
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(root)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(17, 22, 14, 18)
        brand_row = QHBoxLayout()
        mark = QLabel("N")
        mark.setObjectName("BrandMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setFixedSize(38, 38)
        brand = QLabel("NOMAD")
        brand.setObjectName("BrandName")
        brand_row.addWidget(mark)
        brand_row.addSpacing(10)
        brand_row.addWidget(brand)
        brand_row.addStretch()
        side_layout.addLayout(brand_row)
        subtitle = QLabel("RADIO OBSERVATORY")
        subtitle.setObjectName("Eyebrow")
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(28)

        self.nav_buttons = []
        for label, page_index, enabled in (
            ("Overview", 0, True),
            ("Acquisition", 1, True),
            ("Spectrum", 2, True),
            ("Archive", 3, True),
            ("Calibration  ·  Planned", 0, False),
            ("H I Analysis  ·  Planned", 0, False),
        ):
            button = QPushButton(label)
            button.setObjectName("Nav")
            button.setCheckable(enabled)
            button.setEnabled(enabled)
            button.clicked.connect(lambda checked=False, i=page_index: self._set_page(i))
            self.nav_buttons.append(button)
            side_layout.addWidget(button)
        self.nav_buttons[0].setChecked(True)
        support_button = QPushButton("Support NOMAD ↗")
        support_button.setObjectName("Nav")
        support_button.clicked.connect(self.open_support_page)
        side_layout.addWidget(support_button)
        side_layout.addStretch()

        instrument_note = QLabel("INSTRUMENT")
        instrument_note.setObjectName("Eyebrow")
        side_layout.addWidget(instrument_note)
        instrument_status = QLabel("RTL-SDR · NOT CONNECTED")
        instrument_status.setObjectName("Muted")
        instrument_status.setWordWrap(True)
        self.instrument_status = instrument_status
        side_layout.addWidget(instrument_status)
        layout.addWidget(sidebar)

        content = QWidget()
        content.setObjectName("Content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 20, 28, 12)
        content_layout.setSpacing(16)
        header = QHBoxLayout()
        title_block = QVBoxLayout()
        self.page_title = QLabel("Observatory overview")
        self.page_title.setObjectName("PageTitle")
        self.page_subtitle = QLabel("Acquisition status and scientific data products")
        self.page_subtitle.setObjectName("Muted")
        title_block.addWidget(self.page_title)
        title_block.addWidget(self.page_subtitle)
        header.addLayout(title_block)
        header.addStretch()
        self.state_badge = QLabel("●  IDLE")
        self.state_badge.setObjectName("StatusValue")
        self.state_badge.setStyleSheet("padding: 8px 12px; background: #211619; border-radius: 8px;")
        header.addWidget(self.state_badge)
        self.header_stop_button = QPushButton("Stop capture")
        self.header_stop_button.setObjectName("Danger")
        self.header_stop_button.clicked.connect(self.stop_capture)
        self.header_stop_button.hide()
        header.addWidget(self.header_stop_button)
        header.addSpacing(12)
        self.utc_label = QLabel("UTC --:--:--")
        self.utc_label.setObjectName("Muted")
        header.addWidget(self.utc_label)
        content_layout.addLayout(header)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_dashboard())
        self.pages.addWidget(self._build_acquisition())
        self.pages.addWidget(self._build_spectrum_page())
        self.pages.addWidget(self._build_archive_page())
        content_layout.addWidget(self.pages, 1)

        footer = QHBoxLayout()
        footer_label = QLabel("NOMAD  ·  PHASE 2 PREVIEW  ·  ALL POWER VALUES UNCALIBRATED")
        footer_label.setObjectName("Eyebrow")
        footer.addWidget(footer_label)
        footer.addStretch()
        self.footer_status = QLabel("Ready")
        self.footer_status.setObjectName("Muted")
        footer.addWidget(self.footer_status)
        content_layout.addLayout(footer)
        layout.addWidget(content, 1)

    def _build_dashboard(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(18)
        cards = QHBoxLayout()
        self.device_card = MetricCard("Receiver", "Not connected", "RTL-SDR status")
        self.frequency_card = MetricCard("Center frequency", "1420.405752 MHz", "Configured; not calibrated")
        self.rate_card = MetricCard("Sample rate", "2.400 MS/s", "Requested")
        self.calibration_card = MetricCard("Calibration", "NOT CALIBRATED", "Power remains arbitrary")
        for card in (self.device_card, self.frequency_card, self.rate_card, self.calibration_card):
            cards.addWidget(card, 1)
        layout.addLayout(cards)

        overview = QFrame()
        overview.setObjectName("Card")
        overview_layout = QVBoxLayout(overview)
        overview_layout.setContentsMargins(20, 18, 20, 18)
        eyebrow = QLabel("CURRENT WORKFLOW")
        eyebrow.setObjectName("Eyebrow")
        overview_layout.addWidget(eyebrow)
        heading = QLabel("Acquire, inspect, preserve")
        heading.setObjectName("Value")
        overview_layout.addWidget(heading)
        description = QLabel(
            "Capture raw RTL-SDR I/Q data or inspect an existing .cu8 recording / spectrum CSV. "
            "The original recording is retained with a metadata sidecar."
        )
        description.setObjectName("Muted")
        description.setWordWrap(True)
        overview_layout.addWidget(description)
        overview_layout.addSpacing(8)
        buttons = QHBoxLayout()
        acquire = QPushButton("Configure acquisition")
        acquire.setObjectName("Primary")
        acquire.clicked.connect(lambda: self._set_page(1))
        open_file = QPushButton("Open data file")
        open_file.clicked.connect(self.open_data_file)
        buttons.addWidget(acquire)
        buttons.addWidget(open_file)
        buttons.addStretch()
        overview_layout.addLayout(buttons)
        layout.addWidget(overview)

        roadmap = QFrame()
        roadmap.setObjectName("Card")
        roadmap_layout = QVBoxLayout(roadmap)
        roadmap_layout.setContentsMargins(20, 16, 20, 16)
        roadmap_title = QLabel("Scientific workflow roadmap")
        roadmap_title.setObjectName("Eyebrow")
        roadmap_layout.addWidget(roadmap_title)
        roadmap_body = QLabel(
            "Phase 1  Acquisition + spectrum  ·  In this version\n"
            "Phase 2  Waterfall, recording integrity and session archive\n"
            "Phase 3  H I calibration, Doppler analysis, fitting and uncertainties"
        )
        roadmap_body.setObjectName("Muted")
        roadmap_body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        roadmap_layout.addWidget(roadmap_body)
        layout.addWidget(roadmap)

        spectrum_card = QFrame()
        spectrum_card.setObjectName("Card")
        spectrum_layout = QVBoxLayout(spectrum_card)
        spectrum_layout.setContentsMargins(12, 12, 12, 8)
        spectrum_header = QHBoxLayout()
        spectrum_heading = QLabel("LIVE / LAST LOADED SPECTRUM")
        spectrum_heading.setObjectName("Eyebrow")
        full_spectrum = QPushButton("Open spectrum view")
        full_spectrum.clicked.connect(lambda: self._set_page(2))
        spectrum_header.addWidget(spectrum_heading)
        spectrum_header.addStretch()
        spectrum_header.addWidget(full_spectrum)
        spectrum_layout.addLayout(spectrum_header)
        self.dashboard_plot = SpectrumPlot()
        self.dashboard_plot.setMinimumHeight(220)
        spectrum_layout.addWidget(self.dashboard_plot, 1)
        layout.addWidget(spectrum_card, 1)
        return page

    def _build_acquisition(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(18)

        panel = QFrame()
        panel.setObjectName("Card")
        panel.setFixedWidth(360)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 18, 18, 18)
        panel_layout.setSpacing(13)
        heading = QLabel("RTL-SDR capture")
        heading.setObjectName("Value")
        panel_layout.addWidget(heading)
        hint = QLabel("Settings are applied when the capture starts. Driver and USB errors are shown explicitly.")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        panel_layout.addWidget(hint)

        form = QFormLayout()
        form.setVerticalSpacing(11)
        self.device_index = QSpinBox()
        self.device_index.setRange(0, 15)
        self.device_index.setValue(0)
        form.addRow("Device index", self.device_index)

        self.center_frequency = QDoubleSpinBox()
        self.center_frequency.setRange(24.0, 1766.0)
        self.center_frequency.setDecimals(6)
        self.center_frequency.setValue(HI_REST_FREQ_HZ / 1e6)
        self.center_frequency.setSuffix(" MHz")
        form.addRow("Center frequency", self.center_frequency)

        self.sample_rate = QComboBox()
        for rate in (0.24, 0.48, 0.96, 1.024, 1.2, 1.8, 2.048, 2.4, 2.56, 3.2):
            self.sample_rate.addItem(f"{rate:g} MS/s", rate * 1e6)
        self.sample_rate.setCurrentIndex(7)
        self.sample_rate.currentIndexChanged.connect(self._update_config_metrics)
        self.center_frequency.valueChanged.connect(self._update_config_metrics)
        form.addRow("Sample rate", self.sample_rate)

        self.auto_gain = QCheckBox("Automatic gain")
        self.auto_gain.setChecked(False)
        self.auto_gain.toggled.connect(lambda automatic: self.gain_db.setEnabled(not automatic))
        form.addRow("Gain mode", self.auto_gain)
        self.gain_db = QDoubleSpinBox()
        self.gain_db.setRange(0.0, 50.0)
        self.gain_db.setDecimals(1)
        self.gain_db.setValue(19.7)
        self.gain_db.setSuffix(" dB")
        form.addRow("Manual gain", self.gain_db)

        self.ppm = QSpinBox()
        self.ppm.setRange(-1000, 1000)
        self.ppm.setSuffix(" ppm")
        form.addRow("Frequency correction", self.ppm)

        self.duration = QSpinBox()
        self.duration.setRange(1, 86400)
        self.duration.setValue(60)
        self.duration.setSuffix(" s")
        form.addRow("Capture duration", self.duration)

        self.nfft = QComboBox()
        for size in (1024, 2048, 4096, 8192, 16384):
            self.nfft.addItem(str(size), size)
        self.nfft.setCurrentText("4096")
        form.addRow("FFT size", self.nfft)
        panel_layout.addLayout(form)

        path_row = QHBoxLayout()
        self.output_dir = QLineEdit(str(Path.home() / "NOMAD" / "data" / "raw"))
        choose_dir = QPushButton("Browse")
        choose_dir.clicked.connect(self.choose_output_dir)
        path_row.addWidget(self.output_dir, 1)
        path_row.addWidget(choose_dir)
        panel_layout.addWidget(QLabel("Raw data directory"))
        panel_layout.addLayout(path_row)

        self.start_button = QPushButton("Start acquisition")
        self.start_button.setObjectName("Primary")
        self.start_button.clicked.connect(self.start_capture)
        self.stop_button = QPushButton("Stop and save")
        self.stop_button.setObjectName("Danger")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_capture)
        panel_layout.addWidget(self.start_button)
        panel_layout.addWidget(self.stop_button)

        self.capture_progress = QLabel("No active capture")
        self.capture_progress.setObjectName("Muted")
        self.capture_progress.setWordWrap(True)
        panel_layout.addWidget(self.capture_progress)
        panel_layout.addStretch()
        note = QLabel("Linux requires librtlsdr, a supported RTL-SDR driver and device access permissions.")
        note.setObjectName("Muted")
        note.setWordWrap(True)
        panel_layout.addWidget(note)
        layout.addWidget(panel)

        info = QFrame()
        info.setObjectName("Card")
        info_layout = QVBoxLayout(info)
        info_layout.setContentsMargins(20, 18, 20, 18)
        info_title = QLabel("Acquisition integrity")
        info_title.setObjectName("Value")
        info_layout.addWidget(info_title)
        info_text = QLabel(
            "NOMAD saves the interleaved unsigned 8-bit I/Q stream without converting the original bytes. "
            "A JSON sidecar records the settings, sample count, elapsed time and observed rail-value fraction.\n\n"
            "The current synchronous driver does not expose a trustworthy dropped-sample counter. "
            "The application reports this limitation rather than claiming that no samples were lost.\n\n"
            "The spectrum is displayed in arbitrary dB and is not a calibrated temperature measurement."
        )
        info_text.setObjectName("Muted")
        info_text.setWordWrap(True)
        info_layout.addWidget(info_text)
        metadata_title = QLabel("Observation metadata (optional)")
        metadata_title.setObjectName("Eyebrow")
        info_layout.addWidget(metadata_title)

        self.operator_field = QLineEdit()
        self.operator_field.setPlaceholderText("Observer name or initials")
        self.target_field = QLineEdit()
        self.target_field.setPlaceholderText("Target or pointing description")
        metadata_form = QFormLayout()
        metadata_form.setVerticalSpacing(7)
        metadata_form.addRow("Operator", self.operator_field)
        metadata_form.addRow("Target", self.target_field)

        self.ra_field = self._metadata_number_field(0.0, 360.0, "RA (deg, ICRS)")
        self.dec_field = self._metadata_number_field(-90.0, 90.0, "Dec (deg, ICRS)")
        metadata_form.addRow(
            "Equatorial coordinates",
            self._metadata_pair(self.ra_field, self.dec_field),
        )
        self.galactic_l_field = self._metadata_number_field(0.0, 360.0, "l (deg)")
        self.galactic_b_field = self._metadata_number_field(-90.0, 90.0, "b (deg)")
        metadata_form.addRow(
            "Galactic coordinates",
            self._metadata_pair(self.galactic_l_field, self.galactic_b_field),
        )
        self.azimuth_field = self._metadata_number_field(0.0, 360.0, "Azimuth (deg)")
        self.elevation_field = self._metadata_number_field(-90.0, 90.0, "Elevation (deg)")
        metadata_form.addRow(
            "Horizontal pointing",
            self._metadata_pair(self.azimuth_field, self.elevation_field),
        )
        self.antenna_field = QLineEdit()
        self.antenna_field.setPlaceholderText("Antenna identifier")
        metadata_form.addRow("Antenna ID", self.antenna_field)
        self.rf_configuration_field = QLineEdit()
        self.rf_configuration_field.setPlaceholderText("Filter/LNA, cables, power supply")
        metadata_form.addRow("RF configuration", self.rf_configuration_field)
        self.ambient_temp_field = self._metadata_number_field(-100.0, 100.0, "°C")
        self.weather_field = QLineEdit()
        self.weather_field.setPlaceholderText("Weather / conditions")
        metadata_form.addRow(
            "Environment",
            self._metadata_pair(self.ambient_temp_field, self.weather_field),
        )
        self.observing_notes_field = QLineEdit()
        self.observing_notes_field.setPlaceholderText("RFI and observation notes")
        metadata_form.addRow("Notes", self.observing_notes_field)
        info_layout.addLayout(metadata_form)
        info_layout.addStretch()
        layout.addWidget(info, 1)
        return page

    @staticmethod
    def _metadata_number_field(minimum, maximum, placeholder):
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        validator = QDoubleValidator(minimum, maximum, 6, field)
        validator.setLocale(QLocale())
        field.setValidator(validator)
        return field

    @staticmethod
    def _metadata_pair(first, second):
        pair = QHBoxLayout()
        pair.setSpacing(8)
        pair.addWidget(first)
        pair.addWidget(second)
        return pair

    @staticmethod
    def _optional_metadata_number(field, name, minimum, maximum, maximum_exclusive=False):
        text = field.text().strip()
        if not text:
            return None
        locale = field.validator().locale()
        value, valid = locale.toDouble(text)
        if (not valid or not np.isfinite(value) or value < minimum or value > maximum
                or (maximum_exclusive and value == maximum)):
            raise ValueError(f"{name} must be between {minimum:g} and {maximum:g}")
        return value

    def _observation_metadata(self):
        coordinates = {
            "equatorial_ra_deg": self._optional_metadata_number(
                self.ra_field, "Right ascension", 0.0, 360.0, maximum_exclusive=True
            ),
            "equatorial_dec_deg": self._optional_metadata_number(
                self.dec_field, "Declination", -90.0, 90.0
            ),
            "galactic_longitude_deg": self._optional_metadata_number(
                self.galactic_l_field, "Galactic longitude", 0.0, 360.0, maximum_exclusive=True
            ),
            "galactic_latitude_deg": self._optional_metadata_number(
                self.galactic_b_field, "Galactic latitude", -90.0, 90.0
            ),
            "azimuth_deg": self._optional_metadata_number(
                self.azimuth_field, "Azimuth", 0.0, 360.0, maximum_exclusive=True
            ),
            "elevation_deg": self._optional_metadata_number(
                self.elevation_field, "Elevation", -90.0, 90.0
            ),
        }
        coordinate_pairs = (
            ("equatorial_ra_deg", "equatorial_dec_deg", "RA and Dec"),
            ("galactic_longitude_deg", "galactic_latitude_deg", "Galactic longitude and latitude"),
            ("azimuth_deg", "elevation_deg", "Azimuth and elevation"),
        )
        for first, second, label in coordinate_pairs:
            if (coordinates[first] is None) != (coordinates[second] is None):
                raise ValueError(f"enter both values for {label}, or leave both blank")
        return {
            "operator": self.operator_field.text().strip() or None,
            "target_name": self.target_field.text().strip() or None,
            "coordinates": coordinates,
            "antenna_id": self.antenna_field.text().strip() or None,
            "rf_configuration": self.rf_configuration_field.text().strip() or None,
            "ambient_temp_c": self._optional_metadata_number(
                self.ambient_temp_field, "Ambient temperature", -100.0, 100.0
            ),
            "weather": self.weather_field.text().strip() or None,
            "observing_notes": self.observing_notes_field.text().strip() or None,
        }

    def _build_spectrum_page(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        self.spectrum_title = QLabel("No spectrum loaded")
        self.spectrum_title.setObjectName("Value")
        toolbar.addWidget(self.spectrum_title)
        toolbar.addStretch()
        open_button = QPushButton("Open .cu8 / .csv")
        open_button.clicked.connect(self.open_data_file)
        toolbar.addWidget(open_button)
        toolbar.addSpacing(8)
        self.average_label = QLabel("FFT averages: —")
        self.average_label.setObjectName("Muted")
        toolbar.addWidget(self.average_label)
        layout.addLayout(toolbar)

        plot_card = QFrame()
        plot_card.setObjectName("Card")
        plot_layout = QVBoxLayout(plot_card)
        plot_layout.setContentsMargins(10, 10, 10, 10)
        self.plot = SpectrumPlot()
        plot_layout.addWidget(self.plot, 1)
        layout.addWidget(plot_card, 1)
        notice = QLabel(
            "Dashed line: H I rest frequency. Frequency is topocentric; displayed power is uncalibrated."
        )
        notice.setObjectName("Muted")
        layout.addWidget(notice)
        return page

    def _build_archive_page(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        heading = QHBoxLayout()
        title = QLabel("Observation sessions")
        title.setObjectName("Value")
        heading.addWidget(title)
        heading.addStretch()
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self._refresh_archive)
        heading.addWidget(refresh_button)
        self.open_archive_button = QPushButton("Open selected recording")
        self.open_archive_button.setEnabled(False)
        self.open_archive_button.clicked.connect(self._open_selected_archive_capture)
        heading.addWidget(self.open_archive_button)
        card_layout.addLayout(heading)

        self.archive_status_label = QLabel("The local catalogue is created after the first completed capture.")
        self.archive_status_label.setObjectName("Muted")
        card_layout.addWidget(self.archive_status_label)

        self.archive_table = QTableWidget(0, 6)
        self.archive_table.setHorizontalHeaderLabels(
            ("UTC start", "Target", "Center (MHz)", "Duration", "Samples", "SHA-256")
        )
        self.archive_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.archive_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.archive_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.archive_table.verticalHeader().setVisible(False)
        header = self.archive_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        self.archive_table.itemSelectionChanged.connect(self._archive_selection_changed)
        card_layout.addWidget(self.archive_table, 1)

        note = QLabel(
            "The SQLite catalogue indexes the original .cu8 file and its JSON sidecar. "
            "It does not contain calibrated spectra or FITS products."
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        card_layout.addWidget(note)
        layout.addWidget(card, 1)
        return page

    def _set_page(self, index):
        self.pages.setCurrentIndex(index)
        for button in self.nav_buttons:
            button.setChecked(False)
        self.nav_buttons[index].setChecked(True)
        titles = (
            ("Observatory overview", "Acquisition status and scientific data products"),
            ("Acquisition", "Configure the RTL-SDR and preserve raw I/Q samples"),
            ("Spectrum", "Inspect uncalibrated frequency-domain data"),
            ("Archive", "Browse indexed observation sessions and original recordings"),
        )
        self.page_title.setText(titles[index][0])
        self.page_subtitle.setText(titles[index][1])
        if index == 3:
            self._refresh_archive()

    def open_support_page(self):
        url = QUrl("https://gofund.me/8a8d8307a")
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(
                self,
                "Could not open support page",
                f"Open this URL in a browser to support the project:\n{url.toString()}",
            )

    def _refresh_archive(self):
        try:
            captures = list_captures(self.archive_database)
        except (OSError, sqlite3.Error, TypeError, ValueError) as exc:
            self.archive_table.setRowCount(0)
            self.archive_status_label.setText(f"Could not read the archive: {type(exc).__name__}: {exc}")
            self.footer_status.setText("Archive read failed")
            return

        self.archive_table.setRowCount(len(captures))
        for row, capture in enumerate(captures):
            values = (
                capture["start_utc"],
                capture["target_name"] or "—",
                f"{capture['center_frequency_hz'] / 1e6:.6f}",
                f"{capture['duration_s']:.1f} s",
                f"{capture['sample_count']:,}",
                capture["sha256"][:12],
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, capture["raw_file"])
                self.archive_table.setItem(row, column, item)
        self.archive_status_label.setText(
            f"{len(captures)} session(s) · catalogue: {self.archive_database}"
            if captures
            else f"No sessions indexed · catalogue will be stored at {self.archive_database}"
        )
        self._archive_selection_changed()

    def _archive_selection_changed(self):
        self.open_archive_button.setEnabled(bool(self.archive_table.selectionModel().selectedRows()))

    def _open_selected_archive_capture(self):
        selected = self.archive_table.selectionModel().selectedRows()
        if not selected:
            return
        item = self.archive_table.item(selected[0].row(), 0)
        self._load_data_path(item.data(Qt.ItemDataRole.UserRole))

    def _update_clock(self):
        self.utc_label.setText(datetime.now(timezone.utc).strftime("UTC %H:%M:%S"))

    def _update_config_metrics(self):
        if not hasattr(self, "center_frequency"):
            return
        frequency = self.center_frequency.value()
        rate = self.sample_rate.currentData()
        self.frequency_card.set_value(f"{frequency:.6f} MHz", "Configured; not frequency-calibrated")
        self.rate_card.set_value(f"{rate / 1e6:.3f} MS/s", "Requested sample rate")

    def choose_output_dir(self):
        selected = QFileDialog.getExistingDirectory(self, "Select raw data directory", self.output_dir.text())
        if selected:
            self.output_dir.setText(selected)

    def open_data_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open NOMAD data",
            str(Path.home()),
            "NOMAD data (*.cu8 *.csv);;Raw I/Q recordings (*.cu8);;Spectrum CSV (*.csv)",
        )
        if not path:
            return
        self._load_data_path(path)

    def _load_data_path(self, path):
        if self.file_worker is not None and self.file_worker.isRunning():
            QMessageBox.information(self, "File load in progress", "Wait for the current file to finish loading.")
            return
        settings = {
            "center_hz": self.center_frequency.value() * 1e6,
            "sample_rate": self.sample_rate.currentData(),
            "nfft": self.nfft.currentData(),
        }
        self.file_worker = SpectrumFileWorker(str(path), **settings, parent=self)
        self.file_worker.loaded.connect(self._spectrum_loaded)
        self.file_worker.failed.connect(self._file_load_failed)
        self.file_worker.finished.connect(self._file_worker_finished)
        self.footer_status.setText(f"Loading {Path(path).name}…")
        self.file_worker.start()

    def _file_worker_finished(self):
        if self.file_worker is not None:
            self.file_worker.deleteLater()
        self.file_worker = None
        self._maybe_close_after_workers()

    def _file_load_failed(self, message):
        self.footer_status.setText("File load failed")
        QMessageBox.critical(self, "Could not open data", message)

    def _spectrum_loaded(self, frequency_hz, power_db, averages, name, metadata):
        try:
            self.plot.set_spectrum(frequency_hz, power_db)
            self.dashboard_plot.set_spectrum(frequency_hz, power_db)
        except ValueError as exc:
            self._file_load_failed(str(exc))
            return
        self.spectrum_title.setText(name)
        self.average_label.setText(f"FFT averages: {averages:,}" if averages else "FFT averages: n/a (CSV)")
        self.state_badge.setText("●  FILE LOADED")
        self.device_card.set_value("File loaded", metadata.get("source_format", "spectrum data"))
        center = metadata.get("center_frequency_hz")
        rate = metadata.get("sample_rate_hz")
        if center:
            self.frequency_card.set_value(f"{center / 1e6:.6f} MHz", "From capture metadata")
        if rate:
            self.rate_card.set_value(f"{rate / 1e6:.3f} MS/s", "From capture metadata")
        self.footer_status.setText("Spectrum ready · uncalibrated")
        self._set_page(2)

    def start_capture(self):
        if self.capture_worker is not None and self.capture_worker.isRunning():
            return
        if not self.output_dir.text().strip():
            QMessageBox.warning(self, "Output directory required", "Choose a directory for the raw recording.")
            return
        try:
            observation_metadata = self._observation_metadata()
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid observation metadata", str(exc))
            return
        settings = {
            "device_index": self.device_index.value(),
            "center_frequency_hz": self.center_frequency.value() * 1e6,
            "sample_rate_hz": self.sample_rate.currentData(),
            "gain_db": "auto" if self.auto_gain.isChecked() else self.gain_db.value(),
            "frequency_correction_ppm": self.ppm.value(),
            "duration_s": self.duration.value(),
            "nfft": self.nfft.currentData(),
            "output_dir": self.output_dir.text(),
            "observation_metadata": observation_metadata,
        }
        self.capture_worker = CaptureWorker(settings, self)
        self.capture_worker.connected.connect(self._capture_connected)
        self.capture_worker.spectrum_updated.connect(self._capture_spectrum_updated)
        self.capture_worker.progress.connect(self._capture_progress)
        self.capture_worker.completed.connect(self._capture_completed)
        self.capture_worker.failed.connect(self._capture_failed)
        self.capture_worker.finished.connect(self._capture_thread_finished)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.header_stop_button.setEnabled(True)
        self.header_stop_button.show()
        self.state_badge.setText("●  CONNECTING")
        self.footer_status.setText("Connecting to RTL-SDR…")
        self.capture_progress.setText("Waiting for receiver")
        self._set_page(1)
        self.capture_worker.start()

    def stop_capture(self):
        if self.capture_worker is not None and self.capture_worker.isRunning():
            self.capture_worker.requestInterruption()
            self.stop_button.setEnabled(False)
            self.header_stop_button.setEnabled(False)
            self.capture_progress.setText("Stopping safely and saving the recording…")
            self.footer_status.setText("Finishing current I/Q block…")

    def _capture_connected(self):
        self.instrument_status.setText("RTL-SDR · CONNECTED")
        self.device_card.set_value("Connected", "RTL-SDR capture active")
        self.state_badge.setText("●  CAPTURING")
        self.footer_status.setText("Recording raw I/Q")

    def _capture_spectrum_updated(self, frequency_hz, power_db, averages):
        try:
            self.plot.set_spectrum(frequency_hz, power_db)
            self.dashboard_plot.set_spectrum(frequency_hz, power_db)
        except ValueError as exc:
            self._capture_failed(str(exc))
            return
        self.spectrum_title.setText("Live spectrum")
        self.average_label.setText(f"FFT averages: {averages:,}")
        self._set_page(2)

    def _capture_progress(self, elapsed, samples):
        self.capture_progress.setText(
            f"Elapsed {elapsed:.1f} s  ·  {samples:,} complex samples\n"
            f"Target {self.duration.value()} s  ·  raw I/Q preserved"
        )

    def _capture_completed(self, path, metadata):
        archive_error = None
        try:
            register_capture(self.archive_database, path, metadata)
        except (OSError, sqlite3.Error, TypeError, ValueError) as exc:
            archive_error = f"{type(exc).__name__}: {exc}"
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.header_stop_button.hide()
        self.state_badge.setText("●  CAPTURE SAVED")
        self.instrument_status.setText("RTL-SDR · DISCONNECTED")
        self.device_card.set_value("Disconnected", "Capture saved")
        self.capture_progress.setText(
            f"Saved {metadata['sample_count']:,} complex samples\n{path}"
        )
        self.footer_status.setText(
            "Capture saved · archive index failed"
            if archive_error
            else "Capture saved with JSON metadata · uncalibrated"
        )
        if archive_error and self.pages.currentIndex() == 3:
            self.archive_status_label.setText(f"Capture saved, but catalogue indexing failed: {archive_error}")
        if self.pages.currentIndex() == 3 and not archive_error:
            self._refresh_archive()
        if not self.close_after_capture:
            details = (
                f"Raw I/Q and metadata saved:\n{path}\n\n"
                "The data is uncalibrated; dropped-sample count is not available from this driver."
            )
            if archive_error:
                details += (
                    "\n\nThe capture is safe, but it could not be added to the SQLite catalogue:\n"
                    f"{archive_error}"
                )
                QMessageBox.warning(self, "Capture saved; archive index failed", details)
            else:
                QMessageBox.information(self, "Capture complete", details)

    def _capture_failed(self, message):
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.header_stop_button.hide()
        self.state_badge.setText("●  ERROR")
        self.instrument_status.setText("RTL-SDR · DISCONNECTED")
        self.device_card.set_value("Unavailable", "See capture error")
        self.footer_status.setText("Acquisition failed")
        self.capture_progress.setText(message)
        if not self.close_after_capture:
            QMessageBox.critical(self, "RTL-SDR acquisition failed", message)

    def _capture_thread_finished(self):
        if self.capture_worker is not None:
            self.capture_worker.deleteLater()
            self.capture_worker = None
        self._maybe_close_after_workers()

    def _maybe_close_after_workers(self):
        capture_running = self.capture_worker is not None and self.capture_worker.isRunning()
        file_running = self.file_worker is not None and self.file_worker.isRunning()
        if self.close_after_capture and not capture_running and not file_running:
            self.close()

    def closeEvent(self, event):
        workers = [self.capture_worker, self.file_worker]
        running = [worker for worker in workers if worker is not None and worker.isRunning()]
        if running:
            self.close_after_capture = True
            for worker in running:
                worker.requestInterruption()
            if self.capture_worker is not None and self.capture_worker.isRunning():
                self.stop_button.setEnabled(False)
                self.capture_progress.setText("Closing after the current I/Q block is safely written…")
            event.ignore()
            return
        event.accept()


def launch():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("NOMAD Observatory")
    app.setOrganizationName("NOMAD Radio Observatory")
    configure_application_font(app)
    window = MainWindow()
    window.show()
    return app.exec()
