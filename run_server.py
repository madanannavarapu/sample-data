import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vedic_astrology.web.app import app
app.run(debug=False, host='127.0.0.1', port=5000)
