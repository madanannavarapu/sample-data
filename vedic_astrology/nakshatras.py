"""
Nakshatra Calculator
====================
Calculates Nakshatra positions and their influences.
Based on Vedic astronomical texts.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .constants import (
    Planet, Nakshatra, Rashi,
    NAKSHATRA_NAMES, NAKSHATRA_LORDS,
    RASHI_NAMES, PLANET_NAMES,
    SIGN_LORDS, SIGN_ELEMENTS, SIGN_QUALITIES,
    Element, Quality
)


@dataclass
class NakshatraData:
    """Complete Nakshatra information"""
    nakshatra: Nakshatra
    name: str
    pada: int
    lord: Planet
    rashi: Rashi
    rashi_lord: Planet
    element: Element
    quality: Quality
    longitude: float
    start_degree: float
    end_degree: float
    symbol: str
    deity: str
    nature: str


# Nakshatra detailed information
NAKSHATRA_INFO = {
    Nakshatra.ASHWINI: {
        "symbol": "Horse's head",
        "deity": "Ashwini Kumaras (Divine doctors)",
        "nature": "Swiftness, healing, new beginnings",
        "odiac_start": 0,
    },
    Nakshatra.BHARANI: {
        "symbol": "Yoni (female organ)",
        "deity": "Yama (God of death)",
        "nature": "Transformation, birth, death",
        "odiac_start": 13.333,
    },
    Nakshatra.KRITTIKA: {
        "symbol": "Razor/Axe",
        "deity": "Agni (Fire god)",
        "nature": "Cutting, purification, sharpness",
        "odiac_start": 26.666,
    },
    Nakshatra.ROHINI: {
        "symbol": "Ox cart/Chariot",
        "deity": "Brahma (Creator)",
        "nature": "Fertility, beauty, sensuality",
        "odiac_start": 40.0,
    },
    Nakshatra.MRIGASHIRA: {
        "symbol": "Deer's head",
        "deity": "Soma (Moon god)",
        "nature": "Seeking, searching, curiosity",
        "odiac_start": 53.333,
    },
    Nakshatra.ARDRA: {
        "symbol": "Teardrop/Diamond",
        "deity": "Rudra (Storm god)",
        "nature": "Transformation through hardship",
        "odiac_start": 66.666,
    },
    Nakshatra.PUNARVASU: {
        "symbol": "Bow and quiver",
        "deity": "Aditi (Mother of gods)",
        "nature": "Renewal, return, restoration",
        "odiac_start": 80.0,
    },
    Nakshatra.PUSHYA: {
        "symbol": "Lotus/Udder of cow",
        "deity": "Brihaspati (Jupiter)",
        "nature": "Nourishment, spiritual growth",
        "odiac_start": 93.333,
    },
    Nakshatra.ASHLESHA: {
        "symbol": "Serpent",
        "deity": "Naga (Serpent gods)",
        "nature": "Mysticism, healing, kundalini",
        "odiac_start": 106.666,
    },
    Nakshatra.MAGHA: {
        "symbol": "Royal throne",
        "deity": "Pitris (Ancestors)",
        "nature": "Royalty, power, ancestral karma",
        "odiac_start": 120.0,
    },
    Nakshatra.PURVA_PHALGUNI: {
        "symbol": "Hammock/Back legs of bed",
        "deity": "Bhaga (God of fortune)",
        "nature": "Pleasure, creativity, romance",
        "odiac_start": 133.333,
    },
    Nakshatra.UTTARA_PHALGUNI: {
        "symbol": "Back legs of bed",
        "deity": "Aryaman (God of patronage)",
        "nature": "Marriage, contracts, patronage",
        "odiac_start": 146.666,
    },
    Nakshatra.HASTA: {
        "symbol": "Hand/Fist",
        "deity": "Savitar (Sun god)",
        "nature": "Skill, craftsmanship, healing",
        "odiac_start": 160.0,
    },
    Nakshatra.CHITRA: {
        "symbol": "Pearl/Sparkling",
        "deity": "Vishwakarma (Divine architect)",
        "nature": "Artistry, beauty, innovation",
        "odiac_start": 173.333,
    },
    Nakshatra.SWATI: {
        "symbol": "Coral/Young plant sprout",
        "deity": "Vayu (Wind god)",
        "nature": "Independence, flexibility, freedom",
        "odiac_start": 186.666,
    },
    Nakshatra.VISHAKHA: {
        "symbol": "Archway/Triumphal arch",
        "deity": "Indra-Agni (Gods of rain/fire)",
        "nature": "Determination, goal-oriented",
        "odiac_start": 200.0,
    },
    Nakshatra.ANURADHA: {
        "symbol": "Lotus/Arc lamp",
        "deity": "Mitra (Friendship god)",
        "nature": "Devotion, friendship, discipline",
        "odiac_start": 213.333,
    },
    Nakshatra.JYESHTHA: {
        "symbol": "Umbrella/Earring",
        "deity": "Indra (King of gods)",
        "nature": "Seniority, leadership, protection",
        "odiac_start": 226.666,
    },
    Nakshatra.MULA: {
        "symbol": "Bunch of roots",
        "deity": "Nirrti (Goddess of destruction)",
        "nature": "Investigation, research, root causes",
        "odiac_start": 240.0,
    },
    Nakshatra.PURVA_ASHADHA: {
        "symbol": "Fan/Tusk of elephant",
        "deity": "Apas (Water goddess)",
        "nature": "Invincibility, purification, flow",
        "odiac_start": 253.333,
    },
    Nakshatra.UTTARA_ASHADHA: {
        "symbol": "Tusk/Planks of bed",
        "deity": "Vishvadevas (Universal gods)",
        "nature": "Victory, authority, universal",
        "odiac_start": 266.666,
    },
    Nakshatra.SHRAVANA: {
        "symbol": "Ear/Three footprints",
        "deity": "Vishnu (Preserver god)",
        "nature": "Learning, listening, devotion",
        "odiac_start": 280.0,
    },
    Nakshatra.DHANISHTA: {
        "symbol": "Drum/Musical instrument",
        "deity": "Vasus (Eight elemental gods)",
        "nature": "Wealth, music, fame",
        "odiac_start": 293.333,
    },
    Nakshatra.SHATABHISHA: {
        "symbol": "Circle/Empty circle",
        "deity": "Varuna (God of cosmic waters)",
        "nature": "Healing, mystery, cyclical",
        "odiac_start": 306.666,
    },
    Nakshatra.PURVA_BHADRAPADA: {
        "symbol": "Sword/Front of funeral cot",
        "deity": "Aja Ekapada (One-footed goat)",
        "nature": "Transformation, austerities",
        "odiac_start": 320.0,
    },
    Nakshatra.UTTARA_BHADRAPADA: {
        "symbol": "Twin swords/Back of funeral cot",
        "deity": "Ahir Budhnya (Serpent of wisdom)",
        "nature": "Spiritual awakening, Tapasya",
        "odiac_start": 333.333,
    },
    Nakshatra.REVATI: {
        "symbol": "Fish/Drum",
        "deity": "Pushan (Nourishing god)",
        "nature": "Journey, protection, completion",
        "odiac_start": 346.666,
    },
}


class NakshatraCalculator:
    """
    Calculates Nakshatra positions and their influences.
    
    The 27 Nakshatras each span 13°20' (13.3333...) of the zodiac.
    Each Nakshatra has 4 Padas (quarters) of 3°20' each.
    """
    
    def __init__(self):
        """Initialize the Nakshatra calculator"""
        self.nakshatra_span = 360 / 27  # 13.3333... degrees
        self.pada_span = self.nakshatra_span / 4  # 3.3333... degrees
    
    def get_nakshatra_from_longitude(self, longitude: float) -> NakshatraData:
        """
        Get Nakshatra information from a longitude.
        
        Args:
            longitude: Sidereal longitude in degrees (0-360)
            
        Returns:
            NakshatraData object
        """
        # Normalize longitude
        longitude = longitude % 360
        
        # Calculate Nakshatra index
        nakshatra_index = int(longitude / self.nakshatra_span)
        nakshatra = Nakshatra(nakshatra_index)
        
        # Calculate position within Nakshatra
        position_in_nakshatra = longitude % self.nakshatra_span
        
        # Calculate Pada (1-4)
        pada = int(position_in_nakshatra / self.pada_span) + 1
        if pada > 4:
            pada = 4
        
        # Get Nakshatra info
        info = NAKSHATRA_INFO[nakshatra]
        
        # Calculate start and end degrees of this Nakshatra
        start_degree = nakshatra_index * self.nakshatra_span
        end_degree = start_degree + self.nakshatra_span
        
        # Get sign (each sign is 30 degrees)
        sign_index = int(longitude / 30)
        rashi = Rashi(sign_index)
        
        # Get Nakshatra lord
        lord = NAKSHATRA_LORDS[nakshatra]
        
        # Get sign lord
        rashi_lord = SIGN_LORDS[rashi]
        
        # Get element and quality
        from .constants import SIGN_ELEMENTS, SIGN_QUALITIES
        element = SIGN_ELEMENTS[rashi]
        quality = SIGN_QUALITIES[rashi]
        
        return NakshatraData(
            nakshatra=nakshatra,
            name=NAKSHATRA_NAMES[nakshatra],
            pada=pada,
            lord=lord,
            rashi=rashi,
            rashi_lord=rashi_lord,
            element=element,
            quality=quality,
            longitude=longitude,
            start_degree=start_degree,
            end_degree=end_degree,
            symbol=info["symbol"],
            deity=info["deity"],
            nature=info["nature"]
        )
    
    def get_nakshatra_lord(self, nakshatra: Nakshatra) -> Planet:
        """
        Get the ruling planet of a Nakshatra.
        
        Args:
            nakshatra: Nakshatra
            
        Returns:
            Ruling planet
        """
        return NAKSHATRA_LORDS[nakshatra]
    
    def get_nakshatra_lordship_chain(
        self, 
        starting_lord: Planet
    ) -> List[Planet]:
        """
        Get the complete Dasha lordship chain starting from a planet.
        
        Args:
            starting_lord: Starting planet
            
        Returns:
            Ordered list of planets in the chain
        """
        from .constants import DASHA_YEARS
        
        chain = [starting_lord]
        current = starting_lord
        
        # Order: KETU, VENUS, SUN, MOON, MARS, RAHU, JUPITER, SATURN, MERCURY
        dasha_order = [
            Planet.KETU, Planet.VENUS, Planet.SUN, Planet.MOON,
            Planet.MARS, Planet.RAHU, Planet.JUPITER, Planet.SATURN,
            Planet.MERCURY
        ]
        
        start_idx = dasha_order.index(starting_lord)
        
        for i in range(1, 9):
            idx = (start_idx + i) % 9
            chain.append(dasha_order[idx])
        
        return chain
    
    def get_nakshatra_compatibility(
        self,
        nakshatra1: Nakshatra,
        nakshatra2: Nakshatra
    ) -> float:
        """
        Calculate compatibility between two Nakshatras.
        
        Based on traditional compatibility factors.
        
        Args:
            nakshatra1: First Nakshatra
            nakshatra2: Second Nakshatra
            
        Returns:
            Compatibility score (0-1)
        """
        # Check if same Nakshatra
        if nakshatra1 == nakshatra2:
            return 0.7  # Not ideal but acceptable
        
        # Check Nakshatra Maitri (friendship)
        # This is a simplified compatibility system
        
        # Nakshatras grouped by elements
        fire_nakshatras = [
            Nakshatra.KRITTIKA, Nakshatra.PURVA_PHALGUNI, 
            Nakshatra.UTTARA_PHALGUNI, Nakshatra.PURVA_ASHADHA,
            Nakshatra.UTTARA_ASHADHA, Nakshatra.MRIGASHIRA
        ]
        
        earth_nakshatras = [
            Nakshatra.ROHINI, Nakshatra.HASTA, 
            Nakshatra.SHRAVANA, Nakshatra.DHANISHTA,
            Nakshatra.PUSHYA, Nakshatra.SWATI
        ]
        
        air_nakshatras = [
            Nakshatra.ASHWINI, Nakshatra.MAGHA,
            Nakshatra.VISHAKHA, Nakshatra.ANURADHA,
            Nakshatra.JYESHTHA, Nakshatra.SHATABHISHA
        ]
        
        water_nakshatras = [
            Nakshatra.BHARANI, Nakshatra.ARDRA,
            Nakshatra.PUNARVASU, Nakshatra.ASHLESHA,
            Nakshatra.MULA, Nakshatra.PURVA_BHADRAPADA,
            Nakshatra.UTTARA_BHADRAPADA, Nakshatra.REVATI
        ]
        
        # Same element = higher compatibility
        def get_element_group(nak):
            if nak in fire_nakshatras:
                return "fire"
            elif nak in earth_nakshatras:
                return "earth"
            elif nak in air_nakshatras:
                return "air"
            elif nak in water_nakshatras:
                return "water"
            return "unknown"
        
        elem1 = get_element_group(nakshatra1)
        elem2 = get_element_group(nakshatra2)
        
        if elem1 == elem2:
            return 0.8  # Same element
        elif (elem1 == "fire" and elem2 == "air") or (elem1 == "air" and elem2 == "fire"):
            return 0.9  # Fire-Air compatibility
        elif (elem1 == "earth" and elem2 == "water") or (elem1 == "water" and elem2 == "earth"):
            return 0.9  # Earth-Water compatibility
        elif (elem1 == "fire" and elem2 == "water") or (elem1 == "water" and elem2 == "fire"):
            return 0.4  # Fire-Water incompatibility
        elif (elem1 == "earth" and elem2 == "air") or (elem1 == "air" and elem2 == "earth"):
            return 0.4  # Earth-Air incompatibility
        else:
            return 0.6  # Neutral
    
    def format_nakshatra_info(self, data: NakshatraData) -> str:
        """
        Format Nakshatra information as readable text.
        
        Args:
            data: NakshatraData object
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append(f"Nakshatra: {data.name} (Pada {data.pada})")
        lines.append(f"Lord: {PLANET_NAMES[data.lord][1]}")
        lines.append(f"Rashi: {RASHI_NAMES[data.rashi][1]}")
        lines.append(f"Rashi Lord: {PLANET_NAMES[data.rashi_lord][1]}")
        lines.append(f"Element: {data.element.value.title()}")
        lines.append(f"Quality: {data.quality.value.title()}")
        lines.append(f"Symbol: {data.symbol}")
        lines.append(f"Deity: {data.deity}")
        lines.append(f"Nature: {data.nature}")
        lines.append(f"Longitude: {data.longitude:.4f}°")
        lines.append(f"Span: {data.start_degree:.4f}° - {data.end_degree:.4f}°")
        
        return "\n".join(lines)
    
    def get_all_nakshatras(self) -> List[NakshatraData]:
        """
        Get information for all 27 Nakshatras.
        
        Returns:
            List of NakshatraData objects
        """
        nakshatras = []
        for i in range(27):
            longitude = i * self.nakshatra_span + self.nakshatra_span / 2
            data = self.get_nakshatra_from_longitude(longitude)
            nakshatras.append(data)
        return nakshatras
