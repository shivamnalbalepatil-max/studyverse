"""
Single-command launcher for StudyVerse AI platform.
Checks environment, verifies database, and launches the live web server.
"""
import sys
import socket
import webbrowser
import threading
import time
from app import app
import config
import database

def open_browser():
    time.sleep(1.2)
    webbrowser.open(f"http://127.0.0.1:{config.PORT}")

def get_lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            return sock.getsockname()[0]
    except OSError:
        return None

if __name__ == "__main__":
    database.init_db()
    lan_ip = get_lan_ip()
    print("=" * 60)
    print("STUDYVERSE AI - COMMERCIAL EDTECH SAAS PLATFORM")
    print(f"This computer: http://127.0.0.1:{config.PORT}")
    if lan_ip:
        print(f"Other devices on the same Wi-Fi: http://{lan_ip}:{config.PORT}")
    else:
        print("Could not detect a Wi-Fi/LAN address for other devices.")
    print("Theme: Professional White & Sky-Blue Cognify Aesthetic")
    print("AI Engines: Google Gemini, OpenAI GPT, Claude, OpenRouter")
    print("=" * 60)
    
    # Auto-open browser
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(host=config.HOST, port=config.PORT, debug=False)
