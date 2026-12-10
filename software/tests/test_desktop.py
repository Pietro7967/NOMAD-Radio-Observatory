import ctypes
import hashlib
import json
import os
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QApplication

from nomad_hi.desktop import CaptureWorker, MainWindow, SpectrumFileWorker, configure_application_font


def test_desktop_window_starts_without_hardware():
    app = QApplication.instance() or QApplication([])
    configure_application_font(app)
    window = MainWindow()
    window.show()
    app.processEvents()

    assert window.windowTitle() == "NOMAD Observatory"
    assert window.start_button.isEnabled()
    assert not window.stop_button.isEnabled()
    assert window.calibration_card.value_label.text() == "NOT CALIBRATED"
    assert window.pages.count() == 4
    window._set_page(3)
    assert window.page_title.text() == "Archive"
    window.ra_field.setText(window.ra_field.validator().locale().toString(123.0, "f", 1))
    with pytest.raises(ValueError, match="both values"):
        window._observation_metadata()

    window._set_page(0)
    window.close()


def test_capture_saves_raw_iq_metadata_and_loads_spectrum(tmp_path, monkeypatch):
    class FakeRtlSdr:
        def __init__(self, device_index):
            self.device_index = device_index
            self.closed = False

        def read_bytes(self, num_bytes):
            time.sleep(0.003)
            raw = (ctypes.c_ubyte * num_bytes)()
            for index in range(0, num_bytes, 2):
                raw[index] = 127
                raw[index + 1] = 128
            return raw

        def close(self):
            self.closed = True

    monkeypatch.setitem(sys.modules, "rtlsdr", SimpleNamespace(RtlSdr=FakeRtlSdr))
    settings = {
        "device_index": 0,
        "center_frequency_hz": 1_420_405_751.768,
        "sample_rate_hz": 48_000.0,
        "gain_db": 19.7,
        "frequency_correction_ppm": 0,
        "duration_s": 0.02,
        "nfft": 256,
        "output_dir": str(tmp_path),
        "observation_metadata": {
            "operator": "NOMAD test observer",
            "target_name": "Synthetic target",
            "coordinates": {"galactic_longitude_deg": 80.0},
            "antenna_id": "test-antenna",
        },
    }
    worker = CaptureWorker(settings)
    worker.chunk_samples = 256
    captures = []
    errors = []
    worker.completed.connect(lambda path, metadata: captures.append((path, metadata)))
    worker.failed.connect(errors.append)
    worker.run()

    assert not errors
    assert len(captures) == 1
    path, metadata = captures[0]
    raw_path = tmp_path / path
    sidecar_path = raw_path.with_suffix(".json")
    assert raw_path.exists()
    assert raw_path.stat().st_size == metadata["sample_count"] * 2
    assert json.loads(sidecar_path.read_text(encoding="utf-8"))["calibration_status"] == "uncalibrated"
    saved_metadata = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert saved_metadata["session_id"]
    assert saved_metadata["operator"] == "NOMAD test observer"
    assert saved_metadata["target_name"] == "Synthetic target"
    assert saved_metadata["coordinates"]["galactic_longitude_deg"] == 80.0
    assert saved_metadata["software_version"]
    assert saved_metadata["pipeline_commit"] is None
    assert metadata["sha256"] == hashlib.sha256(raw_path.read_bytes()).hexdigest()
    assert metadata["sample_loss_count"] is None

    file_worker = SpectrumFileWorker(
        raw_path, settings["center_frequency_hz"], settings["sample_rate_hz"], settings["nfft"]
    )
    loaded = []
    file_errors = []
    file_worker.loaded.connect(lambda *args: loaded.append(args))
    file_worker.failed.connect(file_errors.append)
    file_worker.run()

    assert not file_errors
    assert len(loaded) == 1
    frequency_hz, power_db, averages, _name, file_metadata = loaded[0]
    assert averages > 0
    assert frequency_hz.size == settings["nfft"]
    assert np.all(np.isfinite(power_db))
    assert file_metadata["calibration_status"] == "uncalibrated"
