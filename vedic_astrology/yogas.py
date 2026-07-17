"""
Yoga Detection System
=====================
Detects various Yogas in the birth chart based on BPHS and classical texts.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House, YogaType,
    PLANET_NAMES, RASHI_NAMES, HOUSE_SIGNIFICATIONS,
    OWN_SIGNS, FRIENDLY_SIGNS, ENEMY_SIGNS,
    EXALTATION, DEBILITATION, MAHA_PURUSHA_YOGA,
    RAJA_YOGA_LORDS, DHANA_YOGA_LORDS
)


@dataclass
class YogaResult:
    """Result of a detected Yoga"""
    name: str
    yoga_type: YogaType
    description: str
    planets_involved: List[Planet]
    houses_involved: List[House]
    strength: float  # 0-1
    effects: List[str] = field(default_factory=list)
    is_beneficial: bool = True


class YogaDetector:
    """
    Detects Yogas in the birth chart.
    
    Based on Brihat Parashara Hora Shastra (BPHS) and other classical texts.
    """
    
    def __init__(self):
        """Initialize the Yoga detector"""
        self.detected_yogas: List[YogaResult] = []
    
    def detect_all_yogas(self, chart) -> List[YogaResult]:
        """
        Detect all Yogas in the birth chart.
        
        Args:
            chart: BirthChartData object
            
        Returns:
            List of detected YogaResult objects
        """
        self.detected_yogas = []
        
        # Detect various types of Yogas
        self._detect_rajayogas(chart)
        self._detect_dhanayogas(chart)
        self._detect_chandrayogas(chart)
        self._detect_mahapurushayogas(chart)
        self._detect_gajakesariyoga(chart)
        self._detect_budhaadityayoga(chart)
        self._detect_chandramangalyoga(chart)
        self._detect_amalayoga(chart)
        self._detect_viparitarajayoga(chart)
        self._detect_kalasarpa_yoga(chart)
        self._detect_pitradosha(chart)
        self._detect_nabhasha_yogas(chart)
        
        return self.detected_yogas
    
    def _detect_rajayogas(self, chart) -> None:
        """
        Detect Raja Yogas.
        
        Raja Yoga occurs when:
        1. Kendra lord conjoins with Trikona lord
        2. Kendra lord aspects Trikona lord
        3. Trikona lord aspects Kendra lord
        """
        # Get planet positions and houses
        planet_houses = {}
        for planet, pos in chart.planet_positions.items():
            if pos.house:
                planet_houses[planet] = pos.house
        
        # Check for conjunctions between Kendra and Trikona lords
        for p1, p2, strength in chart.conjunctions:
            h1 = planet_houses.get(p1)
            h2 = planet_houses.get(p2)
            
            if h1 and h2:
                # Check if one is Kendra lord and other is Trikona lord
                is_p1_kendra = h1.value in [1, 4, 7, 10]
                is_p1_trikona = h1.value in [1, 5, 9]
                is_p2_kendra = h2.value in [1, 4, 7, 10]
                is_p2_trikona = h2.value in [1, 5, 9]
                
                if (is_p1_kendra and is_p2_trikona) or (is_p1_trikona and is_p2_kendra):
                    # Check if they are in their own sign or exalted
                    p1_pos = chart.planet_positions[p1]
                    p2_pos = chart.planet_positions[p2]
                    
                    p1_strong = (p1_pos.sign in OWN_SIGNS.get(p1, []) or 
                                p1_pos.sign == EXALTATION.get(p1))
                    p2_strong = (p2_pos.sign in OWN_SIGNS.get(p2, []) or 
                                p2_pos.sign == EXALTATION.get(p2))
                    
                    yoga_strength = strength
                    if p1_strong:
                        yoga_strength += 0.2
                    if p2_strong:
                        yoga_strength += 0.2
                    yoga_strength = min(yoga_strength, 1.0)
                    
                    self.detected_yogas.append(YogaResult(
                        name="Raja Yoga",
                        yoga_type=YogaType.RAJA_YOGA,
                        description=f"Kendra lord {PLANET_NAMES[p1][1]} conjoins with Trikona lord {PLANET_NAMES[p2][1]}",
                        planets_involved=[p1, p2],
                        houses_involved=[h1, h2],
                        strength=yoga_strength,
                        effects=[
                            "Authority and power",
                            "Success in career",
                            "Wealth and status",
                            "Leadership qualities"
                        ],
                        is_beneficial=True
                    ))
    
    def _detect_dhanayogas(self, chart) -> None:
        """
        Detect Dhana Yogas (Wealth Yogas).
        
        Dhana Yoga occurs when:
        1. Lords of 2nd and 11th houses conjoin
        2. Lords of 2nd and 9th houses conjoin
        3. Lords of 5th and 9th houses conjoin
        4. Lords of 5th and 11th houses conjoin
        """
        planet_houses = {}
        for planet, pos in chart.planet_positions.items():
            if pos.house:
                planet_houses[planet] = pos.house
        
        for p1, p2, strength in chart.conjunctions:
            h1 = planet_houses.get(p1)
            h2 = planet_houses.get(p2)
            
            if h1 and h2:
                h1_val = h1.value
                h2_val = h2.value
                
                # Check Dhana Yoga combinations
                if ((h1_val == 2 and h2_val == 11) or (h1_val == 11 and h2_val == 2) or
                    (h1_val == 2 and h2_val == 9) or (h1_val == 9 and h2_val == 2) or
                    (h1_val == 5 and h2_val == 9) or (h1_val == 9 and h2_val == 5) or
                    (h1_val == 5 and h2_val == 11) or (h1_val == 11 and h2_val == 5)):
                    
                    self.detected_yogas.append(YogaResult(
                        name="Dhana Yoga",
                        yoga_type=YogaType.DHANA_YOGA,
                        description=f"Wealth yoga formed by {PLANET_NAMES[p1][1]} (House {h1_val}) and {PLANET_NAMES[p2][1]} (House {h2_val})",
                        planets_involved=[p1, p2],
                        houses_involved=[h1, h2],
                        strength=strength,
                        effects=[
                            "Wealth accumulation",
                            "Financial prosperity",
                            "Good income sources",
                            "Material comforts"
                        ],
                        is_beneficial=True
                    ))
    
    def _detect_chandrayogas(self, chart) -> None:
        """
        Detect Chandra Yogas.
        
        Various Yogas involving the Moon.
        """
        moon_pos = chart.planet_positions.get(Planet.MOON)
        if not moon_pos:
            return
        
        # Check for Chandra Mangala Yoga (Moon + Mars)
        mars_pos = chart.planet_positions.get(Planet.MARS)
        if mars_pos:
            diff = abs(moon_pos.longitude - mars_pos.longitude)
            if diff > 180:
                diff = 360 - diff
            
            if diff <= 10:  # Conjunction
                self.detected_yogas.append(YogaResult(
                    name="Chandra Mangala Yoga",
                    yoga_type=YogaType.CHANDRA_YOGA,
                    description="Moon conjunct Mars",
                    planets_involved=[Planet.MOON, Planet.MARS],
                    houses_involved=[moon_pos.house, mars_pos.house],
                    strength=1.0 - (diff / 10),
                    effects=[
                        "Earning through honest means",
                        "Good reputation",
                        "Courage and determination",
                        "Wealth through efforts"
                    ],
                    is_beneficial=True
                ))
        
        # Check for Kemadruma Yoga (no planets around Moon)
        has_nearby_planet = False
        for planet, pos in chart.planet_positions.items():
            if planet in [Planet.MOON, Planet.RAHU, Planet.KETU]:
                continue
            diff = abs(moon_pos.longitude - pos.longitude)
            if diff > 180:
                diff = 360 - diff
            if diff <= 12:  # Within 12 degrees
                has_nearby_planet = True
                break
        
        if not has_nearby_planet:
            self.detected_yogas.append(YogaResult(
                name="Kemadruma Yoga",
                yoga_type=YogaType.CHANDRA_YOGA,
                description="No planets conjunct or aspecting Moon closely",
                planets_involved=[Planet.MOON],
                houses_involved=[moon_pos.house],
                strength=0.8,
                effects=[
                    "Emotional challenges",
                    "Need for self-reliance",
                    "Spiritual growth through difficulties",
                    "May face loneliness"
                ],
                is_beneficial=False
            ))
    
    def _detect_mahapurushayogas(self, chart) -> None:
        """
        Detect Maha Purusha Yogas.
        
        Occurs when a planet is in its Moolatrikona or exaltation sign
        and in a Kendra house (1, 4, 7, 10).
        """
        for planet in [Planet.MARS, Planet.MERCURY, Planet.JUPITER, 
                       Planet.VENUS, Planet.SATURN]:
            pos = chart.planet_positions.get(planet)
            if not pos or not pos.house:
                continue
            
            # Check if in Kendra
            if pos.house.value not in [1, 4, 7, 10]:
                continue
            
            # Check if in Moolatrikona or exaltation
            if pos.sign == EXALTATION.get(planet):
                yoga_name = f"Maha Purusha Yoga ({PLANET_NAMES[planet][1]})"
                description = f"{PLANET_NAMES[planet][1]} exalted in Kendra"
                strength = 0.9
            elif pos.sign in OWN_SIGNS.get(planet, []):
                yoga_name = f"Maha Purusha Yoga ({PLANET_NAMES[planet][1]})"
                description = f"{PLANET_NAMES[planet][1]} in own sign in Kendra"
                strength = 0.8
            else:
                continue
            
            effects = {
                Planet.MARS: ["Military leadership", "Courage", "Property gains"],
                Planet.MERCURY: ["Intellectual prowess", "Business success", "Communication skills"],
                Planet.JUPITER: ["Wisdom", "Spiritual leadership", "Wealth"],
                Planet.VENUS: ["Artistic talent", "Luxury", "Harmonious relationships"],
                Planet.SATURN: ["Political power", "Discipline", "Long-lasting success"],
            }
            
            self.detected_yogas.append(YogaResult(
                name=yoga_name,
                yoga_type=YogaType.MAHA_PURUSHA_YOGA,
                description=description,
                planets_involved=[planet],
                houses_involved=[pos.house],
                strength=strength,
                effects=effects.get(planet, []),
                is_beneficial=True
            ))
    
    def _detect_gajakesariyoga(self, chart) -> None:
        """
        Detect Gaja Kesari Yoga.
        
        Occurs when Jupiter is in 1st, 4th, 7th, or 10th from Moon.
        """
        moon_pos = chart.planet_positions.get(Planet.MOON)
        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        
        if not moon_pos or not jupiter_pos:
            return
        
        # Calculate relative position
        diff = jupiter_pos.longitude - moon_pos.longitude
        if diff < 0:
            diff += 360
        
        # Check if Jupiter is in 1st, 4th, 7th, or 10th from Moon
        houses_from_moon = [0, 90, 180, 270]  # 1st, 4th, 7th, 10th
        
        for house_angle in houses_from_moon:
            if abs(diff - house_angle) <= 10:
                self.detected_yogas.append(YogaResult(
                    name="Gaja Kesari Yoga",
                    yoga_type=YogaType.GURU_YOGA,
                    description="Jupiter in {} from Moon".format(
                        {0: "1st", 90: "4th", 180: "7th", 270: "10th"}[house_angle]
                    ),
                    planets_involved=[Planet.JUPITER, Planet.MOON],
                    houses_involved=[moon_pos.house, jupiter_pos.house],
                    strength=1.0 - (abs(diff - house_angle) / 10),
                    effects=[
                        "Wealth and prosperity",
                        "Good reputation",
                        "Intelligence and wisdom",
                        "Success in all endeavors",
                        "Long life"
                    ],
                    is_beneficial=True
                ))
                break
    
    def _detect_budhaadityayoga(self, chart) -> None:
        """
        Detect Budha Aditya Yoga.
        
        Occurs when Sun and Mercury are conjunct.
        """
        sun_pos = chart.planet_positions.get(Planet.SUN)
        mercury_pos = chart.planet_positions.get(Planet.MERCURY)
        
        if not sun_pos or not mercury_pos:
            return
        
        diff = abs(sun_pos.longitude - mercury_pos.longitude)
        if diff > 180:
            diff = 360 - diff
        
        if diff <= 10:
            self.detected_yogas.append(YogaResult(
                name="Budha Aditya Yoga",
                yoga_type=YogaType.BUDDHA_YOGA,
                description="Sun conjunct Mercury",
                planets_involved=[Planet.SUN, Planet.MERCURY],
                houses_involved=[sun_pos.house, mercury_pos.house],
                strength=1.0 - (diff / 10),
                effects=[
                    "Intelligence and wisdom",
                    "Good communication skills",
                    "Success in education",
                    "Business acumen"
                ],
                is_beneficial=True
            ))
    
    def _detect_chandramangalyoga(self, chart) -> None:
        """
        Detect Chandra Mangala Yoga.
        
        Already handled in _detect_chandrayogas
        """
        pass
    
    def _detect_amalayoga(self, chart) -> None:
        """
        Detect Amala Yoga.
        
        Occurs when a natural benefic is in the 10th house from Lagna or Moon.
        """
        benefics = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
        
        # Check from Lagna
        ascendant = chart.ascendant
        if ascendant:
            tenth_house_num = ((ascendant.sign.value + 9) % 12) + 1
            tenth_house = chart.houses.get(tenth_house_num)
            
            if tenth_house:
                for planet in tenth_house.planets:
                    if planet in benefics:
                        self.detected_yogas.append(YogaResult(
                            name="Amala Yoga",
                            yoga_type=YogaType.DHANA_YOGA,
                            description=f"{PLANET_NAMES[planet][1]} in 10th from Lagna",
                            planets_involved=[planet],
                            houses_involved=[House(tenth_house_num)],
                            strength=0.8,
                            effects=[
                                "Good reputation",
                                "Virtuous character",
                                "Success through good deeds",
                                " lasting legacy"
                            ],
                            is_beneficial=True
                        ))
    
    def _detect_viparitarajayoga(self, chart) -> None:
        """
        Detect Viparita Raja Yoga.
        
        Occurs when lords of 6th, 8th, or 12th houses are placed in
        another trika house (6th, 8th, or 12th).
        """
        planet_houses = {}
        for planet, pos in chart.planet_positions.items():
            if pos.house:
                planet_houses[planet] = pos.house
        
        # Get lords of trika houses
        trika_lords = {}
        for house_num in [6, 8, 12]:
            house = chart.houses.get(house_num)
            if house:
                trika_lords[house_num] = house.sign_lord
        
        # Check if any trika lord is in another trika house
        for house_num, lord in trika_lords.items():
            lord_house = planet_houses.get(lord)
            if lord_house and lord_house.value in [6, 8, 12] and lord_house.value != house_num:
                self.detected_yogas.append(YogaResult(
                    name="Viparita Raja Yoga",
                    yoga_type=YogaType.RAJA_YOGA,
                    description=f"House {house_num} lord {PLANET_NAMES[lord][1]} in House {lord_house.value}",
                    planets_involved=[lord],
                    houses_involved=[House(house_num), lord_house],
                    strength=0.7,
                    effects=[
                        "Success after initial struggles",
                        "Victory over enemies",
                        "Unexpected gains",
                        "Transformation through challenges"
                    ],
                    is_beneficial=True
                ))
    
    def _detect_kalasarpa_yoga(self, chart) -> None:
        """
        Detect Kalasarpa Yoga.
        
        Occurs when all planets are between Rahu and Ketu.
        """
        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        ketu_pos = chart.planet_positions.get(Planet.KETU)
        
        if not rahu_pos or not ketu_pos:
            return
        
        rahu_long = rahu_pos.longitude
        ketu_long = ketu_pos.longitude
        
        # Check if all other planets are between Rahu and Ketu
        all_between = True
        for planet, pos in chart.planet_positions.items():
            if planet in [Planet.RAHU, Planet.KETU]:
                continue
            
            planet_long = pos.longitude
            
            # Check if planet is between Rahu and Ketu
            if rahu_long < ketu_long:
                # Normal case: Rahu < Ketu
                if not (rahu_long <= planet_long <= ketu_long):
                    all_between = False
                    break
            else:
                # Wrapping case: Rahu > Ketu
                if not (planet_long >= rahu_long or planet_long <= ketu_long):
                    all_between = False
                    break
        
        if all_between:
            self.detected_yogas.append(YogaResult(
                name="Kalasarpa Yoga",
                yoga_type=YogaType.KALASARPAYOGA,
                description="All planets between Rahu and Ketu",
                planets_involved=[Planet.RAHU, Planet.KETU],
                houses_involved=[rahu_pos.house, ketu_pos.house],
                strength=0.8,
                effects=[
                    "Intense karmic patterns",
                    "Spiritual transformation",
                    "Life filled with challenges",
                    "Potential for great achievements"
                ],
                is_beneficial=False  # Can be challenging
            ))
    
    def _detect_pitradosha(self, chart) -> None:
        """
        Detect Pitra Dosha.
        
        Occurs when Rahu/Ketu conjoins or aspects Sun/Moon,
        especially in certain houses.
        """
        sun_pos = chart.planet_positions.get(Planet.SUN)
        moon_pos = chart.planet_positions.get(Planet.MOON)
        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        ketu_pos = chart.planet_positions.get(Planet.KETU)
        
        if not sun_pos or not rahu_pos or not ketu_pos:
            return
        
        # Check Rahu-Sun conjunction
        diff_rahu_sun = abs(rahu_pos.longitude - sun_pos.longitude)
        if diff_rahu_sun > 180:
            diff_rahu_sun = 360 - diff_rahu_sun
        
        if diff_rahu_sun <= 10:
            self.detected_yogas.append(YogaResult(
                name="Pitra Dosha",
                yoga_type=YogaType.PITRA_DOSHA,
                description="Rahu conjunct Sun",
                planets_involved=[Planet.RAHU, Planet.SUN],
                houses_involved=[rahu_pos.house, sun_pos.house],
                strength=1.0 - (diff_rahu_sun / 10),
                effects=[
                    "Ancestral karmic patterns",
                    "Challenges in career",
                    "Health issues",
                    "Need for ancestral remedies"
                ],
                is_beneficial=False
            ))
        
        # Check Ketu-Sun conjunction
        diff_ketu_sun = abs(ketu_pos.longitude - sun_pos.longitude)
        if diff_ketu_sun > 180:
            diff_ketu_sun = 360 - diff_ketu_sun
        
        if diff_ketu_sun <= 10:
            self.detected_yogas.append(YogaResult(
                name="Pitra Dosha",
                yoga_type=YogaType.PITRA_DOSHA,
                description="Ketu conjunct Sun",
                planets_involved=[Planet.KETU, Planet.SUN],
                houses_involved=[ketu_pos.house, sun_pos.house],
                strength=1.0 - (diff_ketu_sun / 10),
                effects=[
                    "Ancestral karmic patterns",
                    "Spiritual challenges",
                    "Need for spiritual practices",
                    "Ancestral remedies required"
                ],
                is_beneficial=False
            ))
    
    def _detect_nabhasha_yogas(self, chart) -> None:
        """
        Detect Nabhasha Yogas.
        
        These are Yogas based on the arrangement of planets in signs.
        """
        # Check for Sankhya Yoga (planets in same element signs)
        element_count = {"fire": 0, "earth": 0, "air": 0, "water": 0}
        
        from .constants import SIGN_ELEMENTS
        
        for planet, pos in chart.planet_positions.items():
            if planet in [Planet.RAHU, Planet.KETU]:
                continue
            element = SIGN_ELEMENTS.get(pos.sign)
            if element:
                element_count[element.value] += 1
        
        # Check for single element dominance
        for element, count in element_count.items():
            if count >= 5:
                self.detected_yogas.append(YogaResult(
                    name=f"Sankhya Yoga ({element.title()})",
                    yoga_type=YogaType.NABHASHA_YOGA,
                    description=f"{count} planets in {element} signs",
                    planets_involved=[],
                    houses_involved=[],
                    strength=0.6,
                    effects=[
                        f"Strong {element} element influence",
                        "Dominant personality traits",
                        "Specific life focus"
                    ],
                    is_beneficial=True
                ))
    
    def format_yoga_results(self, yogas: List[YogaResult]) -> str:
        """
        Format detected Yogas as readable text.
        
        Args:
            yogas: List of YogaResult objects
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append("=" * 60)
        lines.append("DETECTED YOGAS IN BIRTH CHART")
        lines.append("=" * 60)
        
        if not yogas:
            lines.append("\nNo significant Yogas detected.")
        else:
            for yoga in yogas:
                beneficial = "[+]" if yoga.is_beneficial else "[-]"
                lines.append(f"\n{yoga.name} [{beneficial}]")
                lines.append(f"Type: {yoga.yoga_type.value}")
                lines.append(f"Description: {yoga.description}")
                lines.append(f"Planets: {', '.join([PLANET_NAMES[p][1] for p in yoga.planets_involved])}")
                lines.append(f"Strength: {yoga.strength:.2f}")
                
                if yoga.effects:
                    lines.append("Effects:")
                    for effect in yoga.effects:
                        lines.append(f"  • {effect}")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)
