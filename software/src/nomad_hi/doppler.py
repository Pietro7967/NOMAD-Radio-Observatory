"""Frequency <-> velocity conversion and LSR correction.

Convention: radio definition, v = c (nu0 - nu) / nu0. Positive velocity means
the source is receding (observed frequency below the rest frequency).
"""
from __future__ import annotations

import numpy as np

from .constants import C_KM_S, HI_REST_FREQ_HZ


def freq_to_velocity(freq_hz, rest_hz: float = HI_REST_FREQ_HZ):
    """Radio-definition velocity in km/s."""
    return C_KM_S * (rest_hz - np.asarray(freq_hz, dtype=float)) / rest_hz


def velocity_to_freq(v_km_s, rest_hz: float = HI_REST_FREQ_HZ):
    return rest_hz * (1.0 - np.asarray(v_km_s, dtype=float) / C_KM_S)


def velocity_resolution_km_s(bin_hz: float, rest_hz: float = HI_REST_FREQ_HZ) -> float:
    """Velocity width of one frequency bin."""
    return C_KM_S * bin_hz / rest_hz


# Standard kinematic LSR: 20 km/s towards RA 18h03m50.29s, Dec +30d00m16.8s (J2000)
_LSRK_SPEED_KM_S = 20.0
_LSRK_APEX_RA_DEG = (18 + 3 / 60 + 50.29 / 3600) * 15.0
_LSRK_APEX_DEC_DEG = 30 + 0 / 60 + 16.8 / 3600


def solar_motion_lsrk_km_s(ra_deg: float, dec_deg: float) -> float:
    """Projection of the standard solar motion on the line of sight to (ra, dec).

    Add to a heliocentric/barycentric velocity to obtain the LSRK velocity.
    """
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    ra0, dec0 = np.radians(_LSRK_APEX_RA_DEG), np.radians(_LSRK_APEX_DEC_DEG)
    cosang = np.sin(dec) * np.sin(dec0) + np.cos(dec) * np.cos(dec0) * np.cos(ra - ra0)
    return float(_LSRK_SPEED_KM_S * cosang)


def lsrk_correction_km_s(l_deg: float, b_deg: float, time_utc: str,
                         lat_deg: float, lon_deg: float, height_m: float = 0.0) -> float:
    """Total correction to ADD to the topocentric velocity to obtain v_LSRK (km/s).

    Requires astropy (``pip install nomad-hi[astro]``). Combines the Earth's
    motion (barycentric correction, rotation + orbit) with the standard solar
    motion. Cross-check against another tool (e.g. astropy-based or GBT's)
    before trusting it for publication-grade work.
    """
    try:
        import astropy.units as u
        from astropy.coordinates import EarthLocation, SkyCoord
        from astropy.time import Time
    except ImportError as exc:  # pragma: no cover
        raise ImportError("astropy is required for LSR corrections") from exc
    loc = EarthLocation(lat=lat_deg * u.deg, lon=lon_deg * u.deg, height=height_m * u.m)
    target = SkyCoord(l=l_deg * u.deg, b=b_deg * u.deg, frame="galactic")
    t = Time(time_utc, scale="utc")
    v_bary = target.radial_velocity_correction(kind="barycentric", obstime=t, location=loc)
    icrs = target.icrs
    v_sun = solar_motion_lsrk_km_s(icrs.ra.deg, icrs.dec.deg)
    return float(v_bary.to(u.km / u.s).value) + v_sun
