"""
Vedic Astrology System - Run Script
===================================
Simple script to run the Vedic Astrology system.
"""

import sys
import os

# Add the parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vedic_astrology.main import main

if __name__ == "__main__":
    main()
