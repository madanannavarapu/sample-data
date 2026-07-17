"""
Life Predictions Module
=======================
Provides predictions for Career, Marriage, Health, and Finance.
Based on BPHS and classical texts.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House,
    PLANET_NAMES, RASHI_NAMES, HOUSE_SIGNIFICATIONS,
    SIGN_LORDS, OWN_SIGNS, EXALTATION, DEBILITATION
)


@dataclass
class LifePrediction:
    """Prediction for a life area"""
    area: str
    overall: str  # Excellent, Good, Average, Challenging
    score: int  # 0-100
    analysis: List[str] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    challenges: List[str] = field(default_factory=list)
    timing: List[str] = field(default_factory=list)
    remedies: List[str] = field(default_factory=list)


class LifePredictor:
    """Predicts various life areas based on birth chart.

    Areas covered:
    - Career and profession
    - Marriage and relationships
    - Health and well-being
    - Finance and wealth
    """

    def __init__(self):
        """Initialize the predictor"""
        pass

    def predict_career(self, chart) -> LifePrediction:
        """Predict career and professional life.

        Based on:
        - 10th house (Karma Bhava)
        - 10th lord placement
        - Career karaka planets (Sun, Saturn, Mercury)
        - D10 (Dashamsha) chart analysis
        """
        score = 50
        analysis = []
        strengths = []
        challenges = []
        timing = []
        remedies = []

        # Analyze 10th house
        tenth_house = chart.houses.get(10)
        if tenth_house:
            tenth_lord = tenth_house.sign_lord
            tenth_lord_pos = chart.planet_positions.get(tenth_lord)

            if tenth_lord_pos:
                analysis.append(
                    f"10th house lord {PLANET_NAMES[tenth_lord][1]} "
                    f"is in {RASHI_NAMES[tenth_lord_pos.sign][1]}"
                )

                if tenth_lord in OWN_SIGNS.get(tenth_lord, []):
                    score += 15
                    strengths.append(
                        f"{PLANET_NAMES[tenth_lord][1]} in own sign - "
                        f"strong career foundation"
                    )
                elif tenth_lord_pos.sign == EXALTATION.get(tenth_lord):
                    score += 20
                    strengths.append(
                        f"{PLANET_NAMES[tenth_lord][1]} exalted - "
                        f"excellent career potential"
                    )
                elif tenth_lord_pos.sign == DEBILITATION.get(tenth_lord):
                    score -= 10
                    challenges.append(
                        f"{PLANET_NAMES[tenth_lord][1]} debilitated - "
                        f"career may need extra effort"
                    )

            # Planets in 10th house
            planets_in_10th = tenth_house.planets
            if planets_in_10th:
                for planet in planets_in_10th:
                    if planet in [Planet.SUN, Planet.JUPITER]:
                        score += 10
                        strengths.append(
                            f"{PLANET_NAMES[planet][1]} in 10th - "
                            f"authority and success"
                        )
                    elif planet == Planet.SATURN:
                        analysis.append(
                            "Saturn in 10th - delayed but stable career"
                        )
                        timing.append(
                            "Career peaks after 30-35 years of age"
                        )
                    elif planet == Planet.MARS:
                        strengths.append(
                            "Mars in 10th - leadership and courage"
                        )
                    elif planet == Planet.MERCURY:
                        strengths.append(
                            "Mercury in 10th - communication and "
                            f"business skills"
                        )
                    elif planet == Planet.VENUS:
                        strengths.append(
                            "Venus in 10th - creative and artistic career"
                        )

        # Analyze 2nd house (wealth)
        second_house = chart.houses.get(2)
        if second_house:
            planets_in_2nd = second_house.planets
            if Planet.JUPITER in planets_in_2nd:
                score += 10
                strengths.append(
                    "Jupiter in 2nd - wealth through wisdom"
                )
            if Planet.VENUS in planets_in_2nd:
                score += 5
                strengths.append(
                    "Venus in 2nd - wealth through arts/beauty"
                )

        # Analyze 6th house (service)
        sixth_house = chart.houses.get(6)
        if sixth_house:
            if Planet.MARS in sixth_house.planets:
                strengths.append(
                    "Mars in 6th - victory over competition"
                )
            if Planet.SATURN in sixth_house.planets:
                analysis.append(
                    "Saturn in 6th - success through hard work"
                )

        # Analyze 11th house (gains)
        eleventh_house = chart.houses.get(11)
        if eleventh_house:
            if Planet.JUPITER in eleventh_house.planets:
                score += 10
                strengths.append(
                    "Jupiter in 11th - gains through networks"
                )
            if Planet.MERCURY in eleventh_house.planets:
                score += 5
                strengths.append(
                    "Mercury in 11th - gains through communication"
                )

        # Sun analysis (career karaka)
        sun_pos = chart.planet_positions.get(Planet.SUN)
        if sun_pos:
            if sun_pos.house and sun_pos.house.value in [1, 10]:
                score += 10
                strengths.append(
                    "Sun in Kendra - authority and recognition"
                )
            if sun_pos.retrograde:
                challenges.append(
                    "Retrograde Sun - may face authority issues"
                )

        # Saturn analysis (career karaka)
        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if saturn_pos:
            if saturn_pos.house and saturn_pos.house.value in [10, 11]:
                score += 10
                strengths.append(
                    "Saturn in 10th/11th - career success through "
                    f"discipline"
                )
            if saturn_pos.retrograde:
                timing.append(
                    "Career delays possible - success comes later"
                )

        # Career field suggestions
        career_fields = self._suggest_career_fields(chart)
        if career_fields:
            analysis.append(
                f"Suggested career fields: {', '.join(career_fields)}"
            )

        # Timing predictions
        timing.extend(self._predict_career_timing(chart))

        # Remedies
        remedies.extend([
            "Worship Sun God (Surya) on Sundays",
            "Chant Om Hram Hreem Hraum Sah Suryaya Namaha daily",
            "Donate wheat on Sundays",
            "Wear Ruby (if suitable) after consulting astrologer",
            "Practice Surya Namaskar daily",
        ])

        # Determine overall
        if score >= 75:
            overall = "Excellent"
        elif score >= 60:
            overall = "Good"
        elif score >= 45:
            overall = "Average"
        else:
            overall = "Challenging"

        return LifePrediction(
            area="Career",
            overall=overall,
            score=score,
            analysis=analysis,
            strengths=strengths,
            challenges=challenges,
            timing=timing,
            remedies=remedies
        )

    def _suggest_career_fields(self, chart) -> List[str]:
        """Suggest career fields based on chart"""
        fields = []

        # Based on 10th house lord
        tenth_house = chart.houses.get(10)
        if tenth_house:
            lord = tenth_house.sign_lord
            if lord == Planet.SUN:
                fields.extend([
                    "Government", "Politics", "Administration", "Medical"
                ])
            elif lord == Planet.MOON:
                fields.extend([
                    "Healthcare", "Public dealing", "Travel", "Hotel"
                ])
            elif lord == Planet.MARS:
                fields.extend([
                    "Military", "Police", "Engineering", "Sports"
                ])
            elif lord == Planet.MERCURY:
                fields.extend([
                    "Business", "Communication", "Writing", "IT"
                ])
            elif lord == Planet.JUPITER:
                fields.extend([
                    "Teaching", "Law", "Finance", "Consulting"
                ])
            elif lord == Planet.VENUS:
                fields.extend([
                    "Arts", "Entertainment", "Fashion", "Beauty"
                ])
            elif lord == Planet.SATURN:
                fields.extend([
                    "Engineering", "Manufacturing", "Government",
                    "Social service"
                ])

        # Based on strong planets
        for planet, pos in chart.planet_positions.items():
            if pos.strength and pos.strength >= 0.8:
                if planet == Planet.MERCURY:
                    fields.append("Communication/Business")
                elif planet == Planet.JUPITER:
                    fields.append("Teaching/Finance")
                elif planet == Planet.VENUS:
                    fields.append("Arts/Creative")
                elif planet == Planet.SATURN:
                    fields.append("Engineering/Government")

        return list(set(fields))[:5]

    def _predict_career_timing(self, chart) -> List[str]:
        """Predict career timing"""
        timing = []

        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if saturn_pos:
            if saturn_pos.retrograde:
                timing.append(
                    "Career success may come later than expected"
                )
            if saturn_pos.house and saturn_pos.house.value in [10, 11]:
                timing.append(
                    "Major career breakthroughs between 30-45 years"
                )

        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos:
            if jupiter_pos.house and jupiter_pos.house.value in [1, 10]:
                timing.append("Good career growth in Jupiter periods")

        return timing

    def predict_marriage(self, chart) -> LifePrediction:
        """Predict marriage and relationships.

        Based on:
        - 7th house (Kalatra Bhava)
        - 7th lord placement
        - Venus analysis (karaka for marriage)
        - Mangal Dosha check
        """
        score = 50
        analysis = []
        strengths = []
        challenges = []
        timing = []
        remedies = []

        # Analyze 7th house
        seventh_house = chart.houses.get(7)
        if seventh_house:
            seventh_lord = seventh_house.sign_lord
            seventh_lord_pos = chart.planet_positions.get(seventh_lord)

            if seventh_lord_pos:
                analysis.append(
                    f"7th house lord {PLANET_NAMES[seventh_lord][1]} "
                    f"is in {RASHI_NAMES[seventh_lord_pos.sign][1]}"
                )

                if seventh_lord in OWN_SIGNS.get(seventh_lord, []):
                    score += 15
                    strengths.append(
                        f"{PLANET_NAMES[seventh_lord][1]} in own sign "
                        f"- stable marriage"
                    )
                elif seventh_lord_pos.sign == EXALTATION.get(seventh_lord):
                    score += 20
                    strengths.append(
                        f"{PLANET_NAMES[seventh_lord][1]} exalted - "
                        f"excellent marriage prospects"
                    )
                elif seventh_lord_pos.sign == DEBILITATION.get(seventh_lord):
                    score -= 10
                    challenges.append(
                        f"{PLANET_NAMES[seventh_lord][1]} debilitated - "
                        f"may face marriage delays"
                    )

            # Planets in 7th house
            planets_in_7th = seventh_house.planets
            if planets_in_7th:
                for planet in planets_in_7th:
                    if planet == Planet.VENUS:
                        score += 15
                        strengths.append(
                            "Venus in 7th - romantic and "
                            f"harmonious marriage"
                        )
                    elif planet == Planet.JUPITER:
                        score += 10
                        strengths.append(
                            "Jupiter in 7th - wise and prosperous partner"
                        )
                    elif planet == Planet.MARS:
                        score -= 5
                        challenges.append(
                            "Mars in 7th - may cause conflicts "
                            f"(Mangal Dosha)"
                        )
                    elif planet == Planet.SATURN:
                        analysis.append(
                            "Saturn in 7th - delayed but stable marriage"
                        )
                        timing.append(
                            "Marriage may come after 28-30 years"
                        )
                    elif planet in [Planet.RAHU, Planet.KETU]:
                        challenges.append(
                            f"{PLANET_NAMES[planet][1]} in 7th - "
                            f"unconventional marriage possible"
                        )

        # Analyze Venus (marriage karaka)
        venus_pos = chart.planet_positions.get(Planet.VENUS)
        if venus_pos:
            if venus_pos.house and venus_pos.house.value in [1, 4, 7, 10]:
                score += 10
                strengths.append(
                    "Venus in Kendra - strong marriage prospects"
                )
            if venus_pos.sign == EXALTATION.get(Planet.VENUS):
                score += 10
                strengths.append(
                    "Venus exalted - excellent married life"
                )
            if venus_pos.retrograde:
                challenges.append(
                    "Retrograde Venus - relationship challenges possible"
                )

        # Check Mangal Dosha
        mars_pos = chart.planet_positions.get(Planet.MARS)
        if mars_pos and mars_pos.house:
            if mars_pos.house.value in [1, 2, 4, 7, 8, 12]:
                challenges.append(
                    "Mangal Dosha present - matching required"
                )
                remedies.append(
                    "Perform Mangal Dosha Nivaran Puja"
                )

        # Timing predictions
        timing.extend(self._predict_marriage_timing(chart))

        # Remedies
        remedies.extend([
            "Worship Goddess Parvati on Fridays",
            "Chant Om Shukraya Namaha on Fridays",
            "Donate white items on Fridays",
            "Wear Diamond (if suitable) after consulting astrologer",
            "Visit Shiva temples on Mondays",
        ])

        # Determine overall
        if score >= 75:
            overall = "Excellent"
        elif score >= 60:
            overall = "Good"
        elif score >= 45:
            overall = "Average"
        else:
            overall = "Challenging"

        return LifePrediction(
            area="Marriage",
            overall=overall,
            score=score,
            analysis=analysis,
            strengths=strengths,
            challenges=challenges,
            timing=timing,
            remedies=remedies
        )

    def _predict_marriage_timing(self, chart) -> List[str]:
        """Predict marriage timing"""
        timing = []

        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if saturn_pos:
            if saturn_pos.retrograde:
                timing.append("Marriage may be delayed")
            if saturn_pos.house and saturn_pos.house.value == 7:
                timing.append(
                    "Marriage likely between 28-32 years"
                )

        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos:
            if jupiter_pos.house and jupiter_pos.house.value in [1, 7]:
                timing.append("Jupiter period favors marriage")

        venus_pos = chart.planet_positions.get(Planet.VENUS)
        if venus_pos:
            if venus_pos.retrograde:
                timing.append("Marriage timing may vary")

        return timing

    def predict_health(self, chart) -> LifePrediction:
        """Predict health and well-being.

        Based on:
        - 1st house (body)
        - 6th house (disease)
        - 8th house (longevity)
        - 12th house (hospitalization)
        - Mars and Saturn analysis
        """
        score = 50
        analysis = []
        strengths = []
        challenges = []
        timing = []
        remedies = []

        # Analyze 1st house (body)
        first_house = chart.houses.get(1)
        if first_house:
            planets_in_1st = first_house.planets
            if Planet.JUPITER in planets_in_1st:
                score += 10
                strengths.append(
                    "Jupiter in 1st - good constitution"
                )
            if Planet.SATURN in planets_in_1st:
                analysis.append(
                    "Saturn in 1st - may have chronic health issues"
                )
            if Planet.MARS in planets_in_1st:
                strengths.append(
                    "Mars in 1st - strong physical energy"
                )

        # Analyze 6th house (disease)
        sixth_house = chart.houses.get(6)
        if sixth_house:
            planets_in_6th = sixth_house.planets
            if Planet.MARS in planets_in_6th:
                strengths.append(
                    "Mars in 6th - ability to overcome diseases"
                )
            if Planet.SATURN in planets_in_6th:
                challenges.append(
                    "Saturn in 6th - chronic health issues possible"
                )
            if Planet.RAHU in planets_in_6th:
                challenges.append(
                    "Rahu in 6th - mysterious health issues"
                )

        # Analyze 8th house (longevity)
        eighth_house = chart.houses.get(8)
        if eighth_house:
            planets_in_8th = eighth_house.planets
            if Planet.SATURN in planets_in_8th:
                challenges.append(
                    "Saturn in 8th - health concerns in Saturn periods"
                )
            if Planet.MARS in planets_in_8th:
                challenges.append(
                    "Mars in 8th - accidents possible"
                )

        # Analyze 12th house (hospitalization)
        twelfth_house = chart.houses.get(12)
        if twelfth_house:
            planets_in_12th = twelfth_house.planets
            if Planet.SATURN in planets_in_12th:
                challenges.append(
                    "Saturn in 12th - hospitalization possible"
                )
            if Planet.MARS in planets_in_12th:
                challenges.append(
                    "Mars in 12th - injuries possible"
                )

        # Sun analysis (vitality)
        sun_pos = chart.planet_positions.get(Planet.SUN)
        if sun_pos:
            if sun_pos.strength and sun_pos.strength >= 0.8:
                score += 10
                strengths.append("Strong Sun - good vitality")
            if sun_pos.retrograde:
                challenges.append(
                    "Retrograde Sun - may face health challenges"
                )

        # Moon analysis (mind)
        moon_pos = chart.planet_positions.get(Planet.MOON)
        if moon_pos:
            if moon_pos.strength and moon_pos.strength >= 0.8:
                score += 5
                strengths.append(
                    "Strong Moon - good mental health"
                )
            if moon_pos.retrograde:
                challenges.append(
                    "Retrograde Moon - emotional health concerns"
                )

        # Remedies
        remedies.extend([
            "Practice yoga and meditation daily",
            "Maintain regular sleep schedule",
            "Avoid stress and anxiety",
            "Donate to hospitals on Saturdays",
            "Chant Om Namah Shivaya daily",
        ])

        # Determine overall
        if score >= 75:
            overall = "Excellent"
        elif score >= 60:
            overall = "Good"
        elif score >= 45:
            overall = "Average"
        else:
            overall = "Challenging"

        return LifePrediction(
            area="Health",
            overall=overall,
            score=score,
            analysis=analysis,
            strengths=strengths,
            challenges=challenges,
            timing=timing,
            remedies=remedies
        )

    def predict_finance(self, chart) -> LifePrediction:
        """Predict financial life.

        Based on:
        - 2nd house (accumulated wealth)
        - 5th house (speculation)
        - 9th house (fortune)
        - 11th house (income/gains)
        - Jupiter and Venus analysis
        """
        score = 50
        analysis = []
        strengths = []
        challenges = []
        timing = []
        remedies = []

        # Analyze 2nd house (wealth)
        second_house = chart.houses.get(2)
        if second_house:
            second_lord = second_house.sign_lord
            second_lord_pos = chart.planet_positions.get(second_lord)

            if second_lord_pos:
                analysis.append(
                    f"2nd house lord {PLANET_NAMES[second_lord][1]} "
                    f"is in {RASHI_NAMES[second_lord_pos.sign][1]}"
                )

                if second_lord in OWN_SIGNS.get(second_lord, []):
                    score += 15
                    strengths.append(
                        f"{PLANET_NAMES[second_lord][1]} in own sign "
                        f"- wealth accumulation"
                    )
                elif second_lord_pos.sign == EXALTATION.get(second_lord):
                    score += 20
                    strengths.append(
                        f"{PLANET_NAMES[second_lord][1]} exalted - "
                        f"excellent wealth potential"
                    )

            planets_in_2nd = second_house.planets
            if Planet.JUPITER in planets_in_2nd:
                score += 15
                strengths.append(
                    "Jupiter in 2nd - wealth through wisdom/knowledge"
                )
            if Planet.VENUS in planets_in_2nd:
                score += 10
                strengths.append(
                    "Venus in 2nd - wealth through arts/beauty"
                )
            if Planet.SATURN in planets_in_2nd:
                analysis.append(
                    "Saturn in 2nd - wealth through hard work"
                )

        # Analyze 11th house (income)
        eleventh_house = chart.houses.get(11)
        if eleventh_house:
            eleventh_lord = eleventh_house.sign_lord
            eleventh_lord_pos = chart.planet_positions.get(eleventh_lord)

            if eleventh_lord_pos:
                if eleventh_lord in OWN_SIGNS.get(eleventh_lord, []):
                    score += 10
                    strengths.append(
                        f"{PLANET_NAMES[eleventh_lord][1]} in own sign "
                        f"- good income"
                    )

            planets_in_11th = eleventh_house.planets
            if Planet.JUPITER in planets_in_11th:
                score += 10
                strengths.append(
                    "Jupiter in 11th - gains through networks"
                )
            if Planet.MERCURY in planets_in_11th:
                score += 5
                strengths.append(
                    "Mercury in 11th - gains through communication"
                )

        # Analyze 5th house (speculation)
        fifth_house = chart.houses.get(5)
        if fifth_house:
            planets_in_5th = fifth_house.planets
            if Planet.JUPITER in planets_in_5th:
                score += 10
                strengths.append(
                    "Jupiter in 5th - good speculation luck"
                )
            if Planet.VENUS in planets_in_5th:
                score += 5
                strengths.append(
                    "Venus in 5th - gains through creativity"
                )

        # Analyze 9th house (fortune)
        ninth_house = chart.houses.get(9)
        if ninth_house:
            planets_in_9th = ninth_house.planets
            if Planet.JUPITER in planets_in_9th:
                score += 15
                strengths.append(
                    "Jupiter in 9th - excellent fortune"
                )
            if Planet.SUN in planets_in_9th:
                score += 10
                strengths.append(
                    "Sun in 9th - fortune through father/authority"
                )

        # Jupiter analysis (wealth karaka)
        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos:
            if jupiter_pos.strength and jupiter_pos.strength >= 0.8:
                score += 10
                strengths.append(
                    "Strong Jupiter - excellent wealth potential"
                )
            if jupiter_pos.retrograde:
                challenges.append(
                    "Retrograde Jupiter - wealth may fluctuate"
                )

        # Timing predictions
        timing.extend(self._predict_finance_timing(chart))

        # Remedies
        remedies.extend([
            "Worship Goddess Lakshmi on Fridays",
            "Chant Om Shreem Mahalakshmiyei Namaha on Fridays",
            "Donate yellow items on Thursdays",
            "Wear Yellow Sapphire (if suitable) after consulting astrologer",
            "Keep a clean and organized home",
        ])

        # Determine overall
        if score >= 75:
            overall = "Excellent"
        elif score >= 60:
            overall = "Good"
        elif score >= 45:
            overall = "Average"
        else:
            overall = "Challenging"

        return LifePrediction(
            area="Finance",
            overall=overall,
            score=score,
            analysis=analysis,
            strengths=strengths,
            challenges=challenges,
            timing=timing,
            remedies=remedies
        )

    def _predict_finance_timing(self, chart) -> List[str]:
        """Predict finance timing"""
        timing = []

        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos:
            if jupiter_pos.retrograde:
                timing.append(
                    "Wealth may fluctuate during Jupiter retrograde"
                )
            if jupiter_pos.house and jupiter_pos.house.value in [2, 5, 9, 11]:
                timing.append(
                    "Jupiter periods bring financial gains"
                )

        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if saturn_pos:
            if saturn_pos.house and saturn_pos.house.value in [2, 11]:
                timing.append(
                    "Saturn periods bring steady income"
                )

        return timing

    def format_life_prediction(self, prediction: LifePrediction) -> str:
        """Format a life prediction as readable text.

        Args:
            prediction: LifePrediction object

        Returns:
            Formatted string
        """
        lines = []
        lines.append(f"\n{'='*70}")
        lines.append(f"{prediction.area.upper()} PREDICTION")
        lines.append(f"{'='*70}")
        lines.append(
            f"Overall: {prediction.overall} "
            f"(Score: {prediction.score}/100)"
        )

        if prediction.analysis:
            lines.append("\nAnalysis:")
            for item in prediction.analysis:
                lines.append(f"  - {item}")

        if prediction.strengths:
            lines.append("\nStrengths:")
            for item in prediction.strengths:
                lines.append(f"  + {item}")

        if prediction.challenges:
            lines.append("\nChallenges:")
            for item in prediction.challenges:
                lines.append(f"  ! {item}")

        if prediction.timing:
            lines.append("\nTiming:")
            for item in prediction.timing:
                lines.append(f"  * {item}")

        if prediction.remedies:
            lines.append("\nRemedies:")
            for item in prediction.remedies:
                lines.append(f"  > {item}")

        lines.append(f"\n{'='*70}")

        return "\n".join(lines)

    def format_complete_life_report(self, chart) -> str:
        """Generate a complete life prediction report.

        Args:
            chart: BirthChartData

        Returns:
            Formatted string
        """
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append("COMPLETE LIFE PREDICTIONS")
        lines.append("=" * 70)

        # Career
        career = self.predict_career(chart)
        lines.append(self.format_life_prediction(career))

        # Marriage
        marriage = self.predict_marriage(chart)
        lines.append(self.format_life_prediction(marriage))

        # Health
        health = self.predict_health(chart)
        lines.append(self.format_life_prediction(health))

        # Finance
        finance = self.predict_finance(chart)
        lines.append(self.format_life_prediction(finance))

        lines.append("\n" + "=" * 70)

        return "\n".join(lines)
