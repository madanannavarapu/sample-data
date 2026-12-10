"""
Vedic Astrology Constants
=========================
Core constants based on Surya Siddhanta and classical texts.
"""

from enum import Enum
from typing import Dict, List, Tuple

# ==================== PLANETARY CONSTANTS ====================

class Planet(Enum):
    """Planetary identifiers (Grahas)"""
    SUN = 0       # Surya
    MOON = 1      # Chandra
    MARS = 2      # Mangal
    MERCURY = 3   # Budha
    JUPITER = 4   # Guru/Brihaspati
    VENUS = 5     # Shukra
    SATURN = 6    # Shani
    RAHU = 7      # North Node (shadow planet)
    KETU = 8      # South Node (shadow planet)

# Planet names in Sanskrit and English
PLANET_NAMES: Dict[Planet, Tuple[str, str]] = {
    Planet.SUN: ("Surya", "Sun"),
    Planet.MOON: ("Chandra", "Moon"),
    Planet.MARS: ("Mangal", "Mars"),
    Planet.MERCURY: ("Budha", "Mercury"),
    Planet.JUPITER: ("Guru", "Jupiter"),
    Planet.VENUS: ("Shukra", "Venus"),
    Planet.SATURN: ("Shani", "Saturn"),
    Planet.RAHU: ("Rahu", "Rahu"),
    Planet.KETU: ("Ketu", "Ketu"),
}

# Planetary periods (Vimshottari Dasha) in years
DASHA_YEARS: Dict[Planet, float] = {
    Planet.KETU: 7,
    Planet.VENUS: 20,
    Planet.SUN: 6,
    Planet.MOON: 10,
    Planet.MARS: 7,
    Planet.RAHU: 18,
    Planet.JUPITER: 16,
    Planet.SATURN: 19,
    Planet.MERCURY: 17,
}

# Total Vimshottari cycle = 120 years
TOTAL_DASHA_YEARS = 120

# ==================== SIGN (RASHI) CONSTANTS ====================

class Rashi(Enum):
    """Zodiac signs (Rashis)"""
    ARIES = 0           # Mesha
    TAURUS = 1          # Vrishabha
    GEMINI = 2          # Mithuna
    CANCER = 3          # Karka
    LEO = 4             # Simha
    VIRGO = 5           # Kanya
    LIBRA = 6           # Tula
    SCORPIO = 7         # Vrischika
    SAGITTARIUS = 8     # Dhanus
    CAPRICORN = 9       # Makara
    AQUARIUS = 10       # Kumbha
    PISCES = 11         # Meena

# Sign names in Sanskrit and English
RASHI_NAMES: Dict[Rashi, Tuple[str, str]] = {
    Rashi.ARIES: ("Mesha", "Aries"),
    Rashi.TAURUS: ("Vrishabha", "Taurus"),
    Rashi.GEMINI: ("Mithuna", "Gemini"),
    Rashi.CANCER: ("Karka", "Cancer"),
    Rashi.LEO: ("Simha", "Leo"),
    Rashi.VIRGO: ("Kanya", "Virgo"),
    Rashi.LIBRA: ("Tula", "Libra"),
    Rashi.SCORPIO: ("Vrischika", "Scorpio"),
    Rashi.SAGITTARIUS: ("Dhanus", "Sagittarius"),
    Rashi.CAPRICORN: ("Makara", "Capricorn"),
    Rashi.AQUARIUS: ("Kumbha", "Aquarius"),
    Rashi.PISCES: ("Meena", "Pisces"),
}

# Sign ownership (Ruler of each sign)
SIGN_LORDS: Dict[Rashi, Planet] = {
    Rashi.ARIES: Planet.MARS,
    Rashi.TAURUS: Planet.VENUS,
    Rashi.GEMINI: Planet.MERCURY,
    Rashi.CANCER: Planet.MOON,
    Rashi.LEO: Planet.SUN,
    Rashi.VIRGO: Planet.MERCURY,
    Rashi.LIBRA: Planet.VENUS,
    Rashi.SCORPIO: Planet.MARS,
    Rashi.SAGITTARIUS: Planet.JUPITER,
    Rashi.CAPRICORN: Planet.SATURN,
    Rashi.AQUARIUS: Planet.SATURN,
    Rashi.PISCES: Planet.JUPITER,
}

# Sign elements (Tattva)
class Element(Enum):
    FIRE = "fire"
    EARTH = "earth"
    AIR = "air"
    WATER = "water"

SIGN_ELEMENTS: Dict[Rashi, Element] = {
    Rashi.ARIES: Element.FIRE,
    Rashi.TAURUS: Element.EARTH,
    Rashi.GEMINI: Element.AIR,
    Rashi.CANCER: Element.WATER,
    Rashi.LEO: Element.FIRE,
    Rashi.VIRGO: Element.EARTH,
    Rashi.LIBRA: Element.AIR,
    Rashi.SCORPIO: Element.WATER,
    Rashi.SAGITTARIUS: Element.FIRE,
    Rashi.CAPRICORN: Element.EARTH,
    Rashi.AQUARIUS: Element.AIR,
    Rashi.PISCES: Element.WATER,
}

# Sign qualities (Chara/Sthira/Dvisvabhava)
class Quality(Enum):
    CHARA = "movable"      # Movable/Cardinal
    STHIRA = "fixed"       # Fixed
    DVISVABHAVA = "dual"   # Dual/Mutable

SIGN_QUALITIES: Dict[Rashi, Quality] = {
    Rashi.ARIES: Quality.CHARA,
    Rashi.TAURUS: Quality.STHIRA,
    Rashi.GEMINI: Quality.DVISVABHAVA,
    Rashi.CANCER: Quality.CHARA,
    Rashi.LEO: Quality.STHIRA,
    Rashi.VIRGO: Quality.DVISVABHAVA,
    Rashi.LIBRA: Quality.CHARA,
    Rashi.SCORPIO: Quality.STHIRA,
    Rashi.SAGITTARIUS: Quality.DVISVABHAVA,
    Rashi.CAPRICORN: Quality.CHARA,
    Rashi.AQUARIUS: Quality.STHIRA,
    Rashi.PISCES: Quality.DVISVABHAVA,
}

# ==================== HOUSE (BHAVA) CONSTANTS ====================

class House(Enum):
    """Astrological houses (Bhavas)"""
    FIRST = 1       # Lagna/Ascendant - Self, personality
    SECOND = 2      # Dhana - Wealth, family
    THIRD = 3       # Sahaja - Siblings, courage
    FOURTH = 4      # Sukha - Happiness, mother, property
    FIFTH = 5       # Putra - Children, intelligence
    SIXTH = 6       # Shatru - Enemies, disease, service
    SEVENTH = 7     # Kalatra - Marriage, partnership
    EIGHTH = 8      # Mrityu - Death, obstacles, occult
    NINTH = 9       # Dharma - Fortune, father, religion
    TENTH = 10      # Karma - Career, reputation
    ELEVENTH = 11   # Labha - Gains, income
    TWELFTH = 12    # Vyaya - Loss, expenses, moksha

# House significations (Karakatvas)
HOUSE_SIGNIFICATIONS: Dict[House, List[str]] = {
    House.FIRST: ["Self", "Personality", "Body", "Health", "Character"],
    House.SECOND: ["Wealth", "Family", "Food", "Speech", "Right eye"],
    House.THIRD: ["Siblings", "Courage", "Communication", "Arms", "Short travels"],
    House.FOURTH: ["Mother", "Home", "Property", "Vehicles", "Happiness"],
    House.FIFTH: ["Children", "Intelligence", "Education", "Romance", "Past karma"],
    House.SIXTH: ["Enemies", "Disease", "Debt", "Service", "Obstacles"],
    House.SEVENTH: ["Marriage", "Spouse", "Partnership", "Business", "Sex"],
    House.EIGHTH: ["Longevity", "Obstacles", "Occult", "Inheritance", "Hidden"],
    House.NINTH: ["Fortune", "Father", "Religion", "Long travel", "Higher learning"],
    House.TENTH: ["Career", "Fame", "Authority", "Government", "Status"],
    House.ELEVENTH: ["Income", "Gains", "Friends", "Elder siblings", "Fulfillment"],
    House.TWELFTH: ["Loss", "Expenses", "Foreign travel", "Liberation", "Sleep"],
}

# ==================== NAKSHATRA CONSTANTS ====================

class Nakshatra(Enum):
    """27 Nakshatras (Lunar Mansions)"""
    ASHWINI = 0
    BHARANI = 1
    KRITTIKA = 2
    ROHINI = 3
    MRIGASHIRA = 4
    ARDRA = 5
    PUNARVASU = 6
    PUSHYA = 7
    ASHLESHA = 8
    MAGHA = 9
    PURVA_PHALGUNI = 10
    UTTARA_PHALGUNI = 11
    HASTA = 12
    CHITRA = 13
    SWATI = 14
    VISHAKHA = 15
    ANURADHA = 16
    JYESHTHA = 17
    MULA = 18
    PURVA_ASHADHA = 19
    UTTARA_ASHADHA = 20
    SHRAVANA = 21
    DHANISHTA = 22
    SHATABHISHA = 23
    PURVA_BHADRAPADA = 24
    UTTARA_BHADRAPADA = 25
    REVATI = 26

# Nakshatra names in Sanskrit
NAKSHATRA_NAMES: Dict[Nakshatra, str] = {
    Nakshatra.ASHWINI: "Ashwini",
    Nakshatra.BHARANI: "Bharani",
    Nakshatra.KRITTIKA: "Krittika",
    Nakshatra.ROHINI: "Rohini",
    Nakshatra.MRIGASHIRA: "Mrigashira",
    Nakshatra.ARDRA: "Ardra",
    Nakshatra.PUNARVASU: "Punarvasu",
    Nakshatra.PUSHYA: "Pushya",
    Nakshatra.ASHLESHA: "Ashlesha",
    Nakshatra.MAGHA: "Magha",
    Nakshatra.PURVA_PHALGUNI: "Purva Phalguni",
    Nakshatra.UTTARA_PHALGUNI: "Uttara Phalguni",
    Nakshatra.HASTA: "Hasta",
    Nakshatra.CHITRA: "Chitra",
    Nakshatra.SWATI: "Swati",
    Nakshatra.VISHAKHA: "Vishakha",
    Nakshatra.ANURADHA: "Anuradha",
    Nakshatra.JYESHTHA: "Jyeshtha",
    Nakshatra.MULA: "Mula",
    Nakshatra.PURVA_ASHADHA: "Purva Ashadha",
    Nakshatra.UTTARA_ASHADHA: "Uttara Ashadha",
    Nakshatra.SHRAVANA: "Shravana",
    Nakshatra.DHANISHTA: "Dhanishta",
    Nakshatra.SHATABHISHA: "Shatabhisha",
    Nakshatra.PURVA_BHADRAPADA: "Purva Bhadrapada",
    Nakshatra.UTTARA_BHADRAPADA: "Uttara Bhadrapada",
    Nakshatra.REVATI: "Revati",
}

# Nakshatra Lords (Planetary rulers)
NAKSHATRA_LORDS: Dict[Nakshatra, Planet] = {
    Nakshatra.ASHWINI: Planet.KETU,
    Nakshatra.BHARANI: Planet.VENUS,
    Nakshatra.KRITTIKA: Planet.SUN,
    Nakshatra.ROHINI: Planet.MOON,
    Nakshatra.MRIGASHIRA: Planet.MARS,
    Nakshatra.ARDRA: Planet.RAHU,
    Nakshatra.PUNARVASU: Planet.JUPITER,
    Nakshatra.PUSHYA: Planet.SATURN,
    Nakshatra.ASHLESHA: Planet.MERCURY,
    Nakshatra.MAGHA: Planet.KETU,
    Nakshatra.PURVA_PHALGUNI: Planet.VENUS,
    Nakshatra.UTTARA_PHALGUNI: Planet.SUN,
    Nakshatra.HASTA: Planet.MOON,
    Nakshatra.CHITRA: Planet.MARS,
    Nakshatra.SWATI: Planet.RAHU,
    Nakshatra.VISHAKHA: Planet.JUPITER,
    Nakshatra.ANURADHA: Planet.SATURN,
    Nakshatra.JYESHTHA: Planet.MERCURY,
    Nakshatra.MULA: Planet.KETU,
    Nakshatra.PURVA_ASHADHA: Planet.VENUS,
    Nakshatra.UTTARA_ASHADHA: Planet.SUN,
    Nakshatra.SHRAVANA: Planet.MOON,
    Nakshatra.DHANISHTA: Planet.MARS,
    Nakshatra.SHATABHISHA: Planet.RAHU,
    Nakshatra.PURVA_BHADRAPADA: Planet.JUPITER,
    Nakshatra.UTTARA_BHADRAPADA: Planet.SATURN,
    Nakshatra.REVATI: Planet.MERCURY,
}

# Nakshatra Padas (4 per nakshatra)
NAKSHATRA_PADA_RASHI: Dict[Tuple[Nakshatra, int], Rashi] = {
    # Ashwini
    (Nakshatra.ASHWINI, 1): Rashi.ARIES,
    (Nakshatra.ASHWINI, 2): Rashi.ARIES,
    (Nakshatra.ASHWINI, 3): Rashi.ARIES,
    (Nakshatra.ASHWINI, 4): Rashi.ARIES,
    # Bharani
    (Nakshatra.BHARANI, 1): Rashi.ARIES,
    (Nakshatra.BHARANI, 2): Rashi.ARIES,
    (Nakshatra.BHARANI, 3): Rashi.ARIES,
    (Nakshatra.BHARANI, 4): Rashi.ARIES,
    # Krittika
    (Nakshatra.KRITTIKA, 1): Rashi.ARIES,
    (Nakshatra.KRITTIKA, 2): Rashi.TAURUS,
    (Nakshatra.KRITTIKA, 3): Rashi.TAURUS,
    (Nakshatra.KRITTIKA, 4): Rashi.TAURUS,
    # Rohini
    (Nakshatra.ROHINI, 1): Rashi.TAURUS,
    (Nakshatra.ROHINI, 2): Rashi.TAURUS,
    (Nakshatra.ROHINI, 3): Rashi.TAURUS,
    (Nakshatra.ROHINI, 4): Rashi.TAURUS,
    # Mrigashira
    (Nakshatra.MRIGASHIRA, 1): Rashi.TAURUS,
    (Nakshatra.MRIGASHIRA, 2): Rashi.GEMINI,
    (Nakshatra.MRIGASHIRA, 3): Rashi.GEMINI,
    (Nakshatra.MRIGASHIRA, 4): Rashi.GEMINI,
    # Ardra
    (Nakshatra.ARDRA, 1): Rashi.GEMINI,
    (Nakshatra.ARDRA, 2): Rashi.GEMINI,
    (Nakshatra.ARDRA, 3): Rashi.GEMINI,
    (Nakshatra.ARDRA, 4): Rashi.GEMINI,
    # Punarvasu
    (Nakshatra.PUNARVASU, 1): Rashi.GEMINI,
    (Nakshatra.PUNARVASU, 2): Rashi.CANCER,
    (Nakshatra.PUNARVASU, 3): Rashi.CANCER,
    (Nakshatra.PUNARVASU, 4): Rashi.CANCER,
    # Pushya
    (Nakshatra.PUSHYA, 1): Rashi.CANCER,
    (Nakshatra.PUSHYA, 2): Rashi.CANCER,
    (Nakshatra.PUSHYA, 3): Rashi.CANCER,
    (Nakshatra.PUSHYA, 4): Rashi.CANCER,
    # Ashlesha
    (Nakshatra.ASHLESHA, 1): Rashi.CANCER,
    (Nakshatra.ASHLESHA, 2): Rashi.CANCER,
    (Nakshatra.ASHLESHA, 3): Rashi.CANCER,
    (Nakshatra.ASHLESHA, 4): Rashi.CANCER,
    # Magha
    (Nakshatra.MAGHA, 1): Rashi.LEO,
    (Nakshatra.MAGHA, 2): Rashi.LEO,
    (Nakshatra.MAGHA, 3): Rashi.LEO,
    (Nakshatra.MAGHA, 4): Rashi.LEO,
    # Purva Phalguni
    (Nakshatra.PURVA_PHALGUNI, 1): Rashi.LEO,
    (Nakshatra.PURVA_PHALGUNI, 2): Rashi.LEO,
    (Nakshatra.PURVA_PHALGUNI, 3): Rashi.LEO,
    (Nakshatra.PURVA_PHALGUNI, 4): Rashi.LEO,
    # Uttara Phalguni
    (Nakshatra.UTTARA_PHALGUNI, 1): Rashi.LEO,
    (Nakshatra.UTTARA_PHALGUNI, 2): Rashi.VIRGO,
    (Nakshatra.UTTARA_PHALGUNI, 3): Rashi.VIRGO,
    (Nakshatra.UTTARA_PHALGUNI, 4): Rashi.VIRGO,
    # Hasta
    (Nakshatra.HASTA, 1): Rashi.VIRGO,
    (Nakshatra.HASTA, 2): Rashi.VIRGO,
    (Nakshatra.HASTA, 3): Rashi.VIRGO,
    (Nakshatra.HASTA, 4): Rashi.VIRGO,
    # Chitra
    (Nakshatra.CHITRA, 1): Rashi.VIRGO,
    (Nakshatra.CHITRA, 2): Rashi.LIBRA,
    (Nakshatra.CHITRA, 3): Rashi.LIBRA,
    (Nakshatra.CHITRA, 4): Rashi.LIBRA,
    # Swati
    (Nakshatra.SWATI, 1): Rashi.LIBRA,
    (Nakshatra.SWATI, 2): Rashi.LIBRA,
    (Nakshatra.SWATI, 3): Rashi.LIBRA,
    (Nakshatra.SWATI, 4): Rashi.LIBRA,
    # Vishakha
    (Nakshatra.VISHAKHA, 1): Rashi.LIBRA,
    (Nakshatra.VISHAKHA, 2): Rashi.SCORPIO,
    (Nakshatra.VISHAKHA, 3): Rashi.SCORPIO,
    (Nakshatra.VISHAKHA, 4): Rashi.SCORPIO,
    # Anuradha
    (Nakshatra.ANURADHA, 1): Rashi.SCORPIO,
    (Nakshatra.ANURADHA, 2): Rashi.SCORPIO,
    (Nakshatra.ANURADHA, 3): Rashi.SCORPIO,
    (Nakshatra.ANURADHA, 4): Rashi.SCORPIO,
    # Jyeshtha
    (Nakshatra.JYESHTHA, 1): Rashi.SCORPIO,
    (Nakshatra.JYESHTHA, 2): Rashi.SCORPIO,
    (Nakshatra.JYESHTHA, 3): Rashi.SCORPIO,
    (Nakshatra.JYESHTHA, 4): Rashi.SCORPIO,
    # Mula
    (Nakshatra.MULA, 1): Rashi.SAGITTARIUS,
    (Nakshatra.MULA, 2): Rashi.SAGITTARIUS,
    (Nakshatra.MULA, 3): Rashi.SAGITTARIUS,
    (Nakshatra.MULA, 4): Rashi.SAGITTARIUS,
    # Purva Ashadha
    (Nakshatra.PURVA_ASHADHA, 1): Rashi.SAGITTARIUS,
    (Nakshatra.PURVA_ASHADHA, 2): Rashi.SAGITTARIUS,
    (Nakshatra.PURVA_ASHADHA, 3): Rashi.CAPRICORN,
    (Nakshatra.PURVA_ASHADHA, 4): Rashi.CAPRICORN,
    # Uttara Ashadha
    (Nakshatra.UTTARA_ASHADHA, 1): Rashi.CAPRICORN,
    (Nakshatra.UTTARA_ASHADHA, 2): Rashi.CAPRICORN,
    (Nakshatra.UTTARA_ASHADHA, 3): Rashi.CAPRICORN,
    (Nakshatra.UTTARA_ASHADHA, 4): Rashi.CAPRICORN,
    # Shravana
    (Nakshatra.SHRAVANA, 1): Rashi.CAPRICORN,
    (Nakshatra.SHRAVANA, 2): Rashi.CAPRICORN,
    (Nakshatra.SHRAVANA, 3): Rashi.AQUARIUS,
    (Nakshatra.SHRAVANA, 4): Rashi.AQUARIUS,
    # Dhanishta
    (Nakshatra.DHANISHTA, 1): Rashi.CAPRICORN,
    (Nakshatra.DHANISHTA, 2): Rashi.AQUARIUS,
    (Nakshatra.DHANISHTA, 3): Rashi.AQUARIUS,
    (Nakshatra.DHANISHTA, 4): Rashi.AQUARIUS,
    # Shatabhisha
    (Nakshatra.SHATABHISHA, 1): Rashi.AQUARIUS,
    (Nakshatra.SHATABHISHA, 2): Rashi.AQUARIUS,
    (Nakshatra.SHATABHISHA, 3): Rashi.AQUARIUS,
    (Nakshatra.SHATABHISHA, 4): Rashi.AQUARIUS,
    # Purva Bhadrapada
    (Nakshatra.PURVA_BHADRAPADA, 1): Rashi.AQUARIUS,
    (Nakshatra.PURVA_BHADRAPADA, 2): Rashi.PISCES,
    (Nakshatra.PURVA_BHADRAPADA, 3): Rashi.PISCES,
    (Nakshatra.PURVA_BHADRAPADA, 4): Rashi.PISCES,
    # Uttara Bhadrapada
    (Nakshatra.UTTARA_BHADRAPADA, 1): Rashi.PISCES,
    (Nakshatra.UTTARA_BHADRAPADA, 2): Rashi.PISCES,
    (Nakshatra.UTTARA_BHADRAPADA, 3): Rashi.PISCES,
    (Nakshatra.UTTARA_BHADRAPADA, 4): Rashi.PISCES,
    # Revati
    (Nakshatra.REVATI, 1): Rashi.PISCES,
    (Nakshatra.REVATI, 2): Rashi.PISCES,
    (Nakshatra.REVATI, 3): Rashi.PISCES,
    (Nakshatra.REVATI, 4): Rashi.PISCES,
}

# ==================== TITHI (LUNAR DAY) CONSTANTS ====================

class Tithi(Enum):
    """30 Tithis (Lunar Days)"""
    SHUKLA_PRATIPADA = 1
    SHUKLA_DVITIYA = 2
    SHUKLA_TRITIYA = 3
    SHUKLA_CHATURTHI = 4
    SHUKLA_PANCHAMI = 5
    SHUKLA_SHASHTHI = 6
    SHUKLA_SAPTAMI = 7
    SHUKLA_ASHTAMI = 8
    SHUKLA_NAVAMI = 9
    SHUKLA_DASHAMI = 10
    SHUKLA_EKADASHI = 11
    SHUKLA_DVADASHI = 12
    SHUKLA_TRAYodashi = 13
    SHUKLA_CHATURDASHI = 14
    PURNIMA = 15
    KRISHNA_PRATIPADA = 16
    KRISHNA_DVITIYA = 17
    KRISHNA_TRITIYA = 18
    KRISHNA_CHATURTHI = 19
    KRISHNA_PANCHAMI = 20
    KRISHNA_SHASHTHI = 21
    KRISHNA_SAPTAMI = 22
    KRISHNA_ASHTAMI = 23
    KRISHNA_NAVAMI = 24
    KRISHNA_DASHAMI = 25
    KRISHNA_EKADASHI = 26
    KRISHNA_DVADASHI = 27
    KRISHNA_TRAYodashi = 28
    KRISHNA_CHATURDASHI = 29
    AMAVASYA = 30

# Tithi names
TITHI_NAMES: Dict[Tithi, str] = {
    Tithi.SHUKLA_PRATIPADA: "Shukla Pratipada",
    Tithi.SHUKLA_DVITIYA: "Shukla Dvitiya",
    Tithi.SHUKLA_TRITIYA: "Shukla Tritiya",
    Tithi.SHUKLA_CHATURTHI: "Shukla Chaturthi",
    Tithi.SHUKLA_PANCHAMI: "Shukla Panchami",
    Tithi.SHUKLA_SHASHTHI: "Shukla Shashthi",
    Tithi.SHUKLA_SAPTAMI: "Shukla Saptami",
    Tithi.SHUKLA_ASHTAMI: "Shukla Ashtami",
    Tithi.SHUKLA_NAVAMI: "Shukla Navami",
    Tithi.SHUKLA_DASHAMI: "Shukla Dashami",
    Tithi.SHUKLA_EKADASHI: "Shukla Ekadashi",
    Tithi.SHUKLA_DVADASHI: "Shukla Dwadashi",
    Tithi.SHUKLA_TRAYodashi: "Shukla Trayodashi",
    Tithi.SHUKLA_CHATURDASHI: "Shukla Chaturdashi",
    Tithi.PURNIMA: "Purnima",
    Tithi.KRISHNA_PRATIPADA: "Krishna Pratipada",
    Tithi.KRISHNA_DVITIYA: "Krishna Dvitiya",
    Tithi.KRISHNA_TRITIYA: "Krishna Tritiya",
    Tithi.KRISHNA_CHATURTHI: "Krishna Chaturthi",
    Tithi.KRISHNA_PANCHAMI: "Krishna Panchami",
    Tithi.KRISHNA_SHASHTHI: "Krishna Shashthi",
    Tithi.KRISHNA_SAPTAMI: "Krishna Saptami",
    Tithi.KRISHNA_ASHTAMI: "Krishna Ashtami",
    Tithi.KRISHNA_NAVAMI: "Krishna Navami",
    Tithi.KRISHNA_DASHAMI: "Krishna Dashami",
    Tithi.KRISHNA_EKADASHI: "Krishna Ekadashi",
    Tithi.KRISHNA_DVADASHI: "Krishna Dwadashi",
    Tithi.KRISHNA_TRAYodashi: "Krishna Trayodashi",
    Tithi.KRISHNA_CHATURDASHI: "Krishna Chaturdashi",
    Tithi.AMAVASYA: "Amavasya",
}

# ==================== YOGA CONSTANTS ====================

class YogaType(Enum):
    """Types of Yogas"""
    RAJA_YOGA = "Raja Yoga"
    DHANA_YOGA = "Dhana Yoga"
    CHANDRA_YOGA = "Chandra Yoga"
    BUDDHA_YOGA = "Budha Yoga"
    GURU_YOGA = "Guru Yoga"
    SHUKRA_YOGA = "Shukra Yoga"
    SHANI_YOGA = "Shani Yoga"
    MAHA_PURUSHA_YOGA = "Maha Purusha Yoga"
    NABHASHA_YOGA = "Nabhasha Yoga"
    DURYOGA = "Dur Yoga"
    KALASARPAYOGA = "Kalasarpa Yoga"
    PITRA_DOSHA = "Pitra Dosha"

# ==================== ASPECT (DARSHANA) CONSTANTS ====================

# Planetary aspects (Full aspects)
FULL_ASPECTS: Dict[Planet, List[House]] = {
    Planet.SATURN: [3, 7, 10],      # Saturn aspects 3rd, 7th, 10th
    Planet.JUPITER: [5, 7, 9],      # Jupiter aspects 5th, 7th, 9th
    Planet.MARS: [4, 7, 8],         # Mars aspects 4th, 7th, 8th
    Planet.SUN: [7],                # Sun aspects 7th only
    Planet.MOON: [7],               # Moon aspects 7th only
    Planet.MERCURY: [7],            # Mercury aspects 7th only
    Planet.VENUS: [7],              # Venus aspects 7th only
    Planet.RAHU: [5, 7, 9],         # Rahu aspects like Jupiter
    Planet.KETU: [5, 7, 9],         # Ketu aspects like Jupiter
}

# Special aspects (Partial aspects)
PARTIAL_ASPECTS: Dict[Planet, List[Tuple[House, float]]] = {
    Planet.JUPITER: [(3, 0.5), (5, 0.5)],  # 50% aspect on 3rd and 5th
}

# ==================== STRENGTH CONSTANTS ====================

# Exaltation signs (Ucha)
EXALTATION: Dict[Planet, Rashi] = {
    Planet.SUN: Rashi.ARIES,
    Planet.MOON: Rashi.TAURUS,
    Planet.MARS: Rashi.CAPRICORN,
    Planet.MERCURY: Rashi.VIRGO,
    Planet.JUPITER: Rashi.CANCER,
    Planet.VENUS: Rashi.PISCES,
    Planet.SATURN: Rashi.LIBRA,
}

# Debilitation signs (Neecha)
DEBILITATION: Dict[Planet, Rashi] = {
    Planet.SUN: Rashi.LIBRA,
    Planet.MOON: Rashi.SCORPIO,
    Planet.MARS: Rashi.CANCER,
    Planet.MERCURY: Rashi.PISCES,
    Planet.JUPITER: Rashi.CAPRICORN,
    Planet.VENUS: Rashi.VIRGO,
    Planet.SATURN: Rashi.ARIES,
}

# Moolatrikona signs (Own sign with specific degrees)
MOOLATRIKONA: Dict[Planet, Tuple[Rashi, float, float]] = {
    Planet.SUN: (Rashi.LEO, 0, 20),          # Leo 0-20 degrees
    Planet.MOON: (Rashi.TAURUS, 4, 20),      # Taurus 4-20 degrees
    Planet.MARS: (Rashi.ARIES, 0, 12),       # Aries 0-12 degrees
    Planet.MERCURY: (Rashi.VIRGO, 15, 20),   # Virgo 15-20 degrees
    Planet.JUPITER: (Rashi.SAGITTARIUS, 0, 10),  # Sagittarius 0-10 degrees
    Planet.VENUS: (Rashi.LIBRA, 0, 15),      # Libra 0-15 degrees
    Planet.SATURN: (Rashi.AQUARIUS, 0, 20),  # Aquarius 0-20 degrees
}

# Own signs (Svakshetra)
OWN_SIGNS: Dict[Planet, List[Rashi]] = {
    Planet.SUN: [Rashi.LEO],
    Planet.MOON: [Rashi.CANCER],
    Planet.MARS: [Rashi.ARIES, Rashi.SCORPIO],
    Planet.MERCURY: [Rashi.GEMINI, Rashi.VIRGO],
    Planet.JUPITER: [Rashi.SAGITTARIUS, Rashi.PISCES],
    Planet.VENUS: [Rashi.TAURUS, Rashi.LIBRA],
    Planet.SATURN: [Rashi.CAPRICORN, Rashi.AQUARIUS],
    Planet.RAHU: [],
    Planet.KETU: [],
}

# Friendly signs (Mitra)
FRIENDLY_SIGNS: Dict[Planet, List[Rashi]] = {
    Planet.SUN: [Rashi.ARIES, Rashi.SCORPIO, Rashi.SAGITTARIUS, Rashi.PISCES],
    Planet.MOON: [Rashi.ARIES, Rashi.TAURUS, Rashi.SAGITTARIUS],
    Planet.MARS: [Rashi.CANCER, Rashi.LEO, Rashi.SAGITTARIUS, Rashi.PISCES],
    Planet.MERCURY: [Rashi.ARIES, Rashi.LEO],
    Planet.JUPITER: [Rashi.CANCER, Rashi.LEO, Rashi.SCORPIO, Rashi.PISCES],
    Planet.VENUS: [Rashi.CAPRICORN, Rashi.AQUARIUS],
    Planet.SATURN: [Rashi.GEMINI, Rashi.VIRGO, Rashi.LIBRA, Rashi.AQUARIUS],
    Planet.RAHU: [],
    Planet.KETU: [],
}

# Enemy signs (Shatru)
ENEMY_SIGNS: Dict[Planet, List[Rashi]] = {
    Planet.SUN: [Rashi.LIBRA, Rashi.TAURUS],
    Planet.MOON: [Rashi.VIRGO, Rashi.SCORPIO],
    Planet.MARS: [Rashi.LIBRA, Rashi.TAURUS],
    Planet.MERCURY: [Rashi.SAGITTARIUS, Rashi.PISCES],
    Planet.JUPITER: [Rashi.GEMINI, Rashi.VIRGO],
    Planet.VENUS: [Rashi.ARIES, Rashi.SCORPIO],
    Planet.SATURN: [Rashi.ARIES, Rashi.CANCER, Rashi.LEO],
    Planet.RAHU: [],
    Planet.KETU: [],
}

# ==================== LAGNA (ASCENDANT) CONSTANTS ====================

# Lagna in degrees (approximate for each sign)
LAGNA_DEGREES: Dict[Rashi, float] = {
    Rashi.ARIES: 0,
    Rashi.TAURUS: 30,
    Rashi.GEMINI: 60,
    Rashi.CANCER: 90,
    Rashi.LEO: 120,
    Rashi.VIRGO: 150,
    Rashi.LIBRA: 180,
    Rashi.SCORPIO: 210,
    Rashi.SAGITTARIUS: 240,
    Rashi.CAPRICORN: 270,
    Rashi.AQUARIUS: 300,
    Rashi.PISCES: 330,
}

# ==================== DIVISIONAL CHART CONSTANTS ====================

class DivisionalChart(Enum):
    """Divisional charts (Vargas)"""
    RASI = 1          # D-1: Main birth chart
    HORASTAMSHA = 2   # D-2: Wealth
    DREKKANA = 3      # D-3: Siblings
    CHATURTHAMSHA = 4 # D-4: Property
    SAPTAMAMSHA = 7   # D-7: Children
    NAVAMSHA = 9      # D-9: Fortune/Marriage
    DASHAMAMSHA = 10  # D-10: Career
    DWADASHAMSHA = 12 # D-12: Parents
    SHODASHAMSHA = 16 # D-16: Vehicles/Comforts
    VIMSHAMSHA = 20   # D-20: Spiritual
    CHATURVIMSHAMSHA = 24  # D-24: Education
    SAPTAVIMSHAMSHA = 27   # D-27: Strength
    TRIMSHAMSHA = 30  # D-30: Evils/Obstacles
    KAVCHATAMSHA = 40 # D-40: Maternal legacy
    AKSHAVEDAMSHA = 45  # D-45: Paternal legacy
    SHASHTIAMSHA = 60   # D-60: Previous life karma

# ==================== DASHA PRANA.constants ====================

# Antardasha periods within each Mahadasha
ANTARDASHA_YEARS: Dict[Planet, Dict[Planet, float]] = {
    Planet.KETU: {
        Planet.KETU: 0.39,
        Planet.VENUS: 1.11,
        Planet.SUN: 0.33,
        Planet.MOON: 0.56,
        Planet.MARS: 0.39,
        Planet.RAHU: 1.0,
        Planet.JUPITER: 0.89,
        Planet.SATURN: 1.06,
        Planet.MERCURY: 0.94,
    },
    Planet.VENUS: {
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
    },
    Planet.SUN: {
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
    },
    Planet.MOON: {
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
    },
    Planet.MARS: {
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
    },
    Planet.RAHU: {
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
    },
    Planet.JUPITER: {
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
    },
    Planet.SATURN: {
        Planet.MERCURY: 1.7,
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
    },
    Planet.MERCURY: {
        Planet.KETU: 0.7,
        Planet.VENUS: 2.0,
        Planet.SUN: 0.6,
        Planet.MOON: 1.0,
        Planet.MARS: 0.7,
        Planet.RAHU: 1.8,
        Planet.JUPITER: 1.6,
        Planet.SATURN: 1.9,
        Planet.MERCURY: 1.7,
    },
}

# ==================== REMEDY CONSTANTS ====================

class Gemstone(Enum):
    """Planetary gemstones"""
    RUBY = "Ruby"              # Sun
    PEARL = "Pearl"            # Moon
    RED_CORAL = "Red Coral"    # Mars
    EMERALD = "Emerald"        # Mercury
    YELLOW_SAPPHIRE = "Yellow Sapphire"  # Jupiter
    DIAMOND = "Diamond"        # Venus
    BLUE_SAPPHIRE = "Blue Sapphire"  # Saturn
    HESSONITE = "Hessonite"    # Rahu
    CATS_EYE = "Cat's Eye"     # Ketu

PLANET_GEMSTONES: Dict[Planet, Gemstone] = {
    Planet.SUN: Gemstone.RUBY,
    Planet.MOON: Gemstone.PEARL,
    Planet.MARS: Gemstone.RED_CORAL,
    Planet.MERCURY: Gemstone.EMERALD,
    Planet.JUPITER: Gemstone.YELLOW_SAPPHIRE,
    Planet.VENUS: Gemstone.DIAMOND,
    Planet.SATURN: Gemstone.BLUE_SAPPHIRE,
    Planet.RAHU: Gemstone.HESSONITE,
    Planet.KETU: Gemstone.CATS_EYE,
}

# Planetary mantras
PLANET_MANTRAS: Dict[Planet, str] = {
    Planet.SUN: "Om Hram Hreem Hraum Sah Suryaya Namaha",
    Planet.MOON: (
        "Om Shram Shreem Shraum Sah Chandramase Namaha (Vedic-dative paddhati) / "
        "Om Shram Shreem Shraum Sah Chandraya Namaha (Purohit Darpan paddhati)"
    ),
    Planet.MARS: (
        "Om Kram Kreem Kraum Sah Bhaumaya Namaha (Purohit Darpan / tantric triad) / "
        "Om Kling Kling Kling Sauh Mangalaya Namaha (kāma-bīja tantric variant)"
    ),
    Planet.MERCURY: "Om Bram Breem Broum Sah Budhaya Namaha",
    Planet.JUPITER: "Om Gram Greem Groum Sah Guruve Namaha",
    Planet.VENUS: "Om Dram Dreem Droum Sah Shukraya Namaha",
    Planet.SATURN: "Om Pram Preem Proum Sah Shanaishcharaya Namaha",
    Planet.RAHU: (
        "Om Bhram Bhreem Bhraum Sah Rahave Namaha (Purohit Darpan / tantric triad) / "
        "Om Raam Rahave Namaha (short compilation form)"
    ),
    Planet.KETU: (
        "Om Sram Sreem Sraum Sah Ketave Namaha (Purohit Darpan / tantric triad) / "
        "Om Kem Ketave Namaha (short compilation form)"
    ),
}

# Planetary deities
PLANET_DEITIES: Dict[Planet, str] = {
    Planet.SUN: "Surya (Lord Brahma)",
    Planet.MOON: "Chandra (Lord Shiva)",
    Planet.MARS: "Mangal (Lord Kartikeya)",
    Planet.MERCURY: "Budha (Lord Vishnu)",
    Planet.JUPITER: "Guru/Brihaspati (Devas Guru)",
    Planet.VENUS: "Shukra (Asuras Guru)",
    Planet.SATURN: "Shani (Lord Yama)",
    Planet.RAHU: "Rahu (Serpent head)",
    Planet.KETU: "Ketu (Serpent body)",
}

# ==================== TIME CONSTANTS ====================

# Ayanamsa values (Lahiri)
AYANAMSA_2000 = 23.856  # Approximate Lahiri ayanamsa for year 2000
AYANAMSA_RATE = 50.29  # Arc seconds per year

# Sidereal year in days
SIDEREAL_YEAR = 365.25636

# Tropical zodiac offset
TROPICAL_TO_SIDEREAL_OFFSET = 24.0  # Approximate degrees

# ==================== YOGA DETECTION CONSTANTS ====================

# Raja Yoga combinations
RAJA_YOGA_LORDS = [
    (1, 5), (1, 9), (4, 5), (4, 9), (5, 9),  # Kendra-Trikona lords
]

# Dhana Yoga combinations
DHANA_YOGA_LORDS = [
    (2, 11), (2, 9), (5, 9), (5, 11), (9, 11),
]

# Maha Purusha Yoga conditions
MAHA_PURUSHA_YOGA = {
    Planet.MARS: Rashi.ARIES,      # Ruchaka Yoga
    Planet.MERCURY: Rashi.GEMINI,  # Bhadra Yoga
    Planet.JUPITER: Rashi.CANCER,  # Hamsa Yoga
    Planet.VENUS: Rashi.TAURUS,    # Malavya Yoga
    Planet.SATURN: Rashi.AQUARIUS, # Shasha Yoga
}

# Chandrakala Yoga conditions (Moon in specific houses)
CHANDRAKALA_YOGA_HOUSES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]

# ==================== TRANSIT CONSTANTS ====================

# Transit house significations
TRANSIT_EFFECTS: Dict[Planet, Dict[int, str]] = {
    Planet.SATURN: {
        1: "Health issues, obstacles",
        2: "Financial gains, family disputes",
        3: "Courage, short travels",
        4: "Property gains, mother's health",
        5: "Obstacles in education, children",
        6: "Victory over enemies, health improvement",
        7: "Partnership issues, marriage delays",
        8: "Health risks, obstacles",
        9: "Spiritual growth, luck",
        10: "Career success, authority",
        11: "Income gains, fulfillment",
        12: "Expenses, foreign travel",
    },
    Planet.JUPITER: {
        1: "Health, wisdom, fortune",
        2: "Wealth, family happiness",
        3: "Courage, communication",
        4: "Property, vehicles",
        5: "Children, education",
        6: "Victory, health",
        7: "Marriage, partnership",
        8: "Obstacles, transformation",
        9: "Fortune, spiritual growth",
        10: "Career advancement",
        11: "Income, gains",
        12: "Expenses, spiritual pursuits",
    },
    Planet.RAHU: {
        1: "Confusion, foreign connections",
        2: "Unexpected gains, speech issues",
        3: "Communication, courage",
        4: "Property, mother",
        5: "Romance, education",
        6: "Victory, health",
        7: "Marriage, partnership",
        8: "Hidden matters, obstacles",
        9: "Foreign travel, spirituality",
        10: "Career, government",
        11: "Income, gains",
        12: "Expenses, losses",
    },
}

# ==================== YOGA DETECTION CONSTANTS ====================

# Yogas to detect
YOGA_DEFINITIONS = {
    "Gaja Kesari Yoga": {
        "description": "Jupiter in 1st, 4th, 7th, or 10th from Moon",
        "planets": [Planet.JUPITER],
        "houses": [1, 4, 7, 10],
    },
    "Budha Aditya Yoga": {
        "description": "Sun and Mercury conjunct",
        "planets": [Planet.SUN, Planet.MERCURY],
        "type": "conjunction",
    },
    "Chandra Mangala Yoga": {
        "description": "Moon and Mars conjunct or opposite",
        "planets": [Planet.MOON, Planet.MARS],
        "type": "conjunction",
    },
    "Amala Yoga": {
        "description": "Natural benefic in 10th from Lagna or Moon",
        "planets": [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON],
        "house": 10,
    },
    "Viparita Raja Yoga": {
        "description": "6th, 8th, or 12th lord in another trika house",
        "lords": [6, 8, 12],
        "houses": [6, 8, 12],
    },
}

# ==================== CUSPAL CONSTANTS ====================

# House cusps (for equal house system)
EQUAL_HOUSE_CUSPS = [i * 30 for i in range(12)]

# ==================== HINDI (DEVANAGARI) NAMES ====================

PLANET_HINDI: Dict[Planet, str] = {
    Planet.SUN: "Surya",
    Planet.MOON: "Chandra",
    Planet.MARS: "Mangala",
    Planet.MERCURY: "Budha",
    Planet.JUPITER: "Guru",
    Planet.VENUS: "Shukra",
    Planet.SATURN: "Shani",
    Planet.RAHU: "Rahu",
    Planet.KETU: "Ketu",
}

RASHI_HINDI: Dict[Rashi, str] = {
    Rashi.ARIES: "Mesha",
    Rashi.TAURUS: "Vrushabha",
    Rashi.GEMINI: "Mithuna",
    Rashi.CANCER: "Karkataka",
    Rashi.LEO: "Simha",
    Rashi.VIRGO: "Kanya",
    Rashi.LIBRA: "Tula",
    Rashi.SCORPIO: "Vrischika",
    Rashi.SAGITTARIUS: "Dhanussu",
    Rashi.CAPRICORN: "Makara",
    Rashi.AQUARIUS: "Kumbha",
    Rashi.PISCES: "Meena",
}

NAKSHATRA_HINDI: Dict[Nakshatra, str] = {
    Nakshatra.ASHWINI: "Ashwini",
    Nakshatra.BHARANI: "Bharani",
    Nakshatra.KRITTIKA: "Krittika",
    Nakshatra.ROHINI: "Rohini",
    Nakshatra.MRIGASHIRA: "Mrigashira",
    Nakshatra.ARDRA: "Ardra",
    Nakshatra.PUNARVASU: "Punarvasu",
    Nakshatra.PUSHYA: "Pushya",
    Nakshatra.ASHLESHA: "Ashlesha",
    Nakshatra.MAGHA: "Magha",
    Nakshatra.PURVA_PHALGUNI: "Purva Phalguni",
    Nakshatra.UTTARA_PHALGUNI: "Uttara Phalguni",
    Nakshatra.HASTA: "Hasta",
    Nakshatra.CHITRA: "Chitra",
    Nakshatra.SWATI: "Swati",
    Nakshatra.VISHAKHA: "Vishakha",
    Nakshatra.ANURADHA: "Anuradha",
    Nakshatra.JYESHTHA: "Jyeshtha",
    Nakshatra.MULA: "Mula",
    Nakshatra.PURVA_ASHADHA: "Purva Ashadha",
    Nakshatra.UTTARA_ASHADHA: "Uttara Ashadha",
    Nakshatra.SHRAVANA: "Shravana",
    Nakshatra.DHANISHTA: "Dhanishta",
    Nakshatra.SHATABHISHA: "Shatabhisha",
    Nakshatra.PURVA_BHADRAPADA: "Purva Bhadrapada",
    Nakshatra.UTTARA_BHADRAPADA: "Uttara Bhadrapada",
    Nakshatra.REVATI: "Revati",
}

# ==================== PLANET MEANINGS & NATURE ====================

PLANET_MEANINGS: Dict[Planet, Dict[str, str]] = {
    Planet.SUN: {
        "meaning": "Soul, authority, father, government, self-expression",
        "nature": "Malefic (natural)",
        "sanskrit": "Atma, Adhipati, Pitru",
    },
    Planet.MOON: {
        "meaning": "Mind, emotions, mother, public, nurturing",
        "nature": "Benefic (natural)",
        "sanskrit": "Manas, Bhavana, Matru",
    },
    Planet.MARS: {
        "meaning": "Energy, courage, siblings, property, conflicts",
        "nature": "Malefic (natural)",
        "sanskrit": "Oorja, Saahas, Bhratru",
    },
    Planet.MERCURY: {
        "meaning": "Intellect, communication, education, business",
        "nature": "Benefic (natural)",
        "sanskrit": "Buddhi, Vaani, Vidya",
    },
    Planet.JUPITER: {
        "meaning": "Wisdom, children, fortune, dharma, wealth",
        "nature": "Benefic (natural)",
        "sanskrit": "Jnana, Santana, Bhagya, Dharma",
    },
    Planet.VENUS: {
        "meaning": "Love, luxury, marriage, arts, beauty",
        "nature": "Benefic (natural)",
        "sanskrit": "Prema, Vilasa, Vivaha, Kala",
    },
    Planet.SATURN: {
        "meaning": "Discipline, delay, longevity, karma, austerity",
        "nature": "Malefic (natural)",
        "sanskrit": "Anushasan, Vilamb, Aayu, Karma",
    },
    Planet.RAHU: {
        "meaning": "Obsession, illusion, foreign matters, technology, ambition",
        "nature": "Malefic (natural)",
        "sanskrit": "Bhrama, Vidisha, Praudyogiki",
    },
    Planet.KETU: {
        "meaning": "Spirituality, detachment, past life karma, liberation",
        "nature": "Malefic (natural)",
        "sanskrit": "Adhyatmikata, Vairagya, Moksha",
    },
}

# ==================== DASHA MEANINGS & INTERPRETATIONS ====================

DASHA_MEANINGS: Dict[Planet, Dict[str, str]] = {
    Planet.KETU: {
        "meaning": "Spiritual awakening, detachment, confusion, liberation",
        "nature": "Mixed",
        "effects": "Sudden changes, spiritual growth, material losses possible",
        "reference": "BPHS Ch.36 - Ketu Mahadasha results",
    },
    Planet.VENUS: {
        "meaning": "Luxury, romance, comfort, artistic success",
        "nature": "Mostly Benefic",
        "effects": "Material gains, relationship happiness, vehicles, jewelry",
        "reference": "BPHS Ch.36 - Venus Mahadasha results",
    },
    Planet.SUN: {
        "meaning": "Authority, recognition, government favors, father's health",
        "nature": "Mixed",
        "effects": "Rise in position, government support, but ego conflicts",
        "reference": "BPHS Ch.36 - Sun Mahadasha results",
    },
    Planet.MOON: {
        "meaning": "Mental peace, public life, mother's health, travel",
        "nature": "Benefic",
        "effects": "Emotional fulfillment, public recognition, travel, mental peace",
        "reference": "BPHS Ch.36 - Moon Mahadasha results",
    },
    Planet.MARS: {
        "meaning": "Energy, courage, property, sibling relations",
        "nature": "Mixed",
        "effects": "Property gains, courage, but conflicts and accidents possible",
        "reference": "BPHS Ch.36 - Mars Mahadasha results",
    },
    Planet.RAHU: {
        "meaning": "Ambition, foreign lands, technology, obsession",
        "nature": "Mixed to Malefic",
        "effects": "Unexpected gains or losses, foreign travel, confusion",
        "reference": "BPHS Ch.36 - Rahu Mahadasha results",
    },
    Planet.JUPITER: {
        "meaning": "Wisdom, children, wealth, spiritual growth",
        "nature": "Mostly Benefic",
        "effects": "Knowledge, prosperity, children's welfare, religious inclination",
        "reference": "BPHS Ch.36 - Jupiter Mahadasha results",
    },
    Planet.SATURN: {
        "meaning": "Hard work, discipline, delays, karmic lessons",
        "nature": "Malefic",
        "effects": "Delays, obstacles, but eventual success through hard work",
        "reference": "BPHS Ch.36 - Saturn Mahadasha results",
    },
    Planet.MERCURY: {
        "meaning": "Communication, business, education, intelligence",
        "nature": "Benefic",
        "effects": "Business success, education, eloquence, financial gains",
        "reference": "BPHS Ch.36 - Mercury Mahadasha results",
    },
}

# ==================== PANCHANGA CONSTANTS (SPEC 8) ====================

# 27 Nitya Yogas (Panchanga Yogas), each spanning 13°20' of Sun+Moon.
# Standard 27 in order (Surya Siddhanta / classical Panchanga tradition).
PANCHANGA_YOGA_NAMES: List[str] = [
    "Vishkambha", "Priti", "Ayushmana", "Saubhagya", "Shobhana",
    "Atiganda", "Sukarma", "Dhriti", "Shula", "Ganda",
    "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma",
    "Indra", "Vaidhriti",
]

# 60 Karanas (half-Tithis), each spanning 6° of Moon-Sun separation.
# Sequence: Kimstughna (fixed, first half of Shukla Pratipada), then the 7
# movable Karanas (Bava..Vishti) repeated 8 times, then the 3 fixed Karanas
# Shakuni, Chatushpada, Naga (closing the Krishna paksha at Amavasya).
_KARANA_MOVABLE: List[str] = [
    "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti",
]
KARANA_NAMES: List[str] = (
    ["Kimstughna"] + _KARANA_MOVABLE * 8 + ["Shakuni", "Chatushpada", "Naga"]
)
# Fixed Karana positions (1-based) in the 60-Karana sequence.
KARANA_FIXED_INDICES = frozenset({1, 58, 59, 60})

# Vara (weekday) names, indexed by Python datetime.weekday() (Monday=0).
VARA_NAMES: List[str] = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
]

# ==================== END OF CONSTANTS ====================
