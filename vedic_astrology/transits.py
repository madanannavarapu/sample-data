"""
Transit Predictions System
==========================
Calculates and predicts planetary transits and their effects.
Based on BPHS and classical transit astrology.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House,
    PLANET_NAMES, RASHI_NAMES,
    TRANSIT_EFFECTS, HOUSE_SIGNIFICATIONS,
    SIGN_LORDS
)
from .calculations import PlanetaryCalculator, PlanetPosition


@dataclass
class TransitData:
    """Data for a planetary transit"""
    planet: Planet
    from_sign: Rashi
    to_sign: Rashi
    transit_date: datetime
    duration_days: int
    is_retrograde: bool
    effects: Dict[int, str]


@dataclass
class CurrentTransits:
    """Current planetary transits"""
    date: datetime
    positions: Dict[Planet, PlanetPosition]
    active_transits: List[TransitData]
    transit_effects: Dict[Planet, str]


class TransitPredictor:
    """
    Predicts planetary transits and their effects.
    
    Based on BPHS transit principles:
    - Saturn's transit is most significant (Sade Sati, Ashtama Shani)
    - Jupiter's transit brings fortune
    - Rahu/Ketu transits cause confusion and transformation
    """
    
    def __init__(self, ayanamsa: str = "lahiri"):
        """
        Initialize the transit predictor.
        
        Args:
            ayanamsa: Ayanamsa type
        """
        self.calculator = PlanetaryCalculator(ayanamsa)
        self.transit_effects = TRANSIT_EFFECTS
    
    def get_current_transits(
        self,
        current_date: Optional[datetime] = None,
        latitude: float = 28.6139,  # Default: Delhi
        longitude: float = 77.2090
    ) -> CurrentTransits:
        """
        Get current planetary transits.
        
        Args:
            current_date: Current date/time (default: now)
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            CurrentTransits object
        """
        if current_date is None:
            current_date = datetime.now()
        
        # Calculate current positions
        positions = self.calculator.calculate_all_planets(
            current_date, latitude, longitude
        )
        
        # Get transit effects
        transit_effects = self._get_transit_effects(positions)
        
        return CurrentTransits(
            date=current_date,
            positions=positions,
            active_transits=[],
            transit_effects=transit_effects
        )
    
    def _get_transit_effects(
        self, 
        positions: Dict[Planet, PlanetPosition]
    ) -> Dict[Planet, str]:
        """
        Get effects of current transits.
        
        Args:
            positions: Current planet positions
            
        Returns:
            Dictionary of planet effects
        """
        effects = {}
        
        for planet, pos in positions.items():
            if pos.house:
                house_num = pos.house.value
                planet_effects = self.transit_effects.get(planet, {})
                effect = planet_effects.get(house_num, "")
                if effect:
                    effects[planet] = effect
        
        return effects
    
    def predict_sade_sati(
        self,
        moon_sign: Rashi,
        saturn_sign: Rashi,
        saturn_retrograde: bool = False
    ) -> Dict[str, any]:
        """
        Predict Sade Sati (7.5 years of Saturn over Moon).
        
        Args:
            moon_sign: Moon's sign
            saturn_sign: Saturn's current sign
            saturn_retrograde: Whether Saturn is retrograde
            
        Returns:
            Dictionary with Sade Sati information
        """
        moon_idx = moon_sign.value
        saturn_idx = saturn_sign.value
        
        # Calculate relative position
        relative_pos = (saturn_idx - moon_idx) % 12
        
        # Sade Sati phases:
        # 12th from Moon: Rising phase (1.5 years)
        # Moon sign: Peak phase (2.5 years)
        # 2nd from Moon: Setting phase (1.5 years)
        
        if relative_pos == 11:  # 12th from Moon
            phase = "Rising Phase"
            description = "Saturn approaching Moon sign"
            duration = 1.5
            effects = [
                "Financial challenges",
                "Health issues",
                "Travel and relocation",
                "Spiritual growth"
            ]
        elif relative_pos == 0:  # Same as Moon
            phase = "Peak Phase"
            description = "Saturn transiting Moon sign"
            duration = 2.5
            effects = [
                "Major life changes",
                "Emotional challenges",
                "Career transformation",
                "Health concerns"
            ]
        elif relative_pos == 1:  # 2nd from Moon
            phase = "Setting Phase"
            description = "Saturn leaving Moon sign"
            duration = 1.5
            effects = [
                "Recovery phase",
                "Financial stabilization",
                "Relationship issues",
                "Gradual improvement"
            ]
        else:
            phase = "Not in Sade Sati"
            description = "Saturn not transiting Moon sign area"
            duration = 0
            effects = []
        
        if saturn_retrograde and phase != "Not in Sade Sati":
            effects.append("Retrograde Saturn intensifies effects")
        
        return {
            "phase": phase,
            "description": description,
            "duration_years": duration,
            "effects": effects,
            "moon_sign": RASHI_NAMES[moon_sign][1],
            "saturn_sign": RASHI_NAMES[saturn_sign][1],
        }
    
    def predict_ashtama_shani(
        self,
        lagna_sign: Rashi,
        saturn_sign: Rashi
    ) -> Dict[str, any]:
        """
        Predict Ashtama Shani (Saturn in 8th from Lagna).
        
        Args:
            lagna_sign: Ascendant sign
            saturn_sign: Saturn's current sign
            
        Returns:
            Dictionary with Ashtama Shani information
        """
        lagna_idx = lagna_sign.value
        saturn_idx = saturn_sign.value
        
        relative_pos = (saturn_idx - lagna_idx) % 12
        
        if relative_pos == 7:  # 8th from Lagna
            return {
                "active": True,
                "phase": "Ashtama Shani",
                "description": "Saturn transiting 8th house from Lagna",
                "effects": [
                    "Health challenges",
                    "Unexpected obstacles",
                    "Financial difficulties",
                    "Transformation period"
                ],
                "remedies": [
                    "Worship Lord Shiva",
                    "Chant Shani mantras",
                    "Donate to charity",
                    "Practice patience"
                ]
            }
        
        return {"active": False}
    
    def predict_guru_transit(
        self,
        natal_jupiter_sign: Rashi,
        current_jupiter_sign: Rashi
    ) -> Dict[str, any]:
        """
        Predict effects of Jupiter's transit.
        
        Args:
            natal_jupiter_sign: Natal Jupiter's sign
            current_jupiter_sign: Current Jupiter sign
            
        Returns:
            Dictionary with Jupiter transit effects
        """
        natal_idx = natal_jupiter_sign.value
        current_idx = current_jupiter_sign.value
        
        relative_pos = (current_idx - natal_idx) % 12
        
        effects = {
            0: "Returns to natal position - Major transformation",
            1: "Progress and gains",
            2: "Wealth and family happiness",
            3: "Courage and communication",
            4: "Property and domestic happiness",
            5: "Children and education",
            6: "Victory over enemies",
            7: "Partnership and marriage",
            8: "Obstacles and transformation",
            9: "Spiritual growth and fortune",
            10: "Career advancement",
            11: "Income and gains",
        }
        
        return {
            "relative_position": relative_pos,
            "effects": effects.get(relative_pos, ""),
            "natal_sign": RASHI_NAMES[natal_jupiter_sign][1],
            "current_sign": RASHI_NAMES[current_jupiter_sign][1],
        }
    
    def predict_rahu_transit(
        self,
        lagna_sign: Rashi,
        rahu_sign: Rashi
    ) -> Dict[str, any]:
        """
        Predict effects of Rahu's transit.
        
        Args:
            lagna_sign: Ascendant sign
            rahu_sign: Rahu's current sign
            
        Returns:
            Dictionary with Rahu transit effects
        """
        lagna_idx = lagna_sign.value
        rahu_idx = rahu_sign.value
        
        relative_pos = (rahu_idx - lagna_idx) % 12
        
        house_effects = {
            0: "Confusion and foreign connections",
            1: "Identity transformation",
            2: "Unexpected gains or losses",
            3: "Communication challenges",
            4: "Domestic changes",
            5: "Romantic confusion",
            6: "Victory through unconventional means",
            7: "Partnership changes",
            8: "Hidden matters revealed",
            9: "Spiritual awakening",
            10: "Career transformation",
            11: "Unexpected gains",
            12: "Expenses and losses",
        }
        
        return {
            "relative_position": relative_pos,
            "effects": house_effects.get(relative_pos, ""),
            "lagna_sign": RASHI_NAMES[lagna_sign][1],
            "rahu_sign": RASHI_NAMES[rahu_sign][1],
        }
    
    def get_transit_calendar(
        self,
        start_date: datetime,
        months: int = 12,
        latitude: float = 28.6139,
        longitude: float = 77.2090
    ) -> List[TransitData]:
        """
        Generate a transit calendar for upcoming months.
        
        Args:
            start_date: Start date
            months: Number of months to predict
            latitude: Observer's latitude
            longitude: Observer's longitude
            
        Returns:
            List of TransitData objects
        """
        transits = []
        current_date = start_date
        
        # Track previous positions
        prev_positions = self.calculator.calculate_all_planets(
            current_date, latitude, longitude
        )
        
        # Check each day for sign changes
        for day in range(months * 30):
            check_date = current_date + timedelta(days=day)
            
            current_positions = self.calculator.calculate_all_planets(
                check_date, latitude, longitude
            )
            
            # Check for sign changes
            for planet in [Planet.SATURN, Planet.JUPITER, Planet.RAHU, 
                           Planet.MARS, Planet.MERCURY, Planet.VENUS]:
                prev_sign = prev_positions[planet].sign
                curr_sign = current_positions[planet].sign
                
                if prev_sign != curr_sign:
                    transit = TransitData(
                        planet=planet,
                        from_sign=prev_sign,
                        to_sign=curr_sign,
                        transit_date=check_date,
                        duration_days=30,  # Approximate
                        is_retrograde=current_positions[planet].retrograde,
                        effects=self._get_transit_transition_effects(
                            planet, prev_sign, curr_sign
                        )
                    )
                    transits.append(transit)
            
            prev_positions = current_positions
        
        return transits
    
    def _get_transit_transition_effects(
        self,
        planet: Planet,
        from_sign: Rashi,
        to_sign: Rashi
    ) -> Dict[int, str]:
        """
        Get effects of a transit transition.
        
        Args:
            planet: Transiting planet
            from_sign: Previous sign
            to_sign: New sign
            
        Returns:
            Dictionary with house effects
        """
        effects = {}
        
        # Get house numbers for signs
        from_house = from_sign.value + 1
        to_house = to_sign.value + 1
        
        effects[from_house] = f"Leaving {RASHI_NAMES[from_sign][1]}"
        effects[to_house] = f"Entering {RASHI_NAMES[to_sign][1]}"
        
        return effects
    
    def format_transit_report(self, transits: CurrentTransits) -> str:
        """
        Format a transit report.
        
        Args:
            transits: CurrentTransits object
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append("=" * 60)
        lines.append("PLANETARY TRANSIT REPORT")
        lines.append(f"Date: {transits.date.strftime('%Y-%m-%d %H:%M')}")
        lines.append("=" * 60)
        
        lines.append("\nCURRENT POSITIONS:")
        lines.append("-" * 40)
        
        for planet in [Planet.SATURN, Planet.JUPITER, Planet.RAHU,
                       Planet.MARS, Planet.MERCURY, Planet.VENUS,
                       Planet.SUN, Planet.MOON]:
            pos = transits.positions.get(planet)
            if pos:
                sign_name = RASHI_NAMES[pos.sign][1]
                planet_name = PLANET_NAMES[pos.planet][1]
                retro_str = " (R)" if pos.retrograde else ""
                house_str = f"House {pos.house.value}" if pos.house else ""
                
                lines.append(
                    f"{planet_name:10}: {sign_name:12} {house_str:10}{retro_str}"
                )
        
        lines.append("\n" + "-" * 40)
        lines.append("TRANSIT EFFECTS:")
        lines.append("-" * 40)
        
        for planet, effect in transits.transit_effects.items():
            planet_name = PLANET_NAMES[planet][1]
            lines.append(f"\n{planet_name}:")
            lines.append(f"  {effect}")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)
    
    def get_planet_transit_advice(
        self,
        planet: Planet,
        current_sign: Rashi,
        natal_sign: Rashi,
        current_house: Optional[House] = None
    ) -> str:
        """
        Get advice based on planet's transit.
        
        Args:
            planet: Planet
            current_sign: Current transit sign
            natal_sign: Natal position sign
            current_house: Current house position
            
        Returns:
            Advice string
        """
        advice_templates = {
            Planet.SATURN: {
                "favorable": [
                    "Good time for long-term planning",
                    "Focus on discipline and hard work",
                    "Career advancement possible",
                ],
                "unfavorable": [
                    "Be patient during challenges",
                    "Avoid impulsive decisions",
                    "Focus on health and well-being",
                ],
            },
            Planet.JUPITER: {
                "favorable": [
                    "Excellent time for new ventures",
                    "Spiritual growth and learning",
                    "Financial expansion possible",
                ],
                "unfavorable": [
                    "Avoid overconfidence",
                    "Be careful with finances",
                    "Stay grounded in decisions",
                ],
            },
        }
        
        planet_advice = advice_templates.get(planet, {})
        
        # Determine if transit is favorable
        is_favorable = self._is_transit_favorable(planet, current_sign, natal_sign)
        
        if is_favorable:
            advice_list = planet_advice.get("favorable", ["Transit is favorable"])
        else:
            advice_list = planet_advice.get("unfavorable", ["Exercise caution"])
        
        return "\n".join([f"• {advice}" for advice in advice_list])
    
    def _is_transit_favorable(
        self,
        planet: Planet,
        current_sign: Rashi,
        natal_sign: Rashi
    ) -> bool:
        """
        Determine if a transit is favorable.
        
        Args:
            planet: Planet
            current_sign: Current transit sign
            natal_sign: Natal position sign
            
        Returns:
            True if favorable
        """
        current_idx = current_sign.value
        natal_idx = natal_sign.value
        
        relative_pos = (current_idx - natal_idx) % 12
        
        # Generally favorable positions
        favorable_positions = [0, 2, 4, 6, 8, 10]  # Trine and sextile positions
        
        return relative_pos in favorable_positions
