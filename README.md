# Vedic Astrology System (Jyotish Shastra)

A comprehensive Vedic Astrology system for personal use, based on classical texts.

## Features

### 1. Birth Chart (Kundli) Generation
- Complete planetary position calculations
- Sidereal zodiac with Lahiri ayanamsa
- House positions and significations
- Visual chart representation

### 2. Vimshottari Dasha System
- 120-year cycle calculation
- Mahadasha, Antardasha, and Pratyantardasha
- Current dasha identification
- Balance at birth calculation

### 3. Nakshatra Analysis
- 27 Nakshatra calculations
- Pada (quarter) identification
- Nakshatra lords and significations
- Compatibility analysis

### 4. Yoga Detection
- Raja Yoga (power and authority)
- Dhana Yoga (wealth)
- Maha Purusha Yoga (greatness)
- Gaja Kesari Yoga (wisdom)
- Kalasarpa Yoga (karmic patterns)
- And many more...

### 5. Planetary Remedies
- Gemstone recommendations
- Mantras for each planet
- Charities and donations
- Rituals and worship
- Colors, numbers, and days

### 6. Transit Predictions
- Current planetary positions
- Sade Sati analysis
- Jupiter transit effects
- Rahu/Ketu transit guidance

## Classical Texts Referenced

- **Brihat Parashara Hora Shastra (BPHS)** - Primary source for natal astrology
- **Brihat Jataka** - Planetary combinations
- **Saravali** - Yogas and their effects
- **Phaladeepika** - Predictive techniques
- **Surya Siddhanta** - Astronomical calculations
- **Jaimini Sutras** - Alternative predictive system
- **Vedanga Jyotisha** - Vedic astronomical calculations

## Installation

### Prerequisites
- Python 3.7 or higher
- No external dependencies required (works without Swiss Ephemeris)

### Setup
1. Clone or download this project
2. Navigate to the project directory
3. (Optional) Install Swiss Ephemeris for accurate calculations:
   ```bash
   pip install pyswisseph
   ```

## Usage

### Quick Start
```bash
python run_astrology.py
```

### Using as a Library
```python
from vedic_astrology import BirthChart, VimshottariDasha, YogaDetector
from datetime import datetime

# Create chart
chart = BirthChart()
birth_chart = chart.generate_chart(
    birth_datetime=datetime(1990, 1, 15, 10, 30),
    latitude=28.6139,   # Delhi
    longitude=77.2090,
    place_name="Delhi"
)

# Print chart
print(chart.format_chart_text(birth_chart))

# Calculate Dasha
dasha = VimshottariDasha()
moon_pos = birth_chart.planet_positions[Planet.MOON]
mahadashas = dasha.calculate_mahadashas(
    birth_chart.birth_datetime,
    moon_pos.longitude,
    moon_pos.nakshatra
)
print(dasha.format_dasha_periods(mahadashas))

# Detect Yogas
yoga_detector = YogaDetector()
yogas = yoga_detector.detect_all_yogas(birth_chart)
print(yoga_detector.format_yoga_results(yogas))
```

## Project Structure

```
vedic_astrology/
├── __init__.py         # Package initialization
├── constants.py        # All astrological constants
├── calculations.py     # Planetary position calculations
├── charts.py          # Birth chart generation
├── dasha.py           # Vimshottari Dasha system
├── nakshatras.py      # Nakshatra calculations
├── yogas.py           # Yoga detection
├── remedies.py        # Remedies database
├── transits.py        # Transit predictions
├── main.py            # CLI interface
└── requirements.txt   # Dependencies
```

## Features in Detail

### Planetary Calculations
- Uses Swiss Ephemeris when available (most accurate)
- Falls back to approximate calculations when not available
- Supports Lahiri, Raman, and KP ayanamsa
- Calculates retrograde motion

### Birth Chart
- North Indian style representation
- House-wise planet placement
- Conjunction and opposition detection
- Planet strength calculation

### Dasha System
- Complete 120-year Vimshottari cycle
- Antardasha and Pratyantardasha
- Current dasha identification
- Duration calculation based on Moon's Nakshatra

### Yoga Detection
Based on BPHS principles:
- Raja Yoga: Kendra-Trikona lord combinations
- Dhana Yoga: Wealth-producing combinations
- Maha Purusha Yoga: Planet in own/exaltation sign in Kendra
- Gaja Kesari Yoga: Jupiter-Moon relationship
- And many more...

### Remedies
Complete remedy database for all 9 planets:
- **Sun**: Ruby, wheat donations, Surya Namaskar
- **Moon**: Pearl, rice donations, Lord Shiva worship
- **Mars**: Red Coral, red lentils, Hanuman Chalisa
- **Mercury**: Emerald, green donations, Vishnu worship
- **Jupiter**: Yellow Sapphire, yellow donations, Vishnu temples
- **Venus**: Diamond, white sweets, Lakshmi worship
- **Saturn**: Blue Sapphire, black sesame, Hanuman worship
- **Rahu**: Hessonite, blue donations, Durga worship
- **Ketu**: Cat's Eye, grey donations, Ganesha worship

## Accuracy Notes

- **With Swiss Ephemeris**: Highly accurate planetary positions
- **Without Swiss Ephemeris**: Approximate positions (for learning/demonstration)
- Ayanamsa: Lahiri (Chitrapaksha) by default
- Calculations based on sidereal zodiac

## Limitations

This is a personal-use system. For professional use:
- Verify calculations with multiple sources
- Consult classical texts for interpretation
- Consider local traditions and practices

## Contributing

This is a personal project. Feel free to:
- Fork and modify for your use
- Add new yogas or remedies
- Improve calculations
- Add more classical text references

## License

Free for personal, non-commercial use.

## Disclaimer

This system is for educational and personal use only. Astrology should be used as a guide, not as the sole basis for important life decisions. Always consult qualified professionals for medical, financial, or legal advice.

## Acknowledgments

- Based on classical Vedic texts
- Inspired by traditional Jyotish Shastra
- Uses Swiss Ephemeris for accurate calculations

---

**May the planets guide you well!**
