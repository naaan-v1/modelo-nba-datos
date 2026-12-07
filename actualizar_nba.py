import os
import requests
import pandas as pd
from datetime import datetime

RAW_KEY = os.environ.get("ODDS_API_KEY", "")
ODDS_API_KEY = "".join(RAW_KEY.split())

HEADERS = {
    "User-Agent": "curl/8.5.0",
    "Accept": "*/*"
}

def test_conexion():
    print("--- DIAGNÓSTICO DE CONEXIÓN ---")
    print("Longitud ODDS_API_KEY:", len(ODDS_API_KEY))

    urls = {
        "ESPN_Standings": ("https://espn.com", {}),
        "ESPN_Injuries": ("https://espn.com", {}),
        "Odds_API": ("https://the-odds-api.com", {
            "apiKey": ODDS_API_KEY,
            "regions": "eu,us",
            "markets": "h2h,spreads,totals",
            "oddsFormat": "decimal"
        })
    }

    for nombre, (url, params) in urls.items():
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=20)
            print(f"[{nombre}] Status: {r.status_code} | Len: {len(r.text)} | Inicio: {r.text[:180]!r}")
        except Exception as e:
            print(f"[{nombre}] Excepción: {e}")

if __name__ == "__main__":
    test_conexion()
    with open('ultima_actualizacion.txt', 'w') as f:
        f.write(f"Test el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC")
