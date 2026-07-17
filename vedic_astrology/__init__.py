"""
Vedic Astrology System
======================
A comprehensive Jyotish Shastra implementation for personal use.

Based on classical texts:
- Brihat Parashara Hora Shastra (BPHS)
- Brihat Jataka
- Saravali
- Phaladeepika
- Surya Siddhanta
- Jaimini Sutras

Author: Personal Use
License: Free for non-commercial use
"""

__version__ = "2.0.0"
__author__ = "Personal Use"

from .calculations import PlanetaryCalculator
from .charts import BirthChart, Kundli
from .dasha import VimshottariDasha
from .nakshatras import NakshatraCalculator
from .yogas import YogaDetector
from .remedies import RemediesDatabase
from .transits import TransitPredictor
from .divisional_charts import DivisionalChartCalculator
from .doshas import DoshaDetector
from .muhurat import MuhuratCalculator
from .predictions import LifePredictor

__all__ = [
    "PlanetaryCalculator",
    "BirthChart",
    "Kundli",
    "VimshottariDasha",
    "NakshatraCalculator",
    "YogaDetector",
    "RemediesDatabase",
    "TransitPredictor",
    "DivisionalChartCalculator",
    "DoshaDetector",
    "MuhuratCalculator",
    "LifePredictor",
]
