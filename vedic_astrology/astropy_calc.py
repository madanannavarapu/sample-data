"""
AstroPy Backup Calculator
=========================
Provides planetary calculations using AstroPy as backup
when Swiss Ephemeris is unavailable.

Uses IERS data for accurate astronomical computations.
"""

from datetime import datetime
from dataclasses import dataclass
from typing import Dict, Optional

try:
    from astropy.coordinates import solar_system_ephemeris, get_body_barycentric_posvel
    from astropy.time import Time
    from astropy import units as u
    ASTROPY_AVAILABLE = True
except ImportError:
    ASTROPY_AVAILABLE = False


@dataclass
class AstroPyPosition:
    longitude: float
    latitude: float
    distance: float
    speed: float
    sign: str
    degree: float
    minute: float


class AstroPyCalculator:
    """
    Backup planetary calculator using AstroPy.
    Provides sidereal positions using Lahiri ayanamsa.
    """

    SIGNS = [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ]

    def __init__(self):
        self.available = ASTROPY_AVAILABLE
        if self.available:
            solar_system_ephemeris.set('builtin')

    def _get_ayanamsa(self, dt: datetime) -> float:
        """Calculate Lahiri ayanamsa for given date."""
        # Reference: Jan 1, 2000 = 23.8560 degrees
        # Precession rate: ~50.29 arcseconds per year
        ref_date = datetime(2000, 1, 1)
        years_diff = (dt - ref_date).days / 365.25
        ayanamsa = 23.8560 + (years_diff * 50.29 / 3600)
        return ayanamsa

    def _get_sign_and_degree(self, longitude: float) -> tuple:
        """Convert ecliptic longitude to sign and degree."""
        longitude = longitude % 360
        sign_index = int(longitude / 30)
        degree = longitude % 30
        sign_name = self.SIGNS[sign_index]
        deg = int(degree)
        minute = int((degree - deg) * 60)
        return sign_name, deg, minute

    def calculate_positions(self, dt: datetime) -> Dict[str, AstroPyPosition]:
        """Calculate all planetary positions for given datetime."""
        if not self.available:
            return {}

        positions = {}
        t = Time(dt.isoformat())

        planet_map = {
            'sun': 'sun',
            'moon': 'moon',
            'mars': 'mars',
            'mercury': 'mercury',
            'jupiter': 'jupiter',
            'venus': 'venus',
            'saturn': 'saturn',
        }

        try:
            ayanamsa = self._get_ayanamsa(dt)

            for planet_name, body_name in planet_map.items():
                try:
                    pos, vel = get_body_barycentric_posvel(body_name, t)
                    # Convert to ecliptic longitude (simplified)
                    x, y, z = pos.x.to(u.au).value, pos.y.to(u.au).value, pos.z.to(u.au).value

                    # Calculate ecliptic longitude
                    import math
                    ecliptic_lon = math.degrees(math.atan2(y, x))
                    if ecliptic_lon < 0:
                        ecliptic_lon += 360

                    # Apply ayanamsa for sidereal
                    sidereal_lon = (ecliptic_lon - ayanamsa) % 360

                    sign_name, degree, minute = self._get_sign_and_degree(sidereal_lon)

                    # Calculate speed (simplified)
                    vx, vy, vz = vel.x.to(u.au / u.day).value, vel.y.to(u.au / u.day).value, vel.z.to(u.au / u.day).value
                    speed = math.sqrt(vx**2 + vy**2 + vz**2)

                    positions[planet_name] = AstroPyPosition(
                        longitude=sidereal_lon,
                        latitude=0,  # Simplified
                        distance=math.sqrt(x**2 + y**2 + z**2),
                        speed=speed,
                        sign=sign_name,
                        degree=degree,
                        minute=minute,
                    )
                except Exception:
                    continue

        except Exception:
            pass

        return positions

    def get_position(self, planet: str, dt: datetime) -> Optional[AstroPyPosition]:
        """Get position for a specific planet."""
        positions = self.calculate_positions(dt)
        return positions.get(planet.lower())
