"""
Planetary Calculations Engine
=============================
Core calculations based on Surya Siddhanta and Swiss Ephemeris.
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass

from .constants import (
    Planet, Rashi, Nakshatra, House, Element, Quality,
    PLANET_NAMES, RASHI_NAMES, SIGN_LORDS, SIGN_ELEMENTS, SIGN_QUALITIES,
    NAKSHATRA_NAMES, NAKSHATRA_LORDS,
    EXALTATION, DEBILITATION, MOOLATRIKONA, OWN_SIGNS,
    FRIENDLY_SIGNS, ENEMY_SIGNS,
    AYANAMSA_2000, AYANAMSA_RATE, SIDEREAL_YEAR,
    TROPICAL_TO_SIDEREAL_OFFSET
)


@dataclass
class PlanetPosition:
    """Represents a planet's position in the chart"""
    planet: Planet
    longitude: float  # Sidereal longitude in degrees
    latitude: float   # Declination in degrees
    speed: float      # Speed in degrees/day
    sign: Rashi
    sign_longitude: float  # Longitude within the sign (0-30)
    degree: int       # Degree within the sign
    minute: int       # Arc minutes
    second: int       # Arc seconds
    nakshatra: Nakshatra
    nakshatra_pada: int
    retrograde: bool
    house: Optional[House] = None
    strength: Optional[float] = None


@dataclass
class AscendantData:
    """Ascendant (Lagna) data"""
    longitude: float
    sign: Rashi
    sign_longitude: float
    degree: int
    minute: int
    nakshatra: Nakshatra
    nakshatra_pada: int


class PlanetaryCalculator:
    """
    Calculates planetary positions using Swiss Ephemeris.
    Falls back to AstroPy when Swiss Ephemeris is unavailable.
    
    Based on Surya Siddhanta astronomical constants.
    """
    
    def __init__(self, ayanamsa: str = "lahiri"):
        """
        Initialize the planetary calculator.
        
        Args:
            ayanamsa: Ayanamsa type ("lahiri", "raman", "kp")
        """
        self.ayanamsa_type = ayanamsa
        self.astropy_calc = None
        try:
            import swisseph as swe
            self.swe = swe
            # Set ayanamsa
            if ayanamsa == "lahiri":
                swe.set_sid_mode(swe.SIDM_LAHIRI)
            elif ayanamsa == "raman":
                swe.set_sid_mode(swe.SIDM_RAMAN)
            elif ayanamsa == "kp":
                swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
        except ImportError:
            self.swe = None
            print("Warning: Swiss Ephemeris not installed. Falling back to AstroPy calculations.")
            try:
                from .astropy_calc import AstroPyCalculator
                self.astropy_calc = AstroPyCalculator()
                if self.astropy_calc.available:
                    print("AstroPy backup calculator loaded successfully.")
                else:
                    print("Warning: AstroPy not installed. Using approximate calculations.")
            except ImportError:
                print("Warning: Neither Swiss Ephemeris nor AstroPy available. Using approximate calculations.")
    
    def _calculate_ayanamsa(self, year: float) -> float:
        """Calculate ayanamsa for a given year"""
        if self.swe:
            return None  # Swiss Ephemeris handles this
        # Approximate Lahiri ayanamsa
        years_since_2000 = year - 2000.0
        ayanamsa = AYANAMSA_2000 + (AYANAMSA_RATE * years_since_2000 / 3600)
        return ayanamsa
    
    def _tropical_to_sidereal(self, tropical_longitude: float, year: float) -> float:
        """Convert tropical to sidereal longitude"""
        ayanamsa = self._calculate_ayanamsa(year)
        if ayanamsa is None:
            return tropical_longitude  # Swiss Ephemeris handles conversion
        sidereal = tropical_longitude - ayanamsa
        # Normalize to 0-360
        while sidereal < 0:
            sidereal += 360
        while sidereal >= 360:
            sidereal -= 360
        return sidereal
    
    def _normalize_longitude(self, longitude: float) -> float:
        """Normalize longitude to 0-360 degrees"""
        while longitude < 0:
            longitude += 360
        while longitude >= 360:
            longitude -= 360
        return longitude
    
    def _longitude_to_sign(self, longitude: float) -> Tuple[Rashi, float]:
        """Convert longitude to Rashi and sign longitude"""
        sign_index = int(longitude / 30)
        sign_longitude = longitude % 30
        sign = Rashi(sign_index)
        return sign, sign_longitude
    
    def _sign_to_nakshatra(self, longitude: float) -> Tuple[Nakshatra, int]:
        """Convert longitude to Nakshatra and Pada"""
        # Each nakshatra is 13°20' (13.3333...)
        nakshatra_span = 360 / 27
        nakshatra_index = int(longitude / nakshatra_span)
        nakshatra_progress = (longitude % nakshatra_span) / nakshatra_span
        nakshatra = Nakshatra(nakshatra_index)
        
        # Each nakshatra has 4 padas
        pada = int(nakshatra_progress * 4) + 1
        if pada > 4:
            pada = 4
        
        return nakshatra, pada
    
    def _get_planet_strength(self, planet: Planet, longitude: float) -> float:
        """Calculate planet's strength (0-1)"""
        sign, _ = self._longitude_to_sign(longitude)
        
        # Check exaltation
        if sign == EXALTATION.get(planet):
            return 1.0
        
        # Check debilitation
        if sign == DEBILITATION.get(planet):
            return 0.1
        
        # Check moolatrikona
        if planet in MOOLATRIKONA:
            mt_sign, start, end = MOOLATRIKONA[planet]
            if sign == mt_sign and start <= (longitude % 30) < end:
                return 0.9
        
        # Check own sign
        if sign in OWN_SIGNS.get(planet, []):
            return 0.8
        
        # Check friendly sign
        if sign in FRIENDLY_SIGNS.get(planet, []):
            return 0.7
        
        # Check enemy sign
        if sign in ENEMY_SIGNS.get(planet, []):
            return 0.3
        
        return 0.5  # Neutral
    
    def calculate_planet_position(
        self, 
        planet: Planet, 
        datetime_obj: datetime,
        latitude: float,
        longitude: float
    ) -> PlanetPosition:
        """
        Calculate a planet's position for a given time and location.
        
        Args:
            planet: Planet to calculate
            datetime_obj: Date and time
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            PlanetPosition object
        """
        year = datetime_obj.year + datetime_obj.month / 12 + datetime_obj.day / 365.25
        
        if self.swe:
            # Use Swiss Ephemeris for accurate calculations
            # Convert datetime to Julian day
            jd = self.swe.julday(
                datetime_obj.year,
                datetime_obj.month,
                datetime_obj.day,
                datetime_obj.hour + datetime_obj.minute / 60 + datetime_obj.second / 3600
            )
            
            # Planet ID mapping for Swiss Ephemeris
            planet_ids = {
                Planet.SUN: self.swe.SUN,
                Planet.MOON: self.swe.MOON,
                Planet.MARS: self.swe.MARS,
                Planet.MERCURY: self.swe.MERCURY,
                Planet.JUPITER: self.swe.JUPITER,
                Planet.VENUS: self.swe.VENUS,
                Planet.SATURN: self.swe.SATURN,
                Planet.RAHU: self.swe.MEAN_NODE,
                Planet.KETU: self.swe.MEAN_NODE,  # Will be calculated as Rahu + 180
            }
            
            if planet == Planet.KETU:
                # Calculate Ketu as opposite of Rahu
                result = self.swe.calc_ut(jd, self.swe.MEAN_NODE)
                rahu_long = result[0][0]
                ketu_long = self._normalize_longitude(rahu_long + 180)
                
                # Get latitude and speed from Rahu
                rahu_lat = result[0][1]
                rahu_speed = result[0][3]
                
                # Convert to sidereal
                sidereal_long = self._tropical_to_sidereal(ketu_long, year)
                
                # Get sign
                sign, sign_long = self._longitude_to_sign(sidereal_long)
                
                # Get nakshatra
                nakshatra, pada = self._sign_to_nakshatra(sidereal_long)
                
                # Calculate degree, minute, second
                degree = int(sign_long)
                minute_float = (sign_long - degree) * 60
                minute = int(minute_float)
                second = int((minute_float - minute) * 60)
                
                # Calculate strength
                strength = self._get_planet_strength(planet, sidereal_long)
                
                return PlanetPosition(
                    planet=planet,
                    longitude=sidereal_long,
                    latitude=-rahu_lat,  # Opposite latitude
                    speed=-rahu_speed,
                    sign=sign,
                    sign_longitude=sign_long,
                    degree=degree,
                    minute=minute,
                    second=second,
                    nakshatra=nakshatra,
                    nakshatra_pada=pada,
                    retrograde=False,  # Ketu is never retrograde
                    strength=strength
                )
            else:
                # Use FLG_SIDEREAL to get sidereal positions directly
                flags = self.swe.FLG_SWIEPH | self.swe.FLG_SIDEREAL
                result = self.swe.calc_ut(jd, planet_ids[planet], flags)
                sidereal_long = result[0][0]
                lat = result[0][1]
                speed = result[0][3]
                
                # Check if retrograde
                retrograde = speed < 0
                
                # Get sign
                sign, sign_long = self._longitude_to_sign(sidereal_long)
                
                # Get nakshatra
                nakshatra, pada = self._sign_to_nakshatra(sidereal_long)
                
                # Calculate degree, minute, second
                degree = int(sign_long)
                minute_float = (sign_long - degree) * 60
                minute = int(minute_float)
                second = int((minute_float - minute) * 60)
                
                # Calculate strength
                strength = self._get_planet_strength(planet, sidereal_long)
                
                return PlanetPosition(
                    planet=planet,
                    longitude=sidereal_long,
                    latitude=lat,
                    speed=speed,
                    sign=sign,
                    sign_longitude=sign_long,
                    degree=degree,
                    minute=minute,
                    second=second,
                    nakshatra=nakshatra,
                    nakshatra_pada=pada,
                    retrograde=retrograde,
                    strength=strength
                )
        else:
            # Try AstroPy backup calculator
            if self.astropy_calc and self.astropy_calc.available:
                planet_names = {
                    Planet.SUN: 'sun', Planet.MOON: 'moon', Planet.MARS: 'mars',
                    Planet.MERCURY: 'mercury', Planet.JUPITER: 'jupiter',
                    Planet.VENUS: 'venus', Planet.SATURN: 'saturn'
                }
                if planet in planet_names:
                    astropy_pos = self.astropy_calc.get_position(planet_names[planet], datetime_obj)
                    if astropy_pos:
                        sign, sign_long = self._longitude_to_sign(astropy_pos.longitude)
                        nakshatra, pada = self._sign_to_nakshatra(astropy_pos.longitude)
                        degree = int(sign_long)
                        minute_float = (sign_long - degree) * 60
                        minute = int(minute_float)
                        second = int((minute_float - minute) * 60)
                        strength = self._get_planet_strength(planet, astropy_pos.longitude)
                        retrograde = astropy_pos.speed < 0

                        return PlanetPosition(
                            planet=planet,
                            longitude=astropy_pos.longitude,
                            latitude=astropy_pos.latitude,
                            speed=astropy_pos.speed,
                            sign=sign,
                            sign_longitude=sign_long,
                            degree=degree,
                            minute=minute,
                            second=second,
                            nakshatra=nakshatra,
                            nakshatra_pada=pada,
                            retrograde=retrograde,
                            strength=strength
                        )
            # Approximate calculation without Swiss Ephemeris
            return self._approximate_planet_position(planet, year)
    
    def _approximate_planet_position(self, planet: Planet, year: float) -> PlanetPosition:
        """Approximate planet position without Swiss Ephemeris"""
        # Very basic approximation - for demonstration only
        # In reality, this would need complex orbital calculations
        
        # Mean longitudes (approximate for year 2000)
        mean_longitudes = {
            Planet.SUN: (year - 2000) * 0.9856,
            Planet.MOON: (year - 2000) * 13.1764,
            Planet.MARS: (year - 2000) * 0.5240,
            Planet.MERCURY: (year - 2000) * 4.1520,
            Planet.JUPITER: (year - 2000) * 0.0831,
            Planet.VENUS: (year - 2000) * 1.6021,
            Planet.SATURN: (year - 2000) * 0.0339,
            Planet.RAHU: (year - 2000) * -0.0529,
            Planet.KETU: (year - 2000) * -0.0529,
        }
        
        # Starting positions (approximate for J2000.0)
        starting_positions = {
            Planet.SUN: 280.46,
            Planet.MOON: 218.32,
            Planet.MARS: 355.43,
            Planet.MERCURY: 252.25,
            Planet.JUPITER: 34.35,
            Planet.VENUS: 181.98,
            Planet.SATURN: 49.94,
            Planet.RAHU: 125.04,
            Planet.KETU: 305.04,
        }
        
        # Calculate longitude
        tropical_long = starting_positions[planet] + mean_longitudes[planet]
        tropical_long = self._normalize_longitude(tropical_long)
        
        # Convert to sidereal
        sidereal_long = self._tropical_to_sidereal(tropical_long, year)
        
        # Get sign
        sign, sign_long = self._longitude_to_sign(sidereal_long)
        
        # Get nakshatra
        nakshatra, pada = self._sign_to_nakshatra(sidereal_long)
        
        # Calculate degree, minute, second
        degree = int(sign_long)
        minute_float = (sign_long - degree) * 60
        minute = int(minute_float)
        second = int((minute_float - minute) * 60)
        
        # Calculate strength
        strength = self._get_planet_strength(planet, sidereal_long)
        
        return PlanetPosition(
            planet=planet,
            longitude=sidereal_long,
            latitude=0,  # Approximate
            speed=0,  # Approximate
            sign=sign,
            sign_longitude=sign_long,
            degree=degree,
            minute=minute,
            second=second,
            nakshatra=nakshatra,
            nakshatra_pada=pada,
            retrograde=False,  # Approximate
            strength=strength
        )
    
    def calculate_ascendant(
        self, 
        datetime_obj: datetime,
        latitude: float,
        longitude: float
    ) -> AscendantData:
        """
        Calculate the Ascendant (Lagna) for a given time and location.
        
        Args:
            datetime_obj: Date and time
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            AscendantData object
        """
        year = datetime_obj.year + datetime_obj.month / 12 + datetime_obj.day / 365.25
        
        if self.swe:
            # Use Swiss Ephemeris
            jd = self.swe.julday(
                datetime_obj.year,
                datetime_obj.month,
                datetime_obj.day,
                datetime_obj.hour + datetime_obj.minute / 60 + datetime_obj.second / 3600
            )
            
            # Calculate houses - use sidereal flag
            flags = self.swe.FLG_SWIEPH | self.swe.FLG_SIDEREAL
            cusps, ascmc = self.swe.houses_ex(jd, latitude, longitude, b'P', flags)
            asc_tropical = ascmc[0]
            
            asc_sidereal = asc_tropical
        else:
            # Approximate calculation
            # Local Sidereal Time
            hour_decimal = datetime_obj.hour + datetime_obj.minute / 60 + datetime_obj.second / 3600
            
            # Julian Day Number
            jd = self._julian_day(datetime_obj)
            
            # Greenwich Sidereal Time
            t = (jd - 2451545.0) / 36525.0
            gst = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t**2
            gst = self._normalize_longitude(gst)
            
            # Local Sidereal Time
            lst = gst + longitude
            
            # Ascendant calculation (approximate)
            # Using Placidus-like approximation
            lat_rad = math.radians(latitude)
            obliquity = 23.4393 - 0.0000004 * (jd - 2451545.0)
            obliquity_rad = math.radians(obliquity)
            
            lst_rad = math.radians(lst)
            
            # Approximate ascendant
            tan_asc = math.cos(lst_rad) / (math.sin(obliquity_rad) * math.tan(lat_rad) + math.cos(obliquity_rad) * math.sin(lst_rad))
            asc_tropical = math.degrees(math.atan2(1, tan_asc))
            asc_tropical = self._normalize_longitude(asc_tropical)
            
            # Convert to sidereal
            asc_sidereal = self._tropical_to_sidereal(asc_tropical, year)
        
        # Get sign
        sign, sign_long = self._longitude_to_sign(asc_sidereal)
        
        # Get nakshatra
        nakshatra, pada = self._sign_to_nakshatra(asc_sidereal)
        
        # Calculate degree, minute
        degree = int(sign_long)
        minute_float = (sign_long - degree) * 60
        minute = int(minute_float)
        
        return AscendantData(
            longitude=asc_sidereal,
            sign=sign,
            sign_longitude=sign_long,
            degree=degree,
            minute=minute,
            nakshatra=nakshatra,
            nakshatra_pada=pada
        )
    
    def _julian_day(self, datetime_obj: datetime) -> float:
        """Calculate Julian Day Number"""
        year = datetime_obj.year
        month = datetime_obj.month
        day = datetime_obj.day + datetime_obj.hour / 24 + datetime_obj.minute / 1440 + datetime_obj.second / 86400
        
        if month <= 2:
            year -= 1
            month += 12
        
        A = int(year / 100)
        B = 2 - A + int(A / 4)
        
        jd = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + B - 1524.5
        return jd
    
    def calculate_all_planets(
        self,
        datetime_obj: datetime,
        latitude: float,
        longitude: float
    ) -> Dict[Planet, PlanetPosition]:
        """
        Calculate positions of all planets.
        
        Args:
            datetime_obj: Date and time
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            Dictionary of planet positions
        """
        positions = {}
        for planet in Planet:
            positions[planet] = self.calculate_planet_position(
                planet, datetime_obj, latitude, longitude
            )
        return positions
    
    def calculate_house_cusps(
        self,
        datetime_obj: datetime,
        latitude: float,
        longitude: float
    ) -> List[float]:
        """
        Calculate house cusps.
        
        Args:
            datetime_obj: Date and time
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            List of 12 house cusp longitudes
        """
        if self.swe:
            jd = self.swe.julday(
                datetime_obj.year,
                datetime_obj.month,
                datetime_obj.day,
                datetime_obj.hour + datetime_obj.minute / 60 + datetime_obj.second / 3600
            )
            
            cusps, ascmc = self.swe.houses(jd, latitude, longitude, b'P')
            return list(cusps)
        else:
            # Equal house system approximation
            asc = self.calculate_ascendant(datetime_obj, latitude, longitude)
            cusps = []
            for i in range(12):
                cusp = self._normalize_longitude(asc.longitude + i * 30)
                cusps.append(cusp)
            return cusps
    
    def assign_planets_to_houses(
        self,
        planet_positions: Dict[Planet, PlanetPosition],
        house_cusps: List[float]
    ) -> Dict[Planet, House]:
        """
        Assign planets to houses based on house cusps.
        
        Args:
            planet_positions: Dictionary of planet positions
            house_cusps: List of house cusp longitudes
            
        Returns:
            Dictionary mapping planets to houses
        """
        planet_houses = {}
        
        for planet, pos in planet_positions.items():
            house_num = self._get_house_for_longitude(pos.longitude, house_cusps)
            planet_houses[planet] = House(house_num)
        
        return planet_houses
    
    def _get_house_for_longitude(self, longitude: float, house_cusps: List[float]) -> int:
        """Determine which house a planet occupies"""
        # Find which house cusp is just before the planet
        for i in range(12):
            next_i = (i + 1) % 12
            
            # Handle wrap-around
            if i == 11:
                if longitude >= house_cusps[i] or longitude < house_cusps[0]:
                    return i + 1
            else:
                if house_cusps[i] <= longitude < house_cusps[next_i]:
                    return i + 1
        
        return 1  # Default to 1st house
    
    def get_planet_aspects(
        self,
        planet: Planet,
        planet_longitude: float,
        house_cusps: List[float]
    ) -> List[Tuple[House, float]]:
        """
        Calculate aspects from a planet to houses.
        
        Args:
            planet: Planet
            planet_longitude: Planet's longitude
            house_cusps: House cusp longitudes
            
        Returns:
            List of (House, strength) tuples
        """
        aspects = []
        
        # Get aspecting houses based on planet type
        from .constants import FULL_ASPECTS
        aspect_houses = FULL_ASPECTS.get(planet, [7])
        
        for house_num in aspect_houses:
            # Find the house cusp
            cusp_long = house_cusps[house_num - 1]
            
            # Calculate angular distance
            diff = abs(planet_longitude - cusp_long)
            if diff > 180:
                diff = 360 - diff
            
            # Aspect is effective within ~10 degrees
            if diff <= 10:
                strength = 1.0 - (diff / 10)
                aspects.append((House(house_num), strength))
        
        return aspects
    
    def calculate_conjunctions(
        self,
        planet_positions: Dict[Planet, PlanetPosition],
        orb: float = 10.0
    ) -> List[Tuple[Planet, Planet, float]]:
        """
        Calculate planetary conjunctions.
        
        Args:
            planet_positions: Dictionary of planet positions
            orb: Maximum orb for conjunction
            
        Returns:
            List of (Planet1, Planet2, strength) tuples
        """
        conjunctions = []
        planets = list(planet_positions.keys())
        
        for i in range(len(planets)):
            for j in range(i + 1, len(planets)):
                p1, p2 = planets[i], planets[j]
                pos1, pos2 = planet_positions[p1], planet_positions[p2]
                
                # Calculate angular distance
                diff = abs(pos1.longitude - pos2.longitude)
                if diff > 180:
                    diff = 360 - diff
                
                if diff <= orb:
                    strength = 1.0 - (diff / orb)
                    conjunctions.append((p1, p2, strength))
        
        return conjunctions
    
    def calculate_oppositions(
        self,
        planet_positions: Dict[Planet, PlanetPosition],
        orb: float = 10.0
    ) -> List[Tuple[Planet, Planet, float]]:
        """
        Calculate planetary oppositions.
        
        Args:
            planet_positions: Dictionary of planet positions
            orb: Maximum orb for opposition
            
        Returns:
            List of (Planet1, Planet2, strength) tuples
        """
        oppositions = []
        planets = list(planet_positions.keys())
        
        for i in range(len(planets)):
            for j in range(i + 1, len(planets)):
                p1, p2 = planets[i], planets[j]
                pos1, pos2 = planet_positions[p1], planet_positions[p2]
                
                # Calculate angular distance
                diff = abs(pos1.longitude - pos2.longitude)
                if diff > 180:
                    diff = 360 - diff
                
                # Opposition is around 180 degrees
                if abs(diff - 180) <= orb:
                    strength = 1.0 - (abs(diff - 180) / orb)
                    oppositions.append((p1, p2, strength))
        
        return oppositions
    
    def format_position(self, pos: PlanetPosition) -> str:
        """Format planet position as string"""
        sign_name = RASHI_NAMES[pos.sign][1]
        planet_name = PLANET_NAMES[pos.planet][1]
        retro_str = " (R)" if pos.retrograde else ""
        return f"{planet_name}: {pos.degree}°{pos.minute:02d}' {sign_name}{retro_str}"
    
    def format_ascendant(self, asc: AscendantData) -> str:
        """Format ascendant as string"""
        sign_name = RASHI_NAMES[asc.sign][1]
        return f"Lagna: {asc.degree}°{asc.minute:02d}' {sign_name}"
