"""
Divisional Charts (Varga Chakras)
==================================
Calculates D9 (Navamsha), D10 (Dashamsha), and other divisional charts.
Based on BPHS and classical texts.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House, DivisionalChart,
    PLANET_NAMES, RASHI_NAMES
)
from .calculations import PlanetaryCalculator, PlanetPosition, AscendantData


@dataclass
class DivisionalChartData:
    """Data for a divisional chart"""
    chart_type: DivisionalChart
    chart_number: int
    purpose: str
    planets: Dict[Planet, PlanetPosition]
    ascendant: Optional[AscendantData] = None
    houses: Dict[int, List[Planet]] = field(default_factory=dict)


class DivisionalChartCalculator:
    """
    Calculates Divisional Charts (Varga Chakras).
    
    Key divisional charts:
    - D1 (Rashi): Main birth chart
    - D9 (Navamsha): Marriage, fortune, inner strength
    - D10 (Dashamsha): Career, profession, status
    - D12 (Dwadashamsha): Parents, ancestry
    - D16 (Shodashamsha): Vehicles, comforts, happiness
    - D20 (Vimshamsha): Spiritual progress
    - D24 (Chaturvimshamsha): Education, learning
    - D27 (Saptavimshamsha): Strength, vigor
    - D30 (Trimshamsha): Evils, obstacles
    - D40 (Kavchatamsha): Maternal legacy
    - D45 (Akshavedamsha): Paternal legacy
    - D60 (Shashtiamsha): Past life karma
    """
    
    def __init__(self, calculator: PlanetaryCalculator):
        """Initialize with a planetary calculator"""
        self.calculator = calculator
        
        # Division factors for each chart
        self.division_factors = {
            DivisionalChart.RASI: 1,
            DivisionalChart.HORASTAMSHA: 2,
            DivisionalChart.DREKKANA: 3,
            DivisionalChart.CHATURTHAMSHA: 4,
            DivisionalChart.SAPTAMAMSHA: 7,
            DivisionalChart.NAVAMSHA: 9,
            DivisionalChart.DASHAMAMSHA: 10,
            DivisionalChart.DWADASHAMSHA: 12,
            DivisionalChart.SHODASHAMSHA: 16,
            DivisionalChart.VIMSHAMSHA: 20,
            DivisionalChart.CHATURVIMSHAMSHA: 24,
            DivisionalChart.SAPTAVIMSHAMSHA: 27,
            DivisionalChart.TRIMSHAMSHA: 30,
            DivisionalChart.KAVCHATAMSHA: 40,
            DivisionalChart.AKSHAVEDAMSHA: 45,
            DivisionalChart.SHASHTIAMSHA: 60,
        }
        
        self.chart_purposes = {
            DivisionalChart.RASI: "Main birth chart - Overall life",
            DivisionalChart.HORASTAMSHA: "Wealth and financial status",
            DivisionalChart.DREKKANA: "Siblings, courage, joint assets",
            DivisionalChart.CHATURTHAMSHA: "Property, vehicles, mother",
            DivisionalChart.SAPTAMAMSHA: "Children, creativity",
            DivisionalChart.NAVAMSHA: "Marriage, fortune, inner strength",
            DivisionalChart.DASHAMAMSHA: "Career, profession, status",
            DivisionalChart.DWADASHAMSHA: "Parents, ancestry",
            DivisionalChart.SHODASHAMSHA: "Vehicles, comforts, happiness",
            DivisionalChart.VIMSHAMSHA: "Spiritual progress, pilgrimage",
            DivisionalChart.CHATURVIMSHAMSHA: "Education, learning, wisdom",
            DivisionalChart.SAPTAVIMSHAMSHA: "Strength, vigor, vitality",
            DivisionalChart.TRIMSHAMSHA: "Evils, obstacles, challenges",
            DivisionalChart.KAVCHATAMSHA: "Maternal legacy",
            DivisionalChart.AKSHAVEDAMSHA: "Paternal legacy",
            DivisionalChart.SHASHTIAMSHA: "Past life karma, spiritual evolution",
        }
    
    def calculate_divisional_longitude(
        self, 
        longitude: float, 
        division: int
    ) -> float:
        """
        Calculate the longitude in a divisional chart.
        
        Args:
            longitude: Sidereal longitude in degrees
            division: Division factor (e.g., 9 for Navamsha)
            
        Returns:
            Divisional longitude (0-360)
        """
        # Get position within sign (0-30 degrees)
        sign_position = longitude % 30
        
        # Calculate divisional position
        # Each sign has 'division' divisions
        division_size = 30 / division
        division_index = int(sign_position / division_size)
        
        # Each divisional sign is 30 degrees
        # The sign is determined by (original_sign * division + division_index) % 12
        original_sign = int(longitude / 30)
        divisional_sign = (original_sign * division + division_index) % 12
        
        # Calculate precise position within divisional sign
        remainder = sign_position % division_size
        divisional_position = (remainder / division_size) * 30
        
        return divisional_sign * 30 + divisional_position
    
    def calculate_navamsha(self, longitude: float) -> Rashi:
        """
        Calculate Navamsha (D9) position.
        
        The Navamsha divides each sign into 9 parts of 3°20' each.
        """
        return self._calculate_varga(longitude, 9)
    
    def calculate_dashamsha(self, longitude: float) -> Rashi:
        """
        Calculate Dashamsha (D10) position.
        
        The Dashamsha divides each sign into 10 parts of 3° each.
        """
        return self._calculate_varga(longitude, 10)
    
    def _calculate_varga(self, longitude: float, division: int) -> Rashi:
        """
        Generic varga calculation.
        
        Args:
            longitude: Sidereal longitude
            division: Division factor
            
        Returns:
            Rashi in the divisional chart
        """
        sign_position = longitude % 30
        
        if division == 9:  # Navamsha special calculation
            # Navamsha has special rules based on sign nature
            sign = int(longitude / 30)
            
            # Moveable signs: Start from same sign
            # Fixed signs: Start from 9th sign
            # Dual signs: Start from 5th sign
            
            from .constants import SIGN_QUALITIES, Quality
            
            sign_enum = Rashi(sign)
            quality = SIGN_QUALITIES[sign_enum]
            
            if quality == Quality.CHARA:  # Moveable
                start_sign = sign
            elif quality == Quality.STHIRA:  # Fixed
                start_sign = (sign + 8) % 12
            else:  # Dual
                start_sign = (sign + 4) % 12
            
            # Calculate navamsha position
            navamsha_span = 30 / 9  # 3.333 degrees
            navamsha_index = int(sign_position / navamsha_span)
            
            result_sign = (start_sign + navamsha_index) % 12
            return Rashi(result_sign)
        else:
            # Generic calculation for other divisions
            division_size = 30 / division
            division_index = int(sign_position / division_size)
            original_sign = int(longitude / 30)
            result_sign = (original_sign * division + division_index) % 12
            return Rashi(result_sign)
    
    def calculate_all_divisional_charts(
        self,
        planet_positions: Dict[Planet, PlanetPosition],
        ascendant_longitude: float
    ) -> Dict[DivisionalChart, DivisionalChartData]:
        """
        Calculate all important divisional charts.
        
        Args:
            planet_positions: Planetary positions from main chart
            ascendant_longitude: Ascendant longitude
            
        Returns:
            Dictionary of divisional charts
        """
        charts = {}
        
        # Calculate each divisional chart
        for chart_type in DivisionalChart:
            if chart_type == DivisionalChart.RASI:
                continue  # Skip D1, it's the main chart
            
            division = self.division_factors[chart_type]
            purpose = self.chart_purposes[chart_type]
            
            chart_planets = {}
            for planet, pos in planet_positions.items():
                if planet in [Planet.RAHU, Planet.KETU]:
                    # Rahu and Ketu maintain same house relationship
                    if planet == Planet.RAHU:
                        div_long = self.calculate_divisional_longitude(pos.longitude, division)
                    else:
                        # Ketu is opposite Rahu
                        rahu_pos = planet_positions[Planet.RAHU]
                        rahu_div = self.calculate_divisional_longitude(rahu_pos.longitude, division)
                        div_long = (rahu_div + 180) % 360
                else:
                    div_long = self.calculate_divisional_longitude(pos.longitude, division)
                
                # Create new position for divisional chart
                sign = Rashi(int(div_long / 30))
                sign_long = div_long % 30
                degree = int(sign_long)
                minute = int((sign_long - degree) * 60)
                
                # Get nakshatra
                from .calculations import PlanetaryCalculator
                nakshatra, pada = self.calculator._sign_to_nakshatra(div_long)
                
                chart_planets[planet] = PlanetPosition(
                    planet=planet,
                    longitude=div_long,
                    latitude=0,
                    speed=0,
                    sign=sign,
                    sign_longitude=sign_long,
                    degree=degree,
                    minute=minute,
                    second=0,
                    nakshatra=nakshatra,
                    nakshatra_pada=pada,
                    retrograde=pos.retrograde,
                    strength=pos.strength
                )
            
            # Calculate ascendant for this chart
            div_asc_long = self.calculate_divisional_longitude(ascendant_longitude, division)
            asc_sign = Rashi(int(div_asc_long / 30))
            asc_sign_long = div_asc_long % 30
            asc_nakshatra, asc_pada = self.calculator._sign_to_nakshatra(div_asc_long)
            
            from .calculations import AscendantData
            ascendant = AscendantData(
                longitude=div_asc_long,
                sign=asc_sign,
                sign_longitude=asc_sign_long,
                degree=int(asc_sign_long),
                minute=int((asc_sign_long - int(asc_sign_long)) * 60),
                nakshatra=asc_nakshatra,
                nakshatra_pada=asc_pada
            )
            
            # Assign planets to houses
            houses = {i: [] for i in range(1, 13)}
            for planet, pos in chart_planets.items():
                house_num = (pos.sign.value - asc_sign.value) % 12 + 1
                houses[house_num].append(planet)
            
            charts[chart_type] = DivisionalChartData(
                chart_type=chart_type,
                chart_number=division,
                purpose=purpose,
                planets=chart_planets,
                ascendant=ascendant,
                houses=houses
            )
        
        return charts
    
    def format_divisional_chart(self, chart: DivisionalChartData) -> str:
        """
        Format a divisional chart as readable text.
        
        Args:
            chart: DivisionalChartData object
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"D{chart.chart_number} - {chart.chart_type.name} CHART")
        lines.append(f"Purpose: {chart.purpose}")
        lines.append(f"{'='*60}")
        
        # Ascendant
        if chart.ascendant:
            asc = chart.ascendant
            lines.append(f"\nAscendant: {asc.degree:2d}°{asc.minute:02d}' {RASHI_NAMES[asc.sign][1]}")
        
        # Planetary positions
        lines.append("\nPlanetary Positions:")
        lines.append("-" * 50)
        
        for planet in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                       Planet.JUPITER, Planet.VENUS, Planet.SATURN, 
                       Planet.RAHU, Planet.KETU]:
            pos = chart.planets.get(planet)
            if pos:
                sign_name = RASHI_NAMES[pos.sign][1]
                planet_name = PLANET_NAMES[pos.planet][1]
                retro_str = " (R)" if pos.retrograde else ""
                lines.append(
                    f"{planet_name:10}: {pos.degree:2d}°{pos.minute:02d}' "
                    f"{sign_name:12}{retro_str}"
                )
        
        # House positions
        lines.append("\nHouse Positions:")
        lines.append("-" * 50)
        
        for house_num in range(1, 13):
            planets_in = chart.houses.get(house_num, [])
            if planets_in:
                planet_names = [PLANET_NAMES[p][1] for p in planets_in]
                lines.append(f"House {house_num:2d}: {', '.join(planet_names)}")
        
        lines.append(f"\n{'='*60}")
        
        return "\n".join(lines)
    
    def format_all_charts(
        self, 
        charts: Dict[DivisionalChart, DivisionalChartData]
    ) -> str:
        """Format all divisional charts"""
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append("DIVISIONAL CHARTS (VARGA CHAKRAS)")
        lines.append("=" * 70)
        
        for chart_type, chart in charts.items():
            lines.append(self.format_divisional_chart(chart))
        
        return "\n".join(lines)
