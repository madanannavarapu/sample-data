"""
Birth Chart (Kundli) Generator
===============================
Generates comprehensive Vedic birth charts.
"""

from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House, Nakshatra,
    PLANET_NAMES, RASHI_NAMES, HOUSE_SIGNIFICATIONS,
    NAKSHATRA_NAMES, SIGN_LORDS
)
from .calculations import PlanetaryCalculator, PlanetPosition, AscendantData


@dataclass
class HouseData:
    """Data for a single house in the chart"""
    house_number: int
    cusp_longitude: float
    sign: Rashi
    sign_lord: Planet
    planets: List[Planet] = field(default_factory=list)
    significations: List[str] = field(default_factory=list)


@dataclass
class BirthChartData:
    """Complete birth chart data"""
    # Basic information
    birth_datetime: datetime
    latitude: float
    longitude: float
    place_name: str = "Unknown"
    
    # Ascendant
    ascendant: AscendantData = None
    
    # Planetary positions
    planet_positions: Dict[Planet, PlanetPosition] = field(default_factory=dict)
    
    # House data
    houses: Dict[int, HouseData] = field(default_factory=dict)
    
    # Aspects and conjunctions
    conjunctions: List[Tuple[Planet, Planet, float]] = field(default_factory=list)
    oppositions: List[Tuple[Planet, Planet, float]] = field(default_factory=list)
    
    # Divisional charts (Vargas)
    divisional_charts: Dict[int, Dict[Planet, PlanetPosition]] = field(default_factory=dict)


class BirthChart:
    """
    Generates and manages Vedic birth charts (Kundli).
    
    Based on Brihat Parashara Hora Shastra (BPHS) principles.
    """
    
    def __init__(self, ayanamsa: str = "lahiri"):
        """
        Initialize the birth chart generator.
        
        Args:
            ayanamsa: Ayanamsa type ("lahiri", "raman", "kp")
        """
        self.calculator = PlanetaryCalculator(ayanamsa)
    
    def generate_chart(
        self,
        birth_datetime: datetime,
        latitude: float,
        longitude: float,
        place_name: str = "Unknown"
    ) -> BirthChartData:
        """
        Generate a complete birth chart.
        
        Args:
            birth_datetime: Date and time of birth
            latitude: Birth place latitude
            longitude: Birth place longitude
            place_name: Name of the birth place
            
        Returns:
            BirthChartData object
        """
        chart = BirthChartData(
            birth_datetime=birth_datetime,
            latitude=latitude,
            longitude=longitude,
            place_name=place_name
        )
        
        # Calculate ascendant
        chart.ascendant = self.calculator.calculate_ascendant(
            birth_datetime, latitude, longitude
        )
        
        # Calculate all planet positions
        chart.planet_positions = self.calculator.calculate_all_planets(
            birth_datetime, latitude, longitude
        )
        
        # Calculate house cusps
        house_cusps = self.calculator.calculate_house_cusps(
            birth_datetime, latitude, longitude
        )
        
        # Create house data
        for i, cusp in enumerate(house_cusps, 1):
            sign, _ = self.calculator._longitude_to_sign(cusp)
            sign_lord = SIGN_LORDS[sign]
            
            house = HouseData(
                house_number=i,
                cusp_longitude=cusp,
                sign=sign,
                sign_lord=sign_lord,
                significations=HOUSE_SIGNIFICATIONS.get(House(i), [])
            )
            chart.houses[i] = house
        
        # Assign planets to houses
        for planet, pos in chart.planet_positions.items():
            house_num = self.calculator._get_house_for_longitude(
                pos.longitude, house_cusps
            )
            pos.house = House(house_num)
            chart.houses[house_num].planets.append(planet)
        
        # Calculate conjunctions
        chart.conjunctions = self.calculator.calculate_conjunctions(
            chart.planet_positions
        )
        
        # Calculate oppositions
        chart.oppositions = self.calculator.calculate_oppositions(
            chart.planet_positions
        )
        
        return chart
    
    def get_planet_in_house(
        self, 
        chart: BirthChartData, 
        planet: Planet
    ) -> Optional[House]:
        """Get the house where a planet is placed"""
        pos = chart.planet_positions.get(planet)
        if pos:
            return pos.house
        return None
    
    def get_house_lord(self, chart: BirthChartData, house: House) -> Planet:
        """Get the lord of a house"""
        house_data = chart.houses.get(house.value)
        if house_data:
            return house_data.sign_lord
        return None
    
    def get_planets_in_house(
        self, 
        chart: BirthChartData, 
        house: House
    ) -> List[Planet]:
        """Get all planets in a specific house"""
        house_data = chart.houses.get(house.value)
        if house_data:
            return house_data.planets
        return []
    
    def get_planet_aspects_from_house(
        self,
        chart: BirthChartData,
        house: House
    ) -> List[Tuple[Planet, House, float]]:
        """
        Get all aspects to a specific house.
        
        Args:
            chart: Birth chart data
            house: Target house
            
        Returns:
            List of (aspecting_planet, aspect_from_house, strength)
        """
        aspects = []
        house_cusps = [chart.houses[i].cusp_longitude for i in range(1, 13)]
        target_cusp = chart.houses[house.value].cusp_longitude
        
        for planet, pos in chart.planet_positions.items():
            # Calculate angular distance
            diff = abs(pos.longitude - target_cusp)
            if diff > 180:
                diff = 360 - diff
            
            # Check if aspecting (within ~10 degrees)
            if diff <= 10:
                strength = 1.0 - (diff / 10)
                aspects.append((planet, pos.house, strength))
        
        return aspects
    
    def get_conjunction_planets(
        self,
        chart: BirthChartData,
        planet: Planet
    ) -> List[Tuple[Planet, float]]:
        """Get all planets conjunct with a given planet"""
        conjuncts = []
        for p1, p2, strength in chart.conjunctions:
            if p1 == planet:
                conjuncts.append((p2, strength))
            elif p2 == planet:
                conjuncts.append((p1, strength))
        return conjuncts
    
    def get_karaka_planets(
        self,
        chart: BirthChartData,
        house: House
    ) -> List[Planet]:
        """
        Get Karaka (significator) planets for a house.
        
        Based on BPHS karakatvas.
        """
        karaka_map = {
            House.FIRST: [Planet.SUN, Planet.MARS],
            House.SECOND: [Planet.JUPITER, Planet.MERCURY],
            House.THIRD: [Planet.MARS, Planet.MERCURY],
            House.FOURTH: [Planet.MOON, Planet.MERCURY],
            House.FIFTH: [Planet.JUPITER, Planet.SUN],
            House.SIXTH: [Planet.SATURN, Planet.MARS],
            House.SEVENTH: [Planet.VENUS, Planet.JUPITER],
            House.EIGHTH: [Planet.SATURN, Planet.RAHU],
            House.NINTH: [Planet.JUPITER, Planet.SUN],
            House.TENTH: [Planet.SATURN, Planet.MERCURY],
            House.ELEVENTH: [Planet.JUPITER, Planet.MERCURY],
            House.TWELFTH: [Planet.SATURN, Planet.RAHU],
        }
        return karaka_map.get(house, [])
    
    def format_chart_text(self, chart: BirthChartData) -> str:
        """
        Format the birth chart as readable text.
        
        Args:
            chart: Birth chart data
            
        Returns:
            Formatted string representation
        """
        lines = []
        lines.append("=" * 60)
        lines.append("VEDIC BIRTH CHART (KUNDLI)")
        lines.append("=" * 60)
        lines.append(f"Birth: {chart.birth_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Place: {chart.place_name}")
        lines.append(f"Lat: {chart.latitude:.4f}, Lon: {chart.longitude:.4f}")
        lines.append("-" * 60)
        
        # Ascendant
        asc = chart.ascendant
        asc_sign = RASHI_NAMES[asc.sign][1]
        asc_nak = NAKSHATRA_NAMES[asc.nakshatra]
        lines.append(f"\nAscendant (Lagna): {asc.degree}°{asc.minute:02d}' {asc_sign}")
        lines.append(f"Nakshatra: {asc_nak} (Pada {asc.nakshatra_pada})")
        
        # Planetary positions
        lines.append("\n" + "-" * 60)
        lines.append("PLANETARY POSITIONS (Sidereal)")
        lines.append("-" * 60)
        
        for planet in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                       Planet.JUPITER, Planet.VENUS, Planet.SATURN, 
                       Planet.RAHU, Planet.KETU]:
            pos = chart.planet_positions.get(planet)
            if pos:
                sign_name = RASHI_NAMES[pos.sign][1]
                planet_name = PLANET_NAMES[pos.planet][1]
                nak_name = NAKSHATRA_NAMES[pos.nakshatra]
                retro_str = " (R)" if pos.retrograde else ""
                
                lines.append(
                    f"{planet_name:10}: {pos.degree:2d}°{pos.minute:02d}' "
                    f"{sign_name:12} {nak_name:18} Pada {pos.nakshatra_pada}{retro_str}"
                )
        
        # House positions
        lines.append("\n" + "-" * 60)
        lines.append("HOUSE POSITIONS")
        lines.append("-" * 60)
        
        for house_num in range(1, 13):
            house = chart.houses.get(house_num)
            if house:
                sign_name = RASHI_NAMES[house.sign][1]
                lord_name = PLANET_NAMES[house.sign_lord][1]
                planets_in = [PLANET_NAMES[p][1] for p in house.planets]
                planets_str = ", ".join(planets_in) if planets_in else "Empty"
                
                lines.append(
                    f"House {house_num:2d}: {sign_name:12} (Lord: {lord_name:8}) "
                    f"Planets: {planets_str}"
                )
        
        # Conjunctions
        if chart.conjunctions:
            lines.append("\n" + "-" * 60)
            lines.append("CONJUNCTIONS")
            lines.append("-" * 60)
            
            for p1, p2, strength in chart.conjunctions:
                p1_name = PLANET_NAMES[p1][1]
                p2_name = PLANET_NAMES[p2][1]
                lines.append(f"{p1_name} - {p2_name} (Strength: {strength:.2f})")
        
        # Oppositions
        if chart.oppositions:
            lines.append("\n" + "-" * 60)
            lines.append("OPPOSITIONS")
            lines.append("-" * 60)
            
            for p1, p2, strength in chart.oppositions:
                p1_name = PLANET_NAMES[p1][1]
                p2_name = PLANET_NAMES[p2][1]
                lines.append(f"{p1_name} - {p2_name} (Strength: {strength:.2f})")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)
    
    def format_chart_table(self, chart: BirthChartData) -> str:
        """
        Format the chart as a visual North Indian style table.
        
        Args:
            chart: Birth chart data
            
        Returns:
            Visual chart representation
        """
        # Create a North Indian style diamond chart
        # This is a simplified text representation
        
        asc_sign_idx = chart.ascendant.sign.value
        
        # Build the chart grid
        lines = []
        lines.append("\n" + "=" * 50)
        lines.append("NORTH INDIAN STYLE CHART")
        lines.append("=" * 50)
        lines.append("")
        
        # House layout (North Indian style)
        # 12 | 1  | 2  | 3
        # 11 |         | 4
        # 10 |         | 5
        # 9  | 8  | 7  | 6
        
        def get_planets_in_house(house_num):
            house = chart.houses.get(house_num)
            if house and house.planets:
                return " ".join([PLANET_NAMES[p][1][:3] for p in house.planets])
            return ""
        
        def get_sign_in_house(house_num):
            house = chart.houses.get(house_num)
            if house:
                return RASHI_NAMES[house.sign][1][:3]
            return ""
        
        # Build chart lines
        h12 = get_planets_in_house(12)
        h1 = get_planets_in_house(1)
        h2 = get_planets_in_house(2)
        h3 = get_planets_in_house(3)
        h11 = get_planets_in_house(11)
        h10 = get_planets_in_house(10)
        h9 = get_planets_in_house(9)
        h4 = get_planets_in_house(4)
        h5 = get_planets_in_house(5)
        h8 = get_planets_in_house(8)
        h7 = get_planets_in_house(7)
        h6 = get_planets_in_house(6)
        
        lines.append(f"  {h12:8} | {h1:8} | {h2:8} | {h3:8}")
        lines.append(f"  ---------+----------+----------+---------")
        lines.append(f"  {h11:8} |          |          | {h4:8}")
        lines.append(f"  ---------+----------+----------+---------")
        lines.append(f"  {h10:8} |  LAGNA   |          | {h5:8}")
        lines.append(f"  ---------+----------+----------+---------")
        lines.append(f"  {h9:8} | {h8:8} | {h7:8} | {h6:8}")
        
        lines.append("")
        lines.append("=" * 50)
        
        return "\n".join(lines)


# Alias for convenience
Kundli = BirthChart
