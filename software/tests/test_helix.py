import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "helix_calculator", Path(__file__).resolve().parents[2] / "hardware" / "helix_calculator.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_monograph_numbers():
    h = mod.helix()
    assert abs(h["wavelength_mm"] - 211.061) < 0.01
    assert abs(h["mean_diameter_mm"] - 67.183) < 0.01
    assert abs(h["pitch_mm"] - 52.765) < 0.01
    assert abs(h["pitch_angle_deg"] - 14.04) < 0.01
    assert abs(h["length_centers_mm"] - 1002.5) < 0.1
    assert abs(h["wire_total_m"] - 4.351) < 0.005
    assert abs(h["hpbw_deg"] - 23.3) < 0.1
    assert abs(h["fnbw_deg"] - 51.4) < 0.1
    assert abs(h["directivity_dbi"] - 18.7) < 0.1
