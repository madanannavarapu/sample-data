"""
Vedic Astrology Web UI - Startup Script
=======================================
Launches the web application in your default browser.
"""

import sys
import os
import webbrowser
import threading
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def open_browser():
    """Open browser after server starts"""
    time.sleep(2)
    webbrowser.open('http://localhost:5000')

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("VEDIC ASTROLOGY - WEB UI")
    print("=" * 60)
    print("\nStarting server...")
    print("Your browser will open automatically.")
    print("If not, visit: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server.")
    print("=" * 60 + "\n")
    
    # Open browser in a thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Import and run Flask app
    from vedic_astrology.web.app import app
    app.run(debug=False, port=5000)
