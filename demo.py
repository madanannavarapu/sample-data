"""
Vedic Astrology System - Demo Script
====================================
Demonstrates the system with sample data (no user input needed).
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vedic_astrology import (
    BirthChart, VimshottariDasha, NakshatraCalculator,
    YogaDetector, RemediesDatabase, TransitPredictor
)
from vedic_astrology.constants import Planet, PLANET_NAMES, RASHI_NAMES


def run_demo():
    """Run a complete demo"""
    print("\n" + "=" * 70)
    print("VEDIC ASTROLOGY SYSTEM - DEMO")
    print("=" * 70)
    print("\nUsing sample birth data:")
    print("  Name: Demo Person")
    print("  Date: 15-January-1990, 10:30 AM")
    print("  Place: New Delhi, India (28.6139°N, 77.2090°E)")
    print("=" * 70)
    
    # Initialize
    chart = BirthChart(ayanamsa="lahiri")
    dasha = VimshottariDasha()
    nak_calc = NakshatraCalculator()
    yoga_detector = YogaDetector()
    remedies_db = RemediesDatabase()
    transit_predictor = TransitPredictor()
    
    # Sample birth data
    birth_datetime = datetime(1990, 1, 15, 10, 30)
    latitude = 28.6139
    longitude = 77.2090
    place_name = "New Delhi"
    
    # 1. Generate Birth Chart
    print("\n" + "=" * 70)
    print("1. BIRTH CHART (KUNDLI)")
    print("=" * 70)
    
    birth_chart = chart.generate_chart(
        birth_datetime, latitude, longitude, place_name
    )
    
    print(chart.format_chart_text(birth_chart))
    print(chart.format_chart_table(birth_chart))
    
    # 2. Nakshatra Details
    print("\n" + "=" * 70)
    print("2. NAKSHATRA ANALYSIS")
    print("=" * 70)
    
    moon_pos = birth_chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        nak_data = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)
        print("\nMoon's Nakshatra:")
        print(nak_calc.format_nakshatra_info(nak_data))
    
    # 3. Dasha Periods
    print("\n" + "=" * 70)
    print("3. VIMSHOTTARI DASHA PERIODS")
    print("=" * 70)
    
    if moon_pos:
        mahadashas = dasha.calculate_mahadashas(
            birth_datetime,
            moon_pos.longitude,
            moon_pos.nakshatra
        )
        
        print(dasha.format_dasha_periods(mahadashas, show_antardashas=True))
        
        # Current Dasha
        current_dasha = dasha.get_current_dasha(mahadashas)
        if current_dasha:
            print(f"\n{'='*70}")
            print(f"CURRENT MAHADASHA: {PLANET_NAMES[current_dasha.planet][1]}")
            print(f"Period: {current_dasha.start_date.strftime('%d-%b-%Y')} to "
                  f"{current_dasha.end_date.strftime('%d-%b-%Y')}")
            print(f"{'='*70}")
            
            current_antardasha = dasha.get_current_antardasha(current_dasha)
            if current_antardasha:
                print(f"Current Antardasha: {PLANET_NAMES[current_antardasha.antardasha_lord][1]}")
                print(f"Period: {current_antardasha.start_date.strftime('%d-%b-%Y')} to "
                      f"{current_antardasha.end_date.strftime('%d-%b-%Y')}")
    
    # 4. Yoga Detection
    print("\n" + "=" * 70)
    print("4. YOGA DETECTION")
    print("=" * 70)
    
    yogas = yoga_detector.detect_all_yogas(birth_chart)
    print(yoga_detector.format_yoga_results(yogas))
    
    # 5. Current Transits
    print("\n" + "=" * 70)
    print("5. CURRENT PLANETARY TRANSITS")
    print("=" * 70)
    
    current_transits = transit_predictor.get_current_transits(
        latitude=latitude,
        longitude=longitude
    )
    print(transit_predictor.format_transit_report(current_transits))
    
    # Sade Sati Check
    saturn_pos = birth_chart.planet_positions.get(Planet.SATURN)
    if moon_pos and saturn_pos:
        sade_sati = transit_predictor.predict_sade_sati(
            moon_pos.sign,
            saturn_pos.sign,
            saturn_pos.retrograde
        )
        print("\n" + "-" * 40)
        print("SADE SATI STATUS:")
        print("-" * 40)
        print(f"Phase: {sade_sati['phase']}")
        print(f"Description: {sade_sati['description']}")
        if sade_sati['effects']:
            print("Effects:")
            for effect in sade_sati['effects']:
                print(f"  - {effect}")
    
    # 6. Key Remedies
    print("\n" + "=" * 70)
    print("6. KEY PLANETARY REMEDIES")
    print("=" * 70)
    
    for planet in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.JUPITER, 
                   Planet.SATURN, Planet.RAHU, Planet.KETU]:
        remedy = remedies_db.get_remedy(planet)
        if remedy:
            print(f"\n{remedy.planet_name}:")
            print(f"  Day: {', '.join(remedy.days)}")
            print(f"  Gemstone: {remedy.gemstone_details.get('name', 'N/A')}")
            print(f"  Primary Mantra: {remedy.mantras[0] if remedy.mantras else 'N/A'}")
            print(f"  Primary Charity: {remedy.charities[0] if remedy.charities else 'N/A'}")
    
    print("\n" + "=" * 70)
    print("DEMO COMPLETE!")
    print("=" * 70)
    print("\nTo use interactively, run: py run_astrology.py")
    print("=" * 70)


if __name__ == "__main__":
    run_demo()
