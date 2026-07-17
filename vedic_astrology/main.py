"""
Vedic Astrology CLI
===================
Command-line interface for the complete Vedic Astrology system.
"""

import sys
from datetime import datetime, timedelta
from typing import Optional

from .charts import BirthChart
from .dasha import VimshottariDasha
from .nakshatras import NakshatraCalculator
from .yogas import YogaDetector
from .remedies import RemediesDatabase
from .transits import TransitPredictor
from .divisional_charts import DivisionalChartCalculator
from .doshas import DoshaDetector
from .muhurat import MuhuratCalculator
from .predictions import LifePredictor
from .constants import Planet, Rashi, House, PLANET_NAMES, RASHI_NAMES


def get_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default"""
    if default:
        user_input = input(f"{prompt} [{default}]: ").strip()
        return user_input if user_input else default
    else:
        return input(f"{prompt}: ").strip()


def get_float(prompt: str, default: Optional[float] = None) -> float:
    """Get float input"""
    while True:
        try:
            value = get_input(prompt, str(default) if default else None)
            return float(value)
        except ValueError:
            print("Please enter a valid number.")


def get_int(prompt: str, default: Optional[int] = None) -> int:
    """Get integer input"""
    while True:
        try:
            value = get_input(prompt, str(default) if default else None)
            return int(value)
        except ValueError:
            print("Please enter a valid integer.")


def get_datetime_input() -> datetime:
    """Get date and time input from user"""
    print("\nEnter birth details:")
    print("-" * 40)
    
    year = get_int("Year (e.g., 1990)")
    month = get_int("Month (1-12)")
    day = get_int("Day (1-31)")
    hour = get_int("Hour (0-23)", 12)
    minute = get_int("Minute (0-59)", 0)
    
    try:
        return datetime(year, month, day, hour, minute)
    except ValueError:
        print("Invalid date. Using current time.")
        return datetime.now()


def get_location_input() -> tuple:
    """Get location input from user"""
    print("\nEnter birth location:")
    print("-" * 40)
    
    place_name = get_input("Place name", "Unknown")
    latitude = get_float("Latitude (e.g., 28.6139 for Delhi)", 28.6139)
    longitude = get_float("Longitude (e.g., 77.2090 for Delhi)", 77.2090)
    
    return place_name, latitude, longitude


def display_menu():
    """Display main menu"""
    print("\n" + "=" * 70)
    print("VEDIC ASTROLOGY SYSTEM - COMPLETE")
    print("=" * 70)
    print("\n1.  Generate Birth Chart (Kundli)")
    print("2.  View Divisional Charts (D9, D10, etc.)")
    print("3.  View Dasha Periods (Mahadasha/Antardasha)")
    print("4.  View Nakshatra Details")
    print("5.  Detect Yogas (Strengths)")
    print("6.  Detect Doshas (Challenges)")
    print("7.  View Current Transits (Gochar)")
    print("8.  Life Predictions (Career/Marriage/Health/Finance)")
    print("9.  Check Auspicious Date (Muhurat)")
    print("10. View Remedies (Mantras/Gemstones/Charity)")
    print("11. View Complete Report (All-in-One)")
    print("12. Ask Specific Question")
    print("13. Exit")
    print("\n" + "=" * 70)


def generate_birth_chart(chart: BirthChart):
    """Generate and display birth chart"""
    print("\n" + "=" * 70)
    print("GENERATING BIRTH CHART")
    print("=" * 70)
    
    birth_datetime = get_datetime_input()
    place_name, latitude, longitude = get_location_input()
    
    print("\nCalculating planetary positions...")
    
    birth_chart = chart.generate_chart(
        birth_datetime, latitude, longitude, place_name
    )
    
    print("\n" + chart.format_chart_text(birth_chart))
    print(chart.format_chart_table(birth_chart))
    
    return birth_chart


def view_divisional_charts(chart_data=None):
    """View divisional charts"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("DIVISIONAL CHARTS (VARGA CHAKRAS)")
    print("=" * 70)
    
    print("\nAvailable Divisional Charts:")
    print("1.  D9  - Navamsha (Marriage & Fortune)")
    print("2.  D10 - Dashamsha (Career)")
    print("3.  D12 - Dwadashamsha (Parents)")
    print("4.  D16 - Shodashamsha (Vehicles)")
    print("5.  D20 - Vimshamsha (Spiritual)")
    print("6.  D24 - Chaturvimshamsha (Education)")
    print("7.  D27 - Saptavimshamsha (Strength)")
    print("8.  D30 - Trimshamsha (Obstacles)")
    print("9.  View All Charts")
    print("0.  Back to Main Menu")
    
    choice = get_int("Enter your choice", 9)
    
    calculator = DivisionalChartCalculator(chart_data._calculator if hasattr(chart_data, '_calculator') else None)
    
    # Calculate all divisional charts
    all_charts = calculator.calculate_all_divisional_charts(
        chart_data.planet_positions,
        chart_data.ascendant.longitude
    )
    
    chart_map = {
        1: 9, 2: 10, 3: 12, 4: 16, 5: 20, 6: 24, 7: 27, 8: 30
    }
    
    if choice == 0:
        return
    elif choice == 9:
        print(calculator.format_all_charts(all_charts))
    elif choice in chart_map:
        from .constants import DivisionalChart
        chart_num = chart_map[choice]
        for ct, chart_data_div in all_charts.items():
            if chart_data_div.chart_number == chart_num:
                print(calculator.format_divisional_chart(chart_data_div))
                break
    else:
        print("Invalid choice.")


def view_dasha_periods(dasha: VimshottariDasha, chart_data=None):
    """View Dasha periods"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("VIMSHOTTARI DASHA PERIODS")
    print("=" * 70)
    
    # Get Moon's Nakshatra
    moon_pos = chart_data.planet_positions.get(Planet.MOON)
    if not moon_pos:
        print("Moon position not found.")
        return
    
    # Calculate Mahadashas
    mahadashas = dasha.calculate_mahadashas(
        chart_data.birth_datetime,
        moon_pos.longitude,
        moon_pos.nakshatra
    )
    
    print("\n1. View Mahadasha only")
    print("2. View Mahadasha + Antardasha")
    print("3. View Current Dasha Period")
    
    choice = get_int("Enter choice", 3)
    
    if choice == 1:
        print(dasha.format_dasha_periods(mahadashas, show_antardashas=False))
    elif choice == 2:
        print(dasha.format_dasha_periods(mahadashas, show_antardashas=True))
    elif choice == 3:
        current_dasha = dasha.get_current_dasha(mahadashas)
        if current_dasha:
            print(f"\nCurrent Mahadasha: {PLANET_NAMES[current_dasha.planet][1]}")
            print(f"Period: {current_dasha.start_date.strftime('%Y-%m-%d')} to "
                  f"{current_dasha.end_date.strftime('%Y-%m-%d')}")
            
            # Show Antardasha
            current_antardasha = dasha.get_current_antardasha(current_dasha)
            if current_antardasha:
                print(f"Current Antardasha: {PLANET_NAMES[current_antardasha.antardasha_lord][1]}")
                print(f"Period: {current_antardasha.start_date.strftime('%Y-%m-%d')} to "
                      f"{current_antardasha.end_date.strftime('%Y-%m-%d')}")
                
                # Show Pratyantardasha
                current_pratyantardasha = dasha.get_current_pratyantardasha(current_antardasha)
                if current_pratyantardasha:
                    print(f"Current Pratyantardasha: {PLANET_NAMES[current_pratyantardasha.pratyantardasha_lord][1]}")
                    print(f"Period: {current_pratyantardasha.start_date.strftime('%Y-%m-%d')} to "
                          f"{current_pratyantardasha.end_date.strftime('%Y-%m-%d')}")


def view_nakshatra_details(nak_calc: NakshatraCalculator, chart_data=None):
    """View Nakshatra details"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("NAKSHATRA DETAILS")
    print("=" * 70)
    
    # Moon's Nakshatra
    moon_pos = chart_data.planet_positions.get(Planet.MOON)
    if moon_pos:
        nak_data = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)
        print("\nMoon's Nakshatra:")
        print(nak_calc.format_nakshatra_info(nak_data))
    
    # Lagna Nakshatra
    if chart_data.ascendant:
        nak_data = nak_calc.get_nakshatra_from_longitude(chart_data.ascendant.longitude)
        print("\nLagna Nakshatra:")
        print(nak_calc.format_nakshatra_info(nak_data))


def detect_yogas(yoga_detector: YogaDetector, chart_data=None):
    """Detect and display Yogas"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("YOGA DETECTION (STRENGTHS)")
    print("=" * 70)
    
    yogas = yoga_detector.detect_all_yogas(chart_data)
    print(yoga_detector.format_yoga_results(yogas))


def detect_doshas(dosha_detector: DoshaDetector, chart_data=None):
    """Detect and display Doshas"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("DOSHA DETECTION (CHALLENGES)")
    print("=" * 70)
    
    # Get Saturn's current position for Sade Sati check
    saturn_pos = chart_data.planet_positions.get(Planet.SATURN)
    
    doshas = dosha_detector.detect_all_doshas(
        chart_data,
        saturn_sign=saturn_pos.sign if saturn_pos else None,
        saturn_retrograde=saturn_pos.retrograde if saturn_pos else False
    )
    
    print(dosha_detector.format_dosha_results(doshas))


def view_transits(transit_predictor: TransitPredictor, chart_data=None):
    """View current transits"""
    print("\n" + "=" * 70)
    print("CURRENT PLANETARY TRANSITS (GOCHAR)")
    print("=" * 70)
    
    latitude = 28.6139  # Default Delhi
    longitude = 77.2090
    
    if chart_data:
        latitude = chart_data.latitude
        longitude = chart_data.longitude
    
    current_transits = transit_predictor.get_current_transits(
        latitude=latitude,
        longitude=longitude
    )
    
    print(transit_predictor.format_transit_report(current_transits))
    
    # Show Sade Sati if chart available
    if chart_data:
        moon_pos = chart_data.planet_positions.get(Planet.MOON)
        saturn_pos = chart_data.planet_positions.get(Planet.SATURN)
        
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
            
            # Ashtama Shani
            ashtama_shani = transit_predictor.predict_ashtama_shani(
                chart_data.ascendant.sign,
                saturn_pos.sign
            )
            
            if ashtama_shani.get('active'):
                print("\n" + "-" * 40)
                print("ASHTAMA SHANI:")
                print("-" * 40)
                print(f"Phase: {ashtama_shani['phase']}")
                print(f"Description: {ashtama_shani['description']}")
                if ashtama_shani.get('effects'):
                    print("Effects:")
                    for effect in ashtama_shani['effects']:
                        print(f"  - {effect}")


def view_life_predictions(life_predictor: LifePredictor, chart_data=None):
    """View life predictions"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("LIFE PREDICTIONS")
    print("=" * 70)
    
    print("\n1. Career Prediction")
    print("2. Marriage Prediction")
    print("3. Health Prediction")
    print("4. Finance Prediction")
    print("5. View All Predictions")
    print("0. Back to Main Menu")
    
    choice = get_int("Enter your choice", 5)
    
    if choice == 0:
        return
    elif choice == 1:
        career = life_predictor.predict_career(chart_data)
        print(life_predictor.format_life_prediction(career))
    elif choice == 2:
        marriage = life_predictor.predict_marriage(chart_data)
        print(life_predictor.format_life_prediction(marriage))
    elif choice == 3:
        health = life_predictor.predict_health(chart_data)
        print(life_predictor.format_life_prediction(health))
    elif choice == 4:
        finance = life_predictor.predict_finance(chart_data)
        print(life_predictor.format_life_prediction(finance))
    elif choice == 5:
        print(life_predictor.format_complete_life_report(chart_data))


def check_muhurat(muhurat_calc: MuhuratCalculator):
    """Check auspicious dates"""
    print("\n" + "=" * 70)
    print("MUHURAT (AUSPICIOUS TIMING)")
    print("=" * 70)
    
    print("\n1. Check specific date")
    print("2. Find auspicious dates for event")
    print("3. View Muhurat Guide")
    print("0. Back to Main Menu")
    
    choice = get_int("Enter your choice", 1)
    
    if choice == 0:
        return
    elif choice == 1:
        print("\nEnter date to check:")
        year = get_int("Year")
        month = get_int("Month")
        day = get_int("Day")
        
        try:
            check_date = datetime(year, month, day)
        except ValueError:
            print("Invalid date.")
            return
        
        print("\nEvent types:")
        print("1. Marriage")
        print("2. Housewarming")
        print("3. Travel")
        print("4. Business")
        print("5. Education")
        print("6. Vehicle Purchase")
        print("7. Property Purchase")
        print("8. Starting New Work")
        
        event_choice = get_int("Enter event type", 1)
        event_types = {
            1: "marriage", 2: "housewarming", 3: "travel",
            4: "business", 5: "education", 6: "vehicle_purchase",
            7: "property_purchase", 8: "starting_new_work"
        }
        
        event_type = event_types.get(event_choice, "starting_new_work")
        
        # Check auspiciousness
        result = muhurat_calc.check_auspiciousness(check_date, event_type)
        
        print(f"\n{'='*70}")
        print(f"AUSPICIOUSNESS CHECK FOR {check_date.strftime('%A, %d %B %Y')}")
        print(f"{'='*70}")
        print(f"Event: {event_type.title()}")
        print(f"Score: {result.score}/100 ({result.overall_quality})")
        
        print("\nFactors:")
        for factor, value in result.factors.items():
            print(f"  {factor.title()}: {value}")
        
        if result.muhurat_windows:
            print("\nAuspicious Windows:")
            for window in result.muhurat_windows[:5]:
                print(f"  {window.start_time.strftime('%H:%M')} - "
                      f"{window.end_time.strftime('%H:%M')} "
                      f"({window.quality})")
        
        if result.notes:
            print("\nNotes:")
            for note in result.notes:
                print(f"  - {note}")
    
    elif choice == 2:
        print("\nEnter start date:")
        year = get_int("Year")
        month = get_int("Month")
        day = get_int("Day")
        
        try:
            start_date = datetime(year, month, day)
        except ValueError:
            print("Invalid date.")
            return
        
        days_to_check = get_int("How many days to check?", 30)
        
        print("\nEvent types:")
        print("1. Marriage")
        print("2. Housewarming")
        print("3. Travel")
        print("4. Business")
        print("5. Education")
        
        event_choice = get_int("Enter event type", 1)
        event_types = {
            1: "marriage", 2: "housewarming", 3: "travel",
            4: "business", 5: "education"
        }
        
        event_type = event_types.get(event_choice, "marriage")
        
        print(f"\nFinding auspicious dates for {event_type}...")
        
        auspicious_dates = muhurat_calc.find_auspicious_dates(
            start_date, days_to_check, event_type
        )
        
        print(muhurat_calc.format_muhurat_report(auspicious_dates, event_type))
    
    elif choice == 3:
        print(muhurat_calc.format_muhurat_guide())


def view_remedies(remedies_db: RemediesDatabase, chart_data=None):
    """View planetary remedies"""
    print("\n" + "=" * 70)
    print("PLANETARY REMEDIES (UPAY)")
    print("=" * 70)
    
    print("\nSelect a planet:")
    print("1. Sun")
    print("2. Moon")
    print("3. Mars")
    print("4. Mercury")
    print("5. Jupiter")
    print("6. Venus")
    print("7. Saturn")
    print("8. Rahu")
    print("9. Ketu")
    print("0. View All Planets Summary")
    
    choice = get_int("Enter choice", 0)
    
    planet_map = {
        1: Planet.SUN, 2: Planet.MOON, 3: Planet.MARS,
        4: Planet.MERCURY, 5: Planet.JUPITER, 6: Planet.VENUS,
        7: Planet.SATURN, 8: Planet.RAHU, 9: Planet.KETU
    }
    
    if choice == 0:
        print(remedies_db.get_all_remedies_summary())
    elif choice in planet_map:
        planet = planet_map[choice]
        print(remedies_db.format_remedy_report(planet))
    else:
        print("Invalid choice.")


def ask_specific_question(chart_data=None):
    """Handle specific questions about career, marriage, health, finance"""
    if chart_data is None:
        print("\nPlease generate a birth chart first (Option 1).")
        return
    
    print("\n" + "=" * 70)
    print("ASK A SPECIFIC QUESTION")
    print("=" * 70)
    
    print("\nQuestion Categories:")
    print("1. Career: 'Which field suits me?' 'When will I get promotion?'")
    print("2. Marriage: 'When will I marry?' 'Is there Mangal Dosha?'")
    print("3. Health: 'Are there risks for specific diseases?'")
    print("4. Finance: 'Will I gain wealth?' 'When to invest?'")
    print("0. Back to Main Menu")
    
    choice = get_int("Enter category", 0)
    
    if choice == 0:
        return
    
    from .predictions import LifePredictor
    predictor = LifePredictor()
    
    if choice == 1:
        career = predictor.predict_career(chart_data)
        print(predictor.format_life_prediction(career))
    elif choice == 2:
        marriage = predictor.predict_marriage(chart_data)
        print(predictor.format_life_prediction(marriage))
    elif choice == 3:
        health = predictor.predict_health(chart_data)
        print(predictor.format_life_prediction(health))
    elif choice == 4:
        finance = predictor.predict_finance(chart_data)
        print(predictor.format_life_prediction(finance))


def view_complete_report(chart: BirthChart, dasha: VimshottariDasha,
                        nak_calc: NakshatraCalculator, yoga_detector: YogaDetector,
                        remedies_db: RemediesDatabase, transit_predictor: TransitPredictor,
                        divisional_calc: DivisionalChartCalculator,
                        dosha_detector: DoshaDetector, life_predictor: LifePredictor):
    """View complete astrological report"""
    print("\n" + "=" * 70)
    print("COMPLETE VEDIC ASTROLOGY REPORT")
    print("=" * 70)
    
    # Generate chart
    birth_datetime = get_datetime_input()
    place_name, latitude, longitude = get_location_input()
    
    print("\nGenerating complete report...")
    
    # Generate chart
    birth_chart = chart.generate_chart(
        birth_datetime, latitude, longitude, place_name
    )
    
    # Print birth chart
    print("\n" + chart.format_chart_text(birth_chart))
    print(chart.format_chart_table(birth_chart))
    
    # Divisional Charts
    print("\nCalculating divisional charts...")
    all_charts = divisional_calc.calculate_all_divisional_charts(
        birth_chart.planet_positions,
        birth_chart.ascendant.longitude
    )
    print(divisional_calc.format_all_charts(all_charts))
    
    # Dasha periods
    moon_pos = birth_chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        mahadashas = dasha.calculate_mahadashas(
            birth_datetime,
            moon_pos.longitude,
            moon_pos.nakshatra
        )
        print("\n" + dasha.format_dasha_periods(mahadashas, show_antardashas=True))
        
        # Current Dasha
        current_dasha = dasha.get_current_dasha(mahadashas)
        if current_dasha:
            print(f"\nCurrent Mahadasha: {PLANET_NAMES[current_dasha.planet][1]}")
            current_antardasha = dasha.get_current_antardasha(current_dasha)
            if current_antardasha:
                print(f"Current Antardasha: {PLANET_NAMES[current_antardasha.antardasha_lord][1]}")
    
    # Yogas
    yogas = yoga_detector.detect_all_yogas(birth_chart)
    print("\n" + yoga_detector.format_yoga_results(yogas))
    
    # Doshas
    saturn_pos = birth_chart.planet_positions.get(Planet.SATURN)
    doshas = dosha_detector.detect_all_doshas(
        birth_chart,
        saturn_sign=saturn_pos.sign if saturn_pos else None,
        saturn_retrograde=saturn_pos.retrograde if saturn_pos else False
    )
    print("\n" + dosha_detector.format_dosha_results(doshas))
    
    # Current transits
    current_transits = transit_predictor.get_current_transits(
        latitude=latitude,
        longitude=longitude
    )
    print("\n" + transit_predictor.format_transit_report(current_transits))
    
    # Life Predictions
    print(life_predictor.format_complete_life_report(birth_chart))
    
    # Key remedies
    print("\n" + "=" * 70)
    print("KEY REMEDIES")
    print("=" * 70)
    
    for planet in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.JUPITER, 
                   Planet.SATURN]:
        remedy = remedies_db.get_remedy(planet)
        if remedy:
            print(f"\n{remedy.planet_name}:")
            print(f"  Day: {', '.join(remedy.days)}")
            print(f"  Gemstone: {remedy.gemstone_details.get('name', 'N/A')}")
            print(f"  Mantra: {remedy.mantras[0] if remedy.mantras else 'N/A'}")


def main():
    """Main function"""
    print("\n" + "=" * 70)
    print("WELCOME TO VEDIC ASTROLOGY SYSTEM - COMPLETE")
    print("=" * 70)
    print("\nBased on classical texts:")
    print("- Brihat Parashara Hora Shastra (BPHS)")
    print("- Brihat Jataka")
    print("- Saravali")
    print("- Phaladeepika")
    print("- Surya Siddhanta")
    print("- Jaimini Sutras")
    print("\n" + "=" * 70)
    
    # Initialize components
    chart = BirthChart()
    dasha = VimshottariDasha()
    nak_calc = NakshatraCalculator()
    yoga_detector = YogaDetector()
    remedies_db = RemediesDatabase()
    transit_predictor = TransitPredictor()
    divisional_calc = DivisionalChartCalculator(chart.calculator)
    dosha_detector = DoshaDetector()
    muhurat_calc = MuhuratCalculator()
    life_predictor = LifePredictor()
    
    chart_data = None
    
    while True:
        display_menu()
        choice = get_int("Enter your choice", 13)
        
        if choice == 1:
            chart_data = generate_birth_chart(chart)
        elif choice == 2:
            view_divisional_charts(chart_data)
        elif choice == 3:
            view_dasha_periods(dasha, chart_data)
        elif choice == 4:
            view_nakshatra_details(nak_calc, chart_data)
        elif choice == 5:
            detect_yogas(yoga_detector, chart_data)
        elif choice == 6:
            detect_doshas(dosha_detector, chart_data)
        elif choice == 7:
            view_transits(transit_predictor, chart_data)
        elif choice == 8:
            view_life_predictions(life_predictor, chart_data)
        elif choice == 9:
            check_muhurat(muhurat_calc)
        elif choice == 10:
            view_remedies(remedies_db, chart_data)
        elif choice == 11:
            view_complete_report(
                chart, dasha, nak_calc, yoga_detector, 
                remedies_db, transit_predictor,
                divisional_calc, dosha_detector, life_predictor
            )
        elif choice == 12:
            ask_specific_question(chart_data)
        elif choice == 13:
            print("\nThank you for using Vedic Astrology System!")
            print("May the planets guide you well!")
            sys.exit(0)
        else:
            print("\nInvalid choice. Please try again.")


if __name__ == "__main__":
    main()
