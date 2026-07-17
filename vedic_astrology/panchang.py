"""
Panchang Calculator
===================
Calculates the five limbs of the Hindu calendar:
- Tithi (Lunar Day)
- Nakshatra (Lunar Constellation)
- Yoga (Luni-Solar Day)
- Karana (Half Lunar Day)
- Vara (Day of Week)

Based on Vedanga Jyotisha and Surya Siddhanta principles.
"""

from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum


class Tithi(Enum):
    PRATIPADA = 1
    DWITIYA = 2
    TRITIYA = 3
    CHATURTHI = 4
    PANCHAMI = 5
    SHASHTHI = 6
    SAPTAMI = 7
    ASHTAMI = 8
    NAVAMI = 9
    DASHAMI = 10
    EKADASHI = 11
    DWADASHI = 12
    TRAYODASHI = 13
    CHATURDASHI = 14
    AMAVASYA = 15
    PRATIPADA_SHUKLA = 1
    DWITIYA_SHUKLA = 2
    TRITIYA_SHUKLA = 3
    CHATURTHI_SHUKLA = 4
    PANCHAMI_SHUKLA = 5
    SHASHTHI_SHUKLA = 6
    SAPTAMI_SHUKLA = 7
    ASHTAMI_SHUKLA = 8
    NAVAMI_SHUKLA = 9
    DASHAMI_SHUKLA = 10
    EKADASHI_SHUKLA = 11
    DWADASHI_SHUKLA = 12
    TRAYODASHI_SHUKLA = 13
    CHATURDASHI_SHUKLA = 14
    PURNIMA = 15


class YogaType(Enum):
    VISHTI = "Vishti"
    SHUBHA = "Shubha"
    AMRITA = "Amrita"
    DHRUVA = "Dhruva"
    SHOOLA = "Shoola"
    GANDA = "Ganda"
    VYAGHATA = "Vyaghata"
    HARSHANA = "Harshana"
    VAJRA = "Vajra"
    SIDDHI = "Siddhi"
    VyATIPATA = "Vyatipata"
    VARIGALA = "Varigala"


class Karana(Enum):
    KIMSTUGHNA = "Kimstughna"
    SHAKUNI = "Shakuni"
    CHATUSHPADA = "Chatushpada"
    NAGAVINSHATI = "Nagavinsoni"
    BAVA = "Bava"
    BALAVA = "Balava"
    KAULAVA = "Kaulava"
    TAITILA = "Taitila"
    GARAJA = "Garaja"
    VANIJKA = "Vanijka"
    VISHTI = "Vishti"


@dataclass
class PanchangData:
    date: datetime
    tithi_name: str
    tithi_number: int
    tithi_phase: str  # Shukla or Krishna
    nakshatra: str
    nakshatra_pada: int
    yoga: str
    yoga_type: str
    karana: str
    vara: str
    sunrise_time: str
    sunset_time: str
    moonrise_time: str
    moonset_time: str
    notes: list


class PanchangCalculator:
    """
    Simplified Panchang calculator using astronomical algorithms.
    Uses mean lunar calculations for tithi/nakshatra estimation.
    """

    def calculate(self, date: datetime, latitude: float = 28.6139, longitude: float = 77.2090) -> PanchangData:
        """Calculate Panchang for given date and location."""

        # Calculate sunrise/sunset approximately
        sunrise_hour = 6 + (1 - abs(latitude) / 90) * 1.5
        sunset_hour = 18 - (1 - abs(latitude) / 90) * 1.5

        # Adjust for longitude
        time_offset = (longitude - 82.5) / 15  # IST reference
        sunrise_hour += time_offset
        sunset_hour += time_offset

        sunrise_time = f"{int(sunrise_hour):02d}:{int((sunrise_hour % 1) * 60):02d}"
        sunset_time = f"{int(sunset_hour):02d}:{int((sunset_hour % 1) * 60):02d}"

        # Moonrise/Moonset (approximate)
        moonrise_hour = sunrise_hour + 1.5
        moonset_hour = sunset_hour + 1.5
        moonrise_time = f"{int(moonrise_hour % 24):02d}:{int((moonrise_hour % 1) * 60):02d}"
        moonset_time = f"{int(moonset_hour % 24):02d}:{int((moonset_hour % 1) * 60):02d}"

        # Calculate Tithi based on lunar phase
        day_of_year = date.timetuple().tm_yday
        lunar_cycle = 29.53058770576
        lunar_age = (day_of_year % lunar_cycle) / lunar_cycle

        if lunar_age < 0.5:
            tithi_phase = "Shukla"
            tithi_number = min(15, int(lunar_age * 30) + 1)
        else:
            tithi_phase = "Krishna"
            tithi_number = min(15, int((lunar_age - 0.5) * 30) + 1)

        tithi_names = {
            1: "Pratipada", 2: "Dwitiya", 3: "Tritiya", 4: "Chaturthi",
            5: "Panchami", 6: "Shashthi", 7: "Saptami", 8: "Ashtami",
            9: "Navami", 10: "Dashami", 11: "Ekadashi", 12: "Dwadashi",
            13: "Trayodashi", 14: "Chaturdashi", 15: "Purnima" if tithi_phase == "Shukla" else "Amavasya"
        }
        tithi_name = f"{tithi_names.get(tithi_number, 'Pratipada')} ({tithi_phase})"

        # Nakshatra (27 nakshatras, ~13.33 days each)
        nakshatra_cycle = 27
        nakshatra_index = int((day_of_year % nakshatra_cycle) / (nakshatra_cycle / 27))
        nakshatra_names = [
            "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira",
            "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
            "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati",
            "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
            "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
            "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
        ]
        nakshatra_name = nakshatra_names[nakshatra_index % 27]
        nakshatra_pada = ((day_of_year % 4) + 1)

        # Yoga (based on Sun-Moon longitudinal distance)
        sun_long = (day_of_year * 0.9856) % 360
        moon_long = (day_of_year * 13.176) % 360
        yoga_angle = (sun_long + moon_long) % 360
        yoga_index = int(yoga_angle / (360 / 27))

        yoga_names = [
            "Vishkumbha", "Priti", "Ayushman", "Saubhagya", "Shobhana",
            "Atiganda", "Sukarman", "Dhriti", "Shula", "Ganda",
            "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
            "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva",
            "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma",
            "Indra", "Vaidhriti"
        ]
        yoga_name = yoga_names[yoga_index % 27]
        yoga_type = "Shubha" if yoga_name in ["Priti", "Ayushman", "Saubhagya", "Dhriti", "Dhruva", "Siddhi", "Siddha", "Sadhya", "Shubha"] else "Ashubha" if yoga_name in ["Shula", "Ganda", "Vyaghata", "Vajra", "Vyatipata"] else "Madhyama"

        # Karana (half of tithi)
        karana_names = [
            "Shakuni", "Chatushpada", "Nagavinsoni", "Kimstughna",
            "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanijka", "Vishti"
        ]
        karana_index = int((lunar_age * 60) % 11)
        karana_name = karana_names[karana_index]

        # Vara (day of week)
        weekdays = ["Sunday (Ravi Var)", "Monday (Soma Var)", "Tuesday (Mangala Var)",
                    "Wednesday (Budha Var)", "Thursday (Guru Var)", "Friday (Shukra Var)",
                    "Saturday (Shani Var)"]
        vara = weekdays[date.weekday()]

        # Notes
        notes = []
        if yoga_type == "Ashubha":
            notes.append(f"Yoga {yoga_name} is Ashubha (inauspicious) - avoid new beginnings")
        if karana_name == "Vishti":
            notes.append("Karana Vishti (Bhadra) is inauspicious - avoid important work")
        if tithi_number in [8, 14, 30]:
            notes.append(f"Tithi {tithi_name} is considered Chaturthi/Ashtami/Chaturdashi - exercise caution")
        if "Shani" in vara:
            notes.append("Saturday (Shani Var) - good for Saturn-related remedies")
        if "Guru" in vara:
            notes.append("Thursday (Guru Var) - auspicious for Jupiter-related activities")

        return PanchangData(
            date=date,
            tithi_name=tithi_name,
            tithi_number=tithi_number,
            tithi_phase=tithi_phase,
            nakshatra=nakshatra_name,
            nakshatra_pada=nakshatra_pada,
            yoga=yoga_name,
            yoga_type=yoga_type,
            karana=karana_name,
            vara=vara,
            sunrise_time=sunrise_time,
            sunset_time=sunset_time,
            moonrise_time=moonrise_time,
            moonset_time=moonset_time,
            notes=notes,
        )
