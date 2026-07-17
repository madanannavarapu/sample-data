"""
Vimshottari Dasha System
========================
Implements the 120-year Vimshottari Dasha cycle.
Based on Brihat Parashara Hora Shastra (BPHS).
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Nakshatra,
    PLANET_NAMES, NAKSHATRA_NAMES,
    DASHA_YEARS, TOTAL_DASHA_YEARS,
    NAKSHATRA_LORDS
)


@dataclass
class DashaPeriod:
    """Represents a single Dasha period"""
    planet: Planet
    start_date: datetime
    end_date: datetime
    years: float
    balance_years: float  # Remaining years from birth
    
    @property
    def duration_days(self) -> float:
        """Duration in days"""
        return (self.end_date - self.start_date).days
    
    @property
    def remaining_days(self) -> float:
        """Remaining days from current date"""
        now = datetime.now()
        if now < self.start_date:
            return self.duration_days
        elif now > self.end_date:
            return 0
        else:
            return (self.end_date - now).days


@dataclass
class AntardashaPeriod:
    """Represents an Antardasha (sub-period)"""
    mahadasha_lord: Planet
    antardasha_lord: Planet
    start_date: datetime
    end_date: datetime
    years: float
    
    @property
    def duration_days(self) -> float:
        """Duration in days"""
        return (self.end_date - self.start_date).days


@dataclass
class PratyantardashaPeriod:
    """Represents a Pratyantardasha (sub-sub-period)"""
    mahadasha_lord: Planet
    antardasha_lord: Planet
    pratyantardasha_lord: Planet
    start_date: datetime
    end_date: datetime
    years: float


class VimshottariDasha:
    """
    Vimshottari Dasha system calculator.
    
    The 120-year cycle is divided among 9 planets:
    - Ketu: 7 years
    - Venus: 20 years
    - Sun: 6 years
    - Moon: 10 years
    - Mars: 7 years
    - Rahu: 18 years
    - Jupiter: 16 years
    - Saturn: 19 years
    - Mercury: 17 years
    """
    
    def __init__(self):
        """Initialize the Dasha calculator"""
        self.dasha_order = [
            Planet.KETU, Planet.VENUS, Planet.SUN, Planet.MOON,
            Planet.MARS, Planet.RAHU, Planet.JUPITER, Planet.SATURN,
            Planet.MERCURY
        ]
    
    def get_dasha_lord(self, nakshatra: Nakshatra) -> Planet:
        """
        Get the Dasha lord for a given Nakshatra.
        
        Args:
            nakshatra: Moon's Nakshatra at birth
            
        Returns:
            Planet that rules the starting Dasha
        """
        return NAKSHATRA_LORDS[nakshatra]
    
    def get_balance_in_dasha(
        self, 
        moon_longitude: float, 
        nakshatra: Nakshatra
    ) -> float:
        """
        Calculate the balance of Dasha years at birth.
        
        Args:
            moon_longitude: Moon's sidereal longitude
            nakshatra: Moon's Nakshatra
            
        Returns:
            Remaining years of the first Dasha
        """
        # Each nakshatra spans 13°20' (13.3333...)
        nakshatra_span = 360 / 27
        
        # Position within nakshatra (0-13.333...)
        position_in_nakshatra = moon_longitude % nakshatra_span
        
        # Fraction completed
        fraction_completed = position_in_nakshatra / nakshatra_span
        
        # Total years for this planet's dasha
        dasha_lord = self.get_dasha_lord(nakshatra)
        total_years = DASHA_YEARS[dasha_lord]
        
        # Balance = total years * (1 - fraction completed)
        balance = total_years * (1 - fraction_completed)
        
        return balance
    
    def calculate_mahadashas(
        self,
        birth_datetime: datetime,
        moon_longitude: float,
        nakshatra: Nakshatra
    ) -> List[DashaPeriod]:
        """
        Calculate all Mahadashas from birth.
        
        Args:
            birth_datetime: Date and time of birth
            moon_longitude: Moon's sidereal longitude
            nakshatra: Moon's Nakshatra
            
        Returns:
            List of DashaPeriod objects
        """
        # Get starting dasha lord
        start_lord = self.get_dasha_lord(nakshatra)
        
        # Get balance at birth
        balance_years = self.get_balance_in_dasha(moon_longitude, nakshatra)
        
        # Find starting position in dasha order
        start_idx = self.dasha_order.index(start_lord)
        
        dashas = []
        current_date = birth_datetime
        remaining_balance = balance_years
        
        # First dasha (partial)
        first_dasha_end = current_date + timedelta(days=balance_years * 365.25)
        dashas.append(DashaPeriod(
            planet=start_lord,
            start_date=current_date,
            end_date=first_dasha_end,
            years=DASHA_YEARS[start_lord],
            balance_years=balance_years
        ))
        
        current_date = first_dasha_end
        
        # Remaining dashas
        for i in range(1, 9):
            planet_idx = (start_idx + i) % 9
            planet = self.dasha_order[planet_idx]
            years = DASHA_YEARS[planet]
            
            dasha_end = current_date + timedelta(days=years * 365.25)
            dashas.append(DashaPeriod(
                planet=planet,
                start_date=current_date,
                end_date=dasha_end,
                years=years,
                balance_years=years
            ))
            
            current_date = dasha_end
        
        return dashas
    
    def calculate_antardashas(
        self,
        mahadasha: DashaPeriod
    ) -> List[AntardashaPeriod]:
        """
        Calculate Antardashas within a Mahadasha.
        
        Args:
            mahadasha: The Mahadasha period
            
        Returns:
            List of AntardashaPeriod objects
        """
        antardashas = []
        current_date = mahadasha.start_date
        
        # Antardasha order starts from the Mahadasha lord
        start_idx = self.dasha_order.index(mahadasha.planet)
        
        total_days = mahadasha.duration_days
        
        for i in range(9):
            planet_idx = (start_idx + i) % 9
            planet = self.dasha_order[planet_idx]
            
            # Calculate duration proportionally
            # Duration = (Dasha lord years * Antardasha lord years) / Total years
            duration_years = (
                DASHA_YEARS[mahadasha.planet] * DASHA_YEARS[planet]
            ) / TOTAL_DASHA_YEARS
            
            duration_days = duration_years * 365.25
            antardasha_end = current_date + timedelta(days=duration_days)
            
            antardashas.append(AntardashaPeriod(
                mahadasha_lord=mahadasha.planet,
                antardasha_lord=planet,
                start_date=current_date,
                end_date=antardasha_end,
                years=duration_years
            ))
            
            current_date = antardasha_end
        
        return antardashas
    
    def calculate_pratyantardashas(
        self,
        antardasha: AntardashaPeriod
    ) -> List[PratyantardashaPeriod]:
        """
        Calculate Pratyantardashas within an Antardasha.
        
        Args:
            antardasha: The Antardasha period
            
        Returns:
            List of PratyantardashaPeriod objects
        """
        pratyantardashas = []
        current_date = antardasha.start_date
        
        # Pratyantardasha order starts from the Antardasha lord
        start_idx = self.dasha_order.index(antardasha.antardasha_lord)
        
        for i in range(9):
            planet_idx = (start_idx + i) % 9
            planet = self.dasha_order[planet_idx]
            
            # Calculate duration proportionally
            duration_years = (
                DASHA_YEARS[antardasha.mahadasha_lord] * 
                DASHA_YEARS[antardasha.antardasha_lord] * 
                DASHA_YEARS[planet]
            ) / (TOTAL_DASHA_YEARS * TOTAL_DASHA_YEARS)
            
            duration_days = duration_years * 365.25
            pratyantardasha_end = current_date + timedelta(days=duration_days)
            
            pratyantardashas.append(PratyantardashaPeriod(
                mahadasha_lord=antardasha.mahadasha_lord,
                antardasha_lord=antardasha.antardasha_lord,
                pratyantardasha_lord=planet,
                start_date=current_date,
                end_date=pratyantardasha_end,
                years=duration_years
            ))
            
            current_date = pratyantardasha_end
        
        return pratyantardashas
    
    def get_current_dasha(
        self,
        mahadashas: List[DashaPeriod],
        current_date: Optional[datetime] = None
    ) -> Optional[DashaPeriod]:
        """
        Get the current Mahadasha.
        
        Args:
            mahadashas: List of all Mahadashas
            current_date: Date to check (default: today)
            
        Returns:
            Current DashaPeriod or None
        """
        if current_date is None:
            current_date = datetime.now()
        
        for dasha in mahadashas:
            if dasha.start_date <= current_date <= dasha.end_date:
                return dasha
        
        return None
    
    def get_current_antardasha(
        self,
        mahadasha: DashaPeriod,
        current_date: Optional[datetime] = None
    ) -> Optional[AntardashaPeriod]:
        """
        Get the current Antardasha within a Mahadasha.
        
        Args:
            mahadasha: Current Mahadasha
            current_date: Date to check (default: today)
            
        Returns:
            Current AntardashaPeriod or None
        """
        if current_date is None:
            current_date = datetime.now()
        
        antardashas = self.calculate_antardashas(mahadasha)
        
        for antardasha in antardashas:
            if antardasha.start_date <= current_date <= antardasha.end_date:
                return antardasha
        
        return None
    
    def get_current_pratyantardasha(
        self,
        antardasha: AntardashaPeriod,
        current_date: Optional[datetime] = None
    ) -> Optional[PratyantardashaPeriod]:
        """
        Get the current Pratyantardasha within an Antardasha.
        
        Args:
            antardasha: Current Antardasha
            current_date: Date to check (default: today)
            
        Returns:
            Current PratyantardashaPeriod or None
        """
        if current_date is None:
            current_date = datetime.now()
        
        pratyantardashas = self.calculate_pratyantardashas(antardasha)
        
        for pratyantardasha in pratyantardashas:
            if (pratyantardasha.start_date <= current_date <= pratyantardasha.end_date):
                return pratyantardasha
        
        return None
    
    def format_dasha_periods(
        self,
        mahadashas: List[DashaPeriod],
        show_antardashas: bool = False
    ) -> str:
        """
        Format Dasha periods as readable text.
        
        Args:
            mahadashas: List of Mahadashas
            show_antardashas: Whether to show Antardashas
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append("=" * 60)
        lines.append("VIMSHOTTARI DASHA PERIODS")
        lines.append("=" * 60)
        
        for dasha in mahadashas:
            planet_name = PLANET_NAMES[dasha.planet][1]
            lines.append(
                f"\n{planet_name:10} Mahadasha: "
                f"{dasha.start_date.strftime('%Y-%m-%d')} to "
                f"{dasha.end_date.strftime('%Y-%m-%d')} "
                f"({dasha.years:.1f} years)"
            )
            
            if show_antardashas:
                antardashas = self.calculate_antardashas(dasha)
                for antardasha in antardashas:
                    ad_lord_name = PLANET_NAMES[antardasha.antardasha_lord][1]
                    lines.append(
                        f"  {ad_lord_name:10}: "
                        f"{antardasha.start_date.strftime('%Y-%m-%d')} to "
                        f"{antardasha.end_date.strftime('%Y-%m-%d')} "
                        f"({antardasha.years:.2f} years)"
                    )
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)
    
    def get_dasha_lordships(
        self,
        planet: Planet
    ) -> Dict[str, str]:
        """
        Get the nature of a planet's Dasha lordship.
        
        Args:
            planet: Planet
            
        Returns:
            Dictionary with lordship information
        """
        # Favorable dashas based on planet's natural nature
        favorable = {
            Planet.JUPITER: "Very Benefic",
            Planet.VENUS: "Benefic",
            Planet.MERCURY: "Benefic",
            Planet.MOON: "Benefic",
            Planet.SATURN: "Mixed (depends on placement)",
            Planet.MARS: "Mixed (depends on placement)",
            Planet.SUN: "Mixed (depends on placement)",
            Planet.RAHU: "Malefic (but can give material gains)",
            Planet.KETU: "Spiritual (can cause detachment)",
        }
        
        return {
            "planet": PLANET_NAMES[planet][1],
            "years": DASHA_YEARS[planet],
            "nature": favorable.get(planet, "Unknown"),
            "deity": self._get_dasha_deity(planet),
        }
    
    def _get_dasha_deity(self, planet: Planet) -> str:
        """Get the deity associated with a Dasha"""
        deities = {
            Planet.KETU: "Lord Ganesha (Remover of obstacles)",
            Planet.VENUS: "Goddess Lakshmi (Wealth & beauty)",
            Planet.SUN: "Lord Surya (Vitality & authority)",
            Planet.MOON: "Goddess Parvati (Mind & emotions)",
            Planet.MARS: "Lord Kartikeya (Energy & courage)",
            Planet.RAHU: "Serpent deity (Material desires)",
            Planet.JUPITER: "Guru Brihaspati (Wisdom & fortune)",
            Planet.SATURN: "Lord Yama (Justice & discipline)",
            Planet.MERCURY: "Lord Vishnu (Intelligence)",
        }
        return deities.get(planet, "Unknown")
