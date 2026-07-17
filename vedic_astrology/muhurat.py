"""
Muhurat (Auspicious Timing) System
===================================
Calculates auspicious timings for various events based on classical texts
and Panchang principles including Tithi, Nakshatra, Yoga, Karana, Vara,
and inauspicious periods such as Rahu Kala, Yamaghanda, and Gulika.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House, Nakshatra,
    PLANET_NAMES, RASHI_NAMES, NAKSHATRA_NAMES,
    TITHI_NAMES
)


@dataclass
class MuhuratWindow:
    """Auspicious time window with timing and quality details."""
    start_time: datetime
    end_time: datetime
    muhurat_type: str
    quality: str
    ruling_planet: Planet
    nakshatra: Optional[Nakshatra] = None
    tithi: Optional[str] = None
    notes: List[str] = field(default_factory=list)


@dataclass
class AuspiciousDate:
    """Auspicious date recommendation with scoring and analysis."""
    date: datetime
    score: float
    factors: Dict[str, str]
    muhurat_windows: List[MuhuratWindow]
    overall_quality: str
    notes: List[str]


class MuhuratCalculator:
    """Calculates auspicious timings (Muhurat) for various events.

    Based on:
    - Tithi (lunar day)
    - Nakshatra (lunar mansion)
    - Yoga (luni-solar combination)
    - Karana (half tithi)
    - Vara (day of week)
    - Rahu Kala, Yamaghanda, Gulika
    """

    def __init__(self):
        """Initialize the Muhurat calculator with timing tables and lists."""
        # Inauspicious periods (start offsets from sunrise in hours, minutes)
        self.rahu_kala: Dict[int, Tuple[int, int]] = {
            0: (15, 30),
            1: (7, 30),
            2: (13, 30),
            3: (10, 30),
            4: (16, 30),
            5: (12, 0),
            6: (9, 0),
        }

        self.yamaghanda: Dict[int, Tuple[int, int]] = {
            0: (12, 0),
            1: (10, 30),
            2: (9, 0),
            3: (7, 30),
            4: (15, 0),
            5: (13, 30),
            6: (16, 30),
        }

        self.gulika: Dict[int, Tuple[int, int]] = {
            0: (16, 30),
            1: (15, 0),
            2: (13, 30),
            3: (12, 0),
            4: (10, 30),
            5: (9, 0),
            6: (7, 30),
        }

        # Auspicious Nakshatras for different events
        self.auspicious_nakshatras: Dict[str, List[Nakshatra]] = {
            "marriage": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SWATI,
                Nakshatra.ANURADHA, Nakshatra.SHRAVANA, Nakshatra.REVATI,
            ],
            "housewarming": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SWATI,
                Nakshatra.ANURADHA, Nakshatra.SHRAVANA, Nakshatra.DHANISHTA,
                Nakshatra.REVATI,
            ],
            "travel": [
                Nakshatra.ASHWINI, Nakshatra.BHARANI, Nakshatra.ROHINI,
                Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU, Nakshatra.HASTA,
                Nakshatra.SWATI, Nakshatra.ANURADHA, Nakshatra.SHRAVANA,
                Nakshatra.REVATI,
            ],
            "business": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SWATI,
                Nakshatra.ANURADHA, Nakshatra.SHRAVANA, Nakshatra.DHANISHTA,
            ],
            "education": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SHRAVANA,
                Nakshatra.DHANISHTA, Nakshatra.REVATI,
            ],
            "vehicle": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SWATI,
                Nakshatra.ANURADHA, Nakshatra.SHRAVANA, Nakshatra.REVATI,
            ],
            "property": [
                Nakshatra.ROHINI, Nakshatra.MRIGASHIRA, Nakshatra.PUNARVASU,
                Nakshatra.PUSHYA, Nakshatra.HASTA, Nakshatra.SWATI,
                Nakshatra.ANURADHA, Nakshatra.SHRAVANA, Nakshatra.DHANISHTA,
            ],
        }

        # Inauspicious Nakshatras (generally avoided for new beginnings)
        self.inauspicious_nakshatras: List[Nakshatra] = [
            Nakshatra.ARDRA, Nakshatra.ASHLESHA, Nakshatra.JYESHTHA,
            Nakshatra.MULA, Nakshatra.PURVA_ASHADHA, Nakshatra.PURVA_BHADRAPADA,
        ]

        # Inauspicious Tithis (1-indexed, 1-30)
        self.inauspicious_tithis: List[int] = [4, 6, 8, 9, 12, 14, 30]

        # Auspicious Varas (day of week, 0=Monday through 6=Sunday)
        self.auspicious_varas: Dict[str, List[int]] = {
            "marriage": [1, 2, 3, 5],
            "housewarming": [1, 2, 3, 4, 5],
            "travel": [1, 3, 4, 5],
            "business": [1, 2, 3, 4, 5],
            "education": [1, 3, 4, 5],
            "vehicle": [1, 2, 3, 4, 5],
            "property": [1, 2, 3, 4, 5],
        }

    def get_rahu_kala(
        self, date: datetime, sunrise_hour: float = 6.0
    ) -> Tuple[datetime, datetime]:
        """Get Rahu Kala for a given date.

        Args:
            date: Date to calculate for.
            sunrise_hour: Sunrise time in decimal hours (default 6.0).

        Returns:
            Tuple of (start_time, end_time) for Rahu Kala.
        """
        day_of_week = date.weekday()
        start_hour, start_minute = self.rahu_kala[day_of_week]

        start_time = date.replace(
            hour=int(sunrise_hour) + start_hour,
            minute=start_minute,
            second=0,
        )
        end_time = start_time + timedelta(hours=1, minutes=30)

        return start_time, end_time

    def get_yamaghanda(
        self, date: datetime, sunrise_hour: float = 6.0
    ) -> Tuple[datetime, datetime]:
        """Get Yamaghanda Kala for a given date.

        Args:
            date: Date to calculate for.
            sunrise_hour: Sunrise time in decimal hours (default 6.0).

        Returns:
            Tuple of (start_time, end_time) for Yamaghanda Kala.
        """
        day_of_week = date.weekday()
        start_hour, start_minute = self.yamaghanda[day_of_week]

        start_time = date.replace(
            hour=int(sunrise_hour) + start_hour,
            minute=start_minute,
            second=0,
        )
        end_time = start_time + timedelta(hours=1, minutes=30)

        return start_time, end_time

    def get_gulika(
        self, date: datetime, sunrise_hour: float = 6.0
    ) -> Tuple[datetime, datetime]:
        """Get Gulika Kala for a given date.

        Args:
            date: Date to calculate for.
            sunrise_hour: Sunrise time in decimal hours (default 6.0).

        Returns:
            Tuple of (start_time, end_time) for Gulika Kala.
        """
        day_of_week = date.weekday()
        start_hour, start_minute = self.gulika[day_of_week]

        start_time = date.replace(
            hour=int(sunrise_hour) + start_hour,
            minute=start_minute,
            second=0,
        )
        end_time = start_time + timedelta(hours=1, minutes=30)

        return start_time, end_time

    def check_auspiciousness(
        self,
        date: datetime,
        event_type: str,
        nakshatra: Optional[Nakshatra] = None,
        tithi: Optional[int] = None,
    ) -> AuspiciousDate:
        """Check if a date is auspicious for a specific event.

        Args:
            date: Date to check.
            event_type: Type of event (e.g. marriage, travel).
            nakshatra: Current Nakshatra if known.
            tithi: Current Tithi number (1-30) if known.

        Returns:
            AuspiciousDate object with score and recommendations.
        """
        score = 50
        factors: Dict[str, str] = {}
        notes: List[str] = []

        # Check Vara (day of week)
        day_of_week = date.weekday()
        auspicious_days = self.auspicious_varas.get(event_type, [1, 2, 3, 4, 5])

        day_names = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        if day_of_week in auspicious_days:
            score += 10
            factors["vara"] = "Favorable"
        else:
            score -= 15
            factors["vara"] = "Unfavorable"
            notes.append(
                day_names[day_of_week] + " is generally avoided for " + event_type
            )

        # Check Nakshatra
        if nakshatra is not None:
            auspicious_naks = self.auspicious_nakshatras.get(event_type, [])
            nak_name = NAKSHATRA_NAMES.get(nakshatra, str(nakshatra))
            if nakshatra in auspicious_naks:
                score += 15
                factors["nakshatra"] = "Favorable (" + nak_name + ")"
            elif nakshatra in self.inauspicious_nakshatras:
                score -= 20
                factors["nakshatra"] = "Inauspicious (" + nak_name + ")"
                notes.append(nak_name + " is inauspicious for " + event_type)
            else:
                factors["nakshatra"] = "Neutral (" + nak_name + ")"

        # Check Tithi
        if tithi is not None:
            tithi_name = TITHI_NAMES.get(tithi, "Unknown")
            auspicious_tithis_list = [2, 3, 5, 7, 10, 11, 13]
            if tithi in auspicious_tithis_list:
                score += 10
                factors["tithi"] = "Favorable (" + tithi_name + ")"
            elif tithi in self.inauspicious_tithis:
                score -= 15
                factors["tithi"] = "Inauspicious (" + tithi_name + ")"
                notes.append("Tithi " + tithi_name + " is avoided for " + event_type)
            else:
                factors["tithi"] = "Neutral (" + tithi_name + ")"

        # Include inauspicious period times as informational factors
        rahu_start, rahu_end = self.get_rahu_kala(date)
        factors["rahu_kala"] = (
            rahu_start.strftime("%H:%M") + " - " + rahu_end.strftime("%H:%M")
        )

        yama_start, yama_end = self.get_yamaghanda(date)
        factors["yamaghanda"] = (
            yama_start.strftime("%H:%M") + " - " + yama_end.strftime("%H:%M")
        )

        gulika_start, gulika_end = self.get_gulika(date)
        factors["gulika_kala"] = (
            gulika_start.strftime("%H:%M") + " - " + gulika_end.strftime("%H:%M")
        )

        # Calculate muhurat windows
        muhurat_windows = self.calculate_muhurat_windows(date, event_type)

        # Determine overall quality
        if score >= 80:
            quality = "Excellent"
        elif score >= 60:
            quality = "Good"
        elif score >= 40:
            quality = "Average"
        else:
            quality = "Avoid"

        return AuspiciousDate(
            date=date,
            score=score,
            factors=factors,
            muhurat_windows=muhurat_windows,
            overall_quality=quality,
            notes=notes,
        )

    def calculate_muhurat_windows(
        self, date: datetime, event_type: str
    ) -> List[MuhuratWindow]:
        """Calculate auspicious time windows for a given date.

        Args:
            date: Date to calculate for.
            event_type: Type of event.

        Returns:
            List of MuhuratWindow objects representing auspicious periods.
        """
        windows: List[MuhuratWindow] = []

        # Get inauspicious periods
        rahu_start, rahu_end = self.get_rahu_kala(date)
        yama_start, yama_end = self.get_yamaghanda(date)
        gulika_start, gulika_end = self.get_gulika(date)

        # Define day boundaries
        sunrise = date.replace(hour=6, minute=0, second=0)
        sunset = date.replace(hour=18, minute=0, second=0)

        # Divide the day into hourly periods and evaluate each
        current_time = sunrise
        while current_time < sunset:
            period_end = current_time + timedelta(hours=1)

            is_inauspicious = False

            if current_time < rahu_end and period_end > rahu_start:
                is_inauspicious = True
            if current_time < yama_end and period_end > yama_start:
                is_inauspicious = True
            if current_time < gulika_end and period_end > gulika_start:
                is_inauspicious = True

            if not is_inauspicious:
                hour = current_time.hour
                if 6 <= hour < 10:
                    quality = "Excellent"
                    ruling = Planet.JUPITER
                elif 10 <= hour < 14:
                    quality = "Good"
                    ruling = Planet.SUN
                elif 14 <= hour < 17:
                    quality = "Average"
                    ruling = Planet.VENUS
                else:
                    quality = "Good"
                    ruling = Planet.MOON

                planet_name = PLANET_NAMES.get(ruling, ("", "Unknown"))[1]
                windows.append(MuhuratWindow(
                    start_time=current_time,
                    end_time=period_end,
                    muhurat_type=event_type.title() + " Muhurat",
                    quality=quality,
                    ruling_planet=ruling,
                    notes=["Ruling planet: " + planet_name],
                ))

            current_time = period_end

        return windows

    def find_auspicious_dates(
        self,
        start_date: datetime,
        days_to_check: int,
        event_type: str,
        lat: float = 28.6139,
        lon: float = 77.2090,
    ) -> List[AuspiciousDate]:
        """Find auspicious dates within a range.

        Args:
            start_date: Starting date.
            days_to_check: Number of days to check.
            event_type: Type of event.
            lat: Observer latitude.
            lon: Observer longitude.

        Returns:
            List of AuspiciousDate objects sorted by score descending.
        """
        from .calculations import PlanetaryCalculator

        calculator = PlanetaryCalculator()
        auspicious_dates: List[AuspiciousDate] = []

        for day_offset in range(days_to_check):
            check_date = start_date + timedelta(days=day_offset)

            # Skip Saturdays and Sundays for important events
            if event_type in ["marriage", "housewarming", "business"]:
                if check_date.weekday() in [5, 6]:
                    continue

            # Calculate Nakshatra for this date
            nakshatra: Optional[Nakshatra] = None
            tithi: Optional[int] = None
            try:
                positions = calculator.calculate_all_planets(
                    check_date, lat, lon
                )
                moon_pos = positions.get(Planet.MOON)
                sun_pos = positions.get(Planet.SUN)
                if moon_pos is not None:
                    nakshatra = moon_pos.nakshatra
                if moon_pos is not None and sun_pos is not None:
                    tithi = self._calculate_tithi(
                        moon_pos.longitude, sun_pos.longitude
                    )
            except Exception:
                pass

            # Check auspiciousness
            auspicious_date = self.check_auspiciousness(
                check_date, event_type, nakshatra, tithi
            )

            if auspicious_date.score >= 50:
                auspicious_dates.append(auspicious_date)

        auspicious_dates.sort(key=lambda x: x.score, reverse=True)

        return auspicious_dates

    def _calculate_tithi(self, moon_long: float, sun_long: float) -> int:
        """Calculate Tithi from Moon and Sun longitudes.

        Args:
            moon_long: Moon longitude in degrees.
            sun_long: Sun longitude in degrees.

        Returns:
            Tithi number (1-30).
        """
        diff = (moon_long - sun_long) % 360
        tithi = int(diff / 12) + 1
        if tithi > 30:
            tithi = 30
        return tithi

    def get_best_muhurat(
        self,
        date: datetime,
        event_type: str,
        lat: float = 28.6139,
        lon: float = 77.2090,
    ) -> Optional[MuhuratWindow]:
        """Get the best Muhurat window for a specific date and event.

        Args:
            date: Date to check.
            event_type: Type of event.
            lat: Observer latitude.
            lon: Observer longitude.

        Returns:
            Best MuhuratWindow or None if no windows found.
        """
        windows = self.calculate_muhurat_windows(date, event_type)

        if not windows:
            return None

        excellent = [w for w in windows if w.quality == "Excellent"]
        if excellent:
            return excellent[0]

        good = [w for w in windows if w.quality == "Good"]
        if good:
            return good[0]

        return windows[0]

    def format_muhurat_report(
        self, auspicious_dates: List[AuspiciousDate], event_type: str
    ) -> str:
        """Format a Muhurat report for a list of auspicious dates.

        Args:
            auspicious_dates: List of AuspiciousDate objects.
            event_type: Type of event.

        Returns:
            Formatted report string.
        """
        lines: List[str] = []
        sep = "=" * 70
        lines.append(sep)
        lines.append("AUSPICIOUS DATES FOR " + event_type.upper())
        lines.append(sep)

        if not auspicious_dates:
            lines.append("")
            lines.append("No auspicious dates found in the specified range.")
        else:
            lines.append("")
            lines.append(
                "Found " + str(len(auspicious_dates)) + " auspicious dates:"
            )
            lines.append("")

            for i, date_info in enumerate(auspicious_dates[:10], 1):
                lines.append(sep)
                lines.append(
                    str(i) + " - "
                    + date_info.date.strftime("%A, %d %B %Y")
                )
                lines.append(
                    "Score: "
                    + str(date_info.score)
                    + "/100 ("
                    + date_info.overall_quality
                    + ")"
                )
                lines.append(sep)

                lines.append("")
                lines.append("Factors:")
                for factor, value in date_info.factors.items():
                    lines.append("  " + factor.title() + ": " + value)

                if date_info.muhurat_windows:
                    lines.append("")
                    lines.append("Auspicious Windows:")
                    for window in date_info.muhurat_windows[:3]:
                        planet_name = PLANET_NAMES.get(
                            window.ruling_planet, ("", "Unknown")
                        )[1]
                        lines.append(
                            "  "
                            + window.start_time.strftime("%H:%M")
                            + " - "
                            + window.end_time.strftime("%H:%M")
                            + " ("
                            + window.quality
                            + ", Ruling: "
                            + planet_name
                            + ")"
                        )

                if date_info.notes:
                    lines.append("")
                    lines.append("Notes:")
                    for note in date_info.notes:
                        lines.append("  - " + note)

        lines.append("")
        lines.append(sep)

        return "\n".join(lines)

    def format_muhurat_guide(self) -> str:
        """Format a general Muhurat guide with tips and references.

        Returns:
            Formatted guide string.
        """
        lines: List[str] = []
        sep = "=" * 70
        dash = "-" * 40

        lines.append(sep)
        lines.append("MUHURAT (AUSPICIOUS TIMING) GUIDE")
        lines.append(sep)

        lines.append("")
        lines.append("INAUSPICIOUS PERIODS TO AVOID:")
        lines.append(dash)
        lines.append("1. Rahu Kala: Period ruled by Rahu (varies by day)")
        lines.append("2. Yamaghanda Kala: Period ruled by Yama")
        lines.append("3. Gulika Kala: Period ruled by Saturn")

        lines.append("")
        lines.append("AUSPICIOUS NAKSHATRAS FOR KEY EVENTS:")
        lines.append(dash)

        for event, naks in self.auspicious_nakshatras.items():
            nak_names = [NAKSHATRA_NAMES[n] for n in naks]
            lines.append("")
            lines.append(event.title() + ":")
            lines.append("  " + ", ".join(nak_names))

        lines.append("")
        lines.append("INAUSPICIOUS NAKSHATRAS:")
        lines.append(dash)
        inausp_names = [NAKSHATRA_NAMES[n] for n in self.inauspicious_nakshatras]
        lines.append("  " + ", ".join(inausp_names))

        lines.append("")
        lines.append("AUSPICIOUS TITHIS:")
        lines.append(dash)
        lines.append("Shukla Paksha (Waxing Moon): 2, 3, 5, 7, 10, 11, 13")
        lines.append("Avoid: 4, 6, 8, 9, 12, 14, Amavasya")

        lines.append("")
        lines.append("GENERAL TIPS:")
        lines.append(dash)
        lines.append("1. Avoid starting new work during Rahu Kala")
        lines.append("2. Jupiter period is generally auspicious")
        lines.append("3. Monday, Wednesday, Thursday, Friday are generally good")
        lines.append("4. Avoid Saturday and Sunday for important events")
        lines.append("5. Shukla Paksha (waxing Moon) is preferred")

        lines.append("")
        lines.append(sep)

        return "\n".join(lines)
