"""
Dosha Detection System
======================
Detects various Doshas (flaws) in the birth chart.
Based on BPHS and classical texts.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .constants import (
    Planet, Rashi, House,
    PLANET_NAMES, RASHI_NAMES,
    SIGN_LORDS, OWN_SIGNS,
    EXALTATION, DEBILITATION
)


@dataclass
class DoshaResult:
    name: str
    severity: str
    description: str
    planets_involved: List[Planet]
    houses_involved: List[House]
    effects: List[str] = field(default_factory=list)
    remedies: List[str] = field(default_factory=list)
    is_present: bool = True


class DoshaDetector:

    def __init__(self):
        pass

    def detect_all_doshas(
        self,
        chart,
        saturn_sign: Optional[Rashi] = None,
        saturn_retrograde: bool = False
    ) -> List[DoshaResult]:
        doshas = []
        doshas.extend(self._detect_mangal_dosha(chart))
        doshas.extend(self._detect_kala_sarpa_dosha(chart))
        doshas.extend(self._detect_pitra_dosha(chart))
        doshas.extend(self._detect_guru_chandal_dosha(chart))
        doshas.extend(self._detect_kemadruma_dosha(chart))
        doshas.extend(self._detect_rahu_dosha(chart))
        doshas.extend(self._detect_shani_dosha(chart))
        doshas.extend(self._detect_sade_sati(chart, saturn_sign, saturn_retrograde))
        return doshas

    def _detect_mangal_dosha(self, chart) -> List[DoshaResult]:
        doshas = []
        mars_pos = chart.planet_positions.get(Planet.MARS)

        if not mars_pos or not mars_pos.house:
            return doshas

        mangal_houses = [1, 2, 4, 7, 8, 12]

        if mars_pos.house.value not in mangal_houses:
            return doshas

        severity = 'Mild'
        effects = [
            'Delay or obstacles in marriage',
            'Arguments and conflicts in relationships',
            'Need for patience in partnerships'
        ]

        if mars_pos.house.value in [1, 7]:
            severity = 'Moderate'
            effects.extend([
                'Strong temperament',
                'Need for compromise in marriage'
            ])

        if mars_pos.house.value in [1, 7, 8]:
            severity = 'Severe'
            effects.extend([
                'Significant challenges in married life',
                'Possibility of separation if not handled carefully'
            ])

        cancellation = False
        cancel_reasons = []

        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos and jupiter_pos.house:
            mars_house = mars_pos.house.value
            jupiter_house = jupiter_pos.house.value

            jup_5th_aspect = (jupiter_house + 4) % 12
            if jup_5th_aspect == 0:
                jup_5th_aspect = 12

            jup_7th_aspect = (jupiter_house + 6) % 12
            if jup_7th_aspect == 0:
                jup_7th_aspect = 12

            jup_9th_aspect = (jupiter_house + 8) % 12
            if jup_9th_aspect == 0:
                jup_9th_aspect = 12

            if mars_house in [jup_5th_aspect, jup_7th_aspect, jup_9th_aspect]:
                cancellation = True
                cancel_reasons.append('Jupiter aspects Mars')

        if mars_pos.sign in OWN_SIGNS.get(Planet.MARS, []):
            cancellation = True
            cancel_reasons.append('Mars in own sign')

        if mars_pos.sign == EXALTATION.get(Planet.MARS):
            cancellation = True
            cancel_reasons.append('Mars exalted')

        moon_pos = chart.planet_positions.get(Planet.MOON)
        if moon_pos and moon_pos.house:
            moon_house = moon_pos.house.value
            mars_house = mars_pos.house.value

            moon_7th_aspect = (moon_house + 6) % 12
            if moon_7th_aspect == 0:
                moon_7th_aspect = 12

            if mars_house == moon_7th_aspect:
                cancellation = True
                cancel_reasons.append('Moon aspects Mars')

        if cancellation:
            effects.append('Cancellation possible: ' + ', '.join(cancel_reasons))

        doshas.append(DoshaResult(
            name='Mangal Dosha',
            severity=severity,
            description='Mars in House {} ({})'.format(
                mars_pos.house.value, RASHI_NAMES[mars_pos.sign][1]
            ),
            planets_involved=[Planet.MARS],
            houses_involved=[mars_pos.house],
            effects=effects,
            remedies=[
                'Visit Mangalnath temple on Tuesdays',
                'Chant Hanuman Chalisa daily',
                'Donate red lentils (masoor dal) on Tuesdays',
                'Wear Red Coral (Moonga) after consulting astrologer',
                'Perform Mangal Dosh Nivaran Puja',
                'Feed stray dogs on Tuesdays',
                'Recite Mangal Beej Mantra 108 times daily'
            ],
            is_present=True
        ))

        return doshas

    def _detect_kala_sarpa_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        ketu_pos = chart.planet_positions.get(Planet.KETU)

        if not rahu_pos or not ketu_pos:
            return doshas

        rahu_long = rahu_pos.longitude
        ketu_long = ketu_pos.longitude

        all_between = True
        planets_between = []

        for planet, pos in chart.planet_positions.items():
            if planet in [Planet.RAHU, Planet.KETU]:
                continue

            planet_long = pos.longitude

            if rahu_long < ketu_long:
                if rahu_long <= planet_long <= ketu_long:
                    planets_between.append(planet)
                else:
                    all_between = False
                    break
            else:
                if planet_long >= rahu_long or planet_long <= ketu_long:
                    planets_between.append(planet)
                else:
                    all_between = False
                    break

        if not (all_between and len(planets_between) >= 5):
            return doshas

        severity = 'Mild'
        if len(planets_between) >= 7:
            severity = 'Severe'
        elif len(planets_between) >= 6:
            severity = 'Moderate'

        effects = [
            'Unexpected obstacles in life',
            'Delays in achievements',
            'Karmic challenges to overcome',
            'Need for patience and perseverance'
        ]

        if Planet.SUN in planets_between:
            effects.append('Challenges with authority and father')
        if Planet.MOON in planets_between:
            effects.append('Emotional challenges')
        if Planet.MARS in planets_between:
            effects.append('Energy and courage issues')
        if Planet.MERCURY in planets_between:
            effects.append('Communication challenges')
        if Planet.JUPITER in planets_between:
            effects.append('Wisdom and fortune delays')
        if Planet.VENUS in planets_between:
            effects.append('Relationship challenges')
        if Planet.SATURN in planets_between:
            effects.append('Discipline and structure issues')

        doshas.append(DoshaResult(
            name='Kala Sarpa Dosha',
            severity=severity,
            description='All planets between Rahu ({}) and Ketu ({})'.format(
                RASHI_NAMES[rahu_pos.sign][1],
                RASHI_NAMES[ketu_pos.sign][1]
            ),
            planets_involved=[Planet.RAHU, Planet.KETU] + planets_between,
            houses_involved=[rahu_pos.house, ketu_pos.house],
            effects=effects,
            remedies=[
                'Perform Kala Sarpa Dosh Nivaran Puja',
                'Visit Trimbakeshwar or Kalahasti temple',
                'Chant Om Namah Shivaya 108 times daily',
                'Donate to orphanages',
                'Feed snakes (symbolic) on Nag Panchami',
                'Wear Gomed (Hessonite) after consulting astrologer'
            ],
            is_present=True
        ))

        return doshas

    def _detect_pitra_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        sun_pos = chart.planet_positions.get(Planet.SUN)
        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        ketu_pos = chart.planet_positions.get(Planet.KETU)

        if not sun_pos or not rahu_pos or not ketu_pos:
            return doshas

        diff_rahu_sun = abs(rahu_pos.longitude - sun_pos.longitude)
        if diff_rahu_sun > 180:
            diff_rahu_sun = 360 - diff_rahu_sun

        if diff_rahu_sun <= 10:
            severity = 'Severe' if diff_rahu_sun <= 5 else 'Moderate'
            effects = [
                'Ancestral karmic patterns',
                'Challenges with authority',
                'Need for ancestral remedies',
                'Father-related issues possible'
            ]

            doshas.append(DoshaResult(
                name='Pitra Dosha',
                severity=severity,
                description='Rahu conjunct Sun (orb: {:.1f} deg)'.format(diff_rahu_sun),
                planets_involved=[Planet.RAHU, Planet.SUN],
                houses_involved=[rahu_pos.house, sun_pos.house],
                effects=effects,
                remedies=[
                    'Perform Pitra Dosh Nivaran Puja',
                    'Donate to Brahmins on Amavasya',
                    'Feed crows on Saturdays',
                    'Perform Shradh ceremonies annually',
                    'Chant Om Pitrabhyo Namah 108 times daily',
                    'Donate rice and sesame on Amavasya'
                ],
                is_present=True
            ))

        diff_ketu_sun = abs(ketu_pos.longitude - sun_pos.longitude)
        if diff_ketu_sun > 180:
            diff_ketu_sun = 360 - diff_ketu_sun

        if diff_ketu_sun <= 10:
            severity = 'Severe' if diff_ketu_sun <= 5 else 'Moderate'
            effects = [
                'Ancestral karmic patterns',
                'Spiritual challenges',
                'Need for spiritual practices',
                'Ancestral remedies required'
            ]

            doshas.append(DoshaResult(
                name='Pitra Dosha',
                severity=severity,
                description='Ketu conjunct Sun (orb: {:.1f} deg)'.format(diff_ketu_sun),
                planets_involved=[Planet.KETU, Planet.SUN],
                houses_involved=[ketu_pos.house, sun_pos.house],
                effects=effects,
                remedies=[
                    'Perform Pitra Dosh Nivaran Puja',
                    'Donate to Brahmins on Amavasya',
                    'Feed crows on Saturdays',
                    'Perform Shradh ceremonies annually',
                    'Chant Om Pitrabhyo Namah 108 times daily'
                ],
                is_present=True
            ))

        return doshas

    def _detect_guru_chandal_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        rahu_pos = chart.planet_positions.get(Planet.RAHU)

        if not jupiter_pos or not rahu_pos:
            return doshas

        diff_jup_rahu = abs(jupiter_pos.longitude - rahu_pos.longitude)
        if diff_jup_rahu > 180:
            diff_jup_rahu = 360 - diff_jup_rahu

        if diff_jup_rahu <= 10:
            effects = [
                'Wisdom may be misdirected',
                'Need for ethical guidance',
                'Challenges with mentors and gurus',
                'Spiritual confusion possible'
            ]

            doshas.append(DoshaResult(
                name='Guru Chandal Dosha',
                severity='Moderate',
                description='Jupiter conjunct Rahu (orb: {:.1f} deg)'.format(diff_jup_rahu),
                planets_involved=[Planet.JUPITER, Planet.RAHU],
                houses_involved=[jupiter_pos.house, rahu_pos.house],
                effects=effects,
                remedies=[
                    'Chant Vishnu Sahasranama',
                    'Donate yellow items on Thursdays',
                    'Wear Yellow Sapphire after consulting astrologer',
                    'Respect and serve teachers and gurus',
                    'Chant Om Gram Greem Groum Sah Guruve Namaha 108 times'
                ],
                is_present=True
            ))

        return doshas

    def _detect_kemadruma_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        moon_pos = chart.planet_positions.get(Planet.MOON)
        if not moon_pos:
            return doshas

        # Classical Kemadruma: no planets in 2nd/12th from Moon, no conjunction,
        # no aspect. Simplified: check if any non-luminary planet is within
        # 12° (conjunction) or in adjacent signs (2nd/12th from Moon).
        has_nearby_planet = False
        moon_sign_idx = list(Rashi).index(moon_pos.sign) if hasattr(moon_pos.sign, 'value') else 0
        adjacent_signs = set()
        # 2nd and 12th from Moon's sign
        if hasattr(moon_pos.sign, 'value'):
            si = moon_pos.sign.value - 1  # 0-based
            adjacent_signs.add(((si + 1) % 12) + 1)  # 2nd
            adjacent_signs.add(((si - 1) % 12) + 1)  # 12th

        for planet, pos in chart.planet_positions.items():
            if planet in [Planet.MOON, Planet.RAHU, Planet.KETU]:
                continue
            if not pos or not pos.house:
                continue

            # Conjunction: same sign
            if pos.sign == moon_pos.sign:
                has_nearby_planet = True
                break

            # Adjacent sign (2nd/12th from Moon)
            if pos.sign.value in adjacent_signs:
                has_nearby_planet = True
                break

            # Aspect: within 12°
            diff = abs(moon_pos.longitude - pos.longitude)
            if diff > 180:
                diff = 360 - diff
            if diff <= 12:
                has_nearby_planet = True
                break

        if has_nearby_planet:
            return doshas

        # Cancellation checks (classical)
        cancelled = False
        cancel_reasons = []

        # 1. Moon in Kendra from Lagna
        if moon_pos.house.value in (1, 4, 7, 10):
            cancelled = True
            cancel_reasons.append("Moon in Kendra from Lagna")

        # 2. Moon in own sign (Cancer) or exaltation (Taurus)
        if moon_pos.sign in [Rashi.CANCER, Rashi.TAURUS]:
            cancelled = True
            cancel_reasons.append("Moon in own/exalted sign")

        # 3. Jupiter in Kendra from Moon
        jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
        if jupiter_pos and jupiter_pos.house:
            jup_house_from_moon = (jupiter_pos.house.value - moon_pos.house.value) % 12
            if jup_house_from_moon in (0, 3, 6, 9):  # Kendra from Moon (1,4,7,10)
                cancelled = True
                cancel_reasons.append("Jupiter in Kendra from Moon")

        # 4. Benefics in 2nd or 12th from Moon
        benefics = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY]
        for benefic in benefics:
            bpos = chart.planet_positions.get(benefic)
            if bpos and bpos.house:
                b_house_from_moon = (bpos.house.value - moon_pos.house.value) % 12
                if b_house_from_moon in (1, 11):  # 2nd or 12th from Moon
                    cancelled = True
                    cancel_reasons.append("{} in 2nd/12th from Moon".format(benefic.name))
                    break

        if cancelled:
            return doshas  # Kemadruma cancelled

        effects = [
            'Emotional challenges',
            'Need for self-reliance',
            'Spiritual growth through difficulties',
            'May face loneliness'
        ]

        doshas.append(DoshaResult(
            name='Kemadruma Dosha',
            severity='Moderate',
            description='No planets conjunct or closely aspecting Moon',
            planets_involved=[Planet.MOON],
            houses_involved=[moon_pos.house],
            effects=effects,
            remedies=[
                'Worship Lord Shiva on Mondays',
                'Donate rice on Mondays',
                'Wear Pearl after consulting astrologer',
                'Chant Om Shram Shreem Shraum Sah Chandramase Namaha',
                'Fast on Mondays'
            ],
            is_present=True
        ))

        return doshas

    def _detect_rahu_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        if not rahu_pos:
            return doshas

        benefics = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
        afflicted_benefics = []

        for benefic in benefics:
            benefic_pos = chart.planet_positions.get(benefic)
            if benefic_pos:
                diff = abs(rahu_pos.longitude - benefic_pos.longitude)
                if diff > 180:
                    diff = 360 - diff

                if diff <= 10:
                    afflicted_benefics.append(benefic)

        if not afflicted_benefics:
            return doshas

        severity = 'Mild' if len(afflicted_benefics) == 1 else 'Moderate'
        afflicted_names = ', '.join(
            [PLANET_NAMES[p][1] for p in afflicted_benefics]
        )

        effects = [
            'Confusion in decision making',
            'Unexpected changes',
            'Need for careful planning'
        ]

        doshas.append(DoshaResult(
            name='Rahu Dosha',
            severity=severity,
            description='Rahu afflicting: {}'.format(afflicted_names),
            planets_involved=[Planet.RAHU] + afflicted_benefics,
            houses_involved=[rahu_pos.house],
            effects=effects,
            remedies=[
                'Chant Om Raam Rahave Namaha 108 times daily',
                'Donate blue or black items on Saturdays',
                'Wear Gomed (Hessonite) after consulting astrologer',
                'Feed stray animals',
                'Visit Rahu temples on Saturdays'
            ],
            is_present=True
        ))

        return doshas

    def _detect_shani_dosha(self, chart) -> List[DoshaResult]:
        doshas = []

        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if not saturn_pos or not saturn_pos.house:
            return doshas

        afflicted_houses = [1, 2, 4, 7, 8, 12]

        if saturn_pos.house.value not in afflicted_houses:
            return doshas

        effects = [
            'Delays and obstacles',
            'Need for patience and perseverance',
            'Hard work required for success'
        ]

        if saturn_pos.house.value in [1, 7]:
            effects.append('Relationship challenges')

        if saturn_pos.house.value == 8:
            effects.append('Health concerns possible')

        severity = 'Mild' if saturn_pos.house.value in [2, 4, 12] else 'Moderate'

        doshas.append(DoshaResult(
            name='Shani Dosha',
            severity=severity,
            description='Saturn in House {} ({})'.format(
                saturn_pos.house.value, RASHI_NAMES[saturn_pos.sign][1]
            ),
            planets_involved=[Planet.SATURN],
            houses_involved=[saturn_pos.house],
            effects=effects,
            remedies=[
                'Worship Lord Shani on Saturdays',
                'Donate black items on Saturdays',
                'Chant Om Pram Preem Proum Sah Shanaishcharaya Namaha',
                'Feed crows on Saturdays',
                'Visit Shani temples on Saturdays',
                'Wear Blue Sapphire after consulting astrologer'
            ],
            is_present=True
        ))

        return doshas

    def _detect_sade_sati(
        self,
        chart,
        saturn_sign: Rashi,
        saturn_retrograde: bool
    ) -> List[DoshaResult]:
        doshas = []

        moon_pos = chart.planet_positions.get(Planet.MOON)
        if not moon_pos:
            return doshas

        moon_idx = moon_pos.sign.value
        saturn_idx = saturn_sign.value

        relative_pos = (saturn_idx - moon_idx) % 12

        if relative_pos not in [11, 0, 1]:
            return doshas

        phase_names = {
            11: 'Rising Phase',
            0: 'Peak Phase',
            1: 'Setting Phase'
        }

        phase = phase_names[relative_pos]
        duration = 2.5 if relative_pos == 0 else 1.5

        effects = [
            'Sade Sati {} active'.format(phase),
            'Financial challenges possible',
            'Health concerns',
            'Career obstacles',
            'Need for patience'
        ]

        if saturn_retrograde:
            effects.append('Retrograde Saturn intensifies effects')

        severity = 'Moderate'
        if relative_pos == 0:
            severity = 'Severe'
        elif relative_pos == 11:
            severity = 'Moderate'

        doshas.append(DoshaResult(
            name='Shani Sade Sati',
            severity=severity,
            description='Saturn in {} (Phase: {}, approx {} years)'.format(
                RASHI_NAMES[saturn_sign][1], phase, duration
            ),
            planets_involved=[Planet.SATURN],
            houses_involved=[],
            effects=effects,
            remedies=[
                'Worship Lord Hanuman on Saturdays',
                'Donate black items on Saturdays',
                'Chant Hanuman Chalisa daily',
                'Feed crows on Saturdays',
                'Visit Shani temples on Saturdays',
                'Chant Om Pram Preem Proum Sah Shanaishcharaya Namaha',
                'Light mustard oil lamp on Saturdays'
            ],
            is_present=True
        ))

        return doshas

    def format_dosha_results(self, doshas: List[DoshaResult]) -> str:
        lines = []
        lines.append('=' * 70)
        lines.append('DETECTED DOSHAS (FLAWS) IN BIRTH CHART')
        lines.append('=' * 70)

        if not doshas:
            lines.append('')
            lines.append('No significant Doshas detected in the chart.')
        else:
            for dosha in doshas:
                lines.append('')
                lines.append('=' * 70)
                lines.append('DOSHA: {}'.format(dosha.name))
                lines.append('Severity: {}'.format(dosha.severity))
                lines.append('=' * 70)
                lines.append('Description: {}'.format(dosha.description))
                lines.append('Planets: {}'.format(
                    ', '.join([PLANET_NAMES[p][1] for p in dosha.planets_involved])
                ))

                if dosha.effects:
                    lines.append('')
                    lines.append('Effects:')
                    for effect in dosha.effects:
                        lines.append('  - {}'.format(effect))

                if dosha.remedies:
                    lines.append('')
                    lines.append('Remedies:')
                    for remedy in dosha.remedies:
                        lines.append('  * {}'.format(remedy))

        lines.append('')
        lines.append('=' * 70)

        return '\n'.join(lines)
