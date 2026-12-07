import os
import time
import requests
import pandas as pd
from datetime import datetime

RAW_KEY = os.environ.get("ODDS_API_KEY", "")
ODDS_API_KEY = "".join(RAW_KEY.split())

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://espn.com",
    "Origin": "https://espn.com"
}

def descargar_datos_nba():
    print("1. Descargando clasificación y estadísticas NBA...")
    equipos = []
    try:
        url = "https://espn.com"
        r = requests.get(url, headers=BROWSER_HEADERS, timeout=20)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            resp = r.json()
            for conf in resp.get('children', []):
                for entry in conf.get('standings', {}).get('entries', []):
                    team_name = entry.get('team', {}).get('displayName', '')
                    stats = {s['name']: s.get('displayValue', '') for s in entry.get('stats', [])}
                    equipos.append({
                        'Equipo': team_name,
                        'Victorias': stats.get('wins', ''),
                        'Derrotas': stats.get('losses', ''),
                        'Pct_Victorias': stats.get('winPercent', ''),
                        'Puntos_Favor_PP': stats.get('avgPointsFor', ''),
                        'Puntos_Contra_PP': stats.get('avgPointsAgainst', ''),
                        'Diferencial': stats.get('differential', ''),
                        'Racha': stats.get('streak', ''),
                        'Ultimos_10': stats.get('Last Ten Games', '')
                    })
    except Exception as e:
        print(f"Aviso ESPN Standings: {e}")

    # Respaldo automático si ESPN bloquea la IP de GitHub (Status 202)
    if not equipos:
        try:
            url_bak = "https://thesportsdb.com"
            r_bak = requests.get(url_bak, timeout=20).json()
            for row in r_bak.get('table') or []:
                gp = max(int(row.get('intPlayed', 1) or 1), 1)
                gf = float(row.get('intGoalsFor', 0) or 0)
                ga = float(row.get('intGoalsAgainst', 0) or 0)
                equipos.append({
                    'Equipo': row.get('strTeam', ''),
                    'Victorias': row.get('intWin', ''),
                    'Derrotas': row.get('intLoss', ''),
                    'Pct_Victorias': round(int(row.get('intWin', 0) or 0) / gp, 3),
                    'Puntos_Favor_PP': round(gf / gp, 1),
                    'Puntos_Contra_PP': round(ga / gp, 1),
                    'Diferencial': round((gf - ga) / gp, 1),
                    'Racha': row.get('strForm', ''),
                    'Ultimos_10': ''
                })
        except Exception as e:
            print(f"Aviso respaldo equipos: {e}")

    pd.DataFrame(equipos).to_csv('nba_equipos_temporada.csv', index=False)
    print(f" -> nba_equipos_temporada.csv guardado: {len(equipos)} filas.")

    print("2. Descargando lesiones oficiales...")
    lesiones = []
    try:
        url_inj = "https://espn.com"
        r_inj = requests.get(url_inj, headers=BROWSER_HEADERS, timeout=20)
        if r_inj.status_code == 200 and r_inj.text.strip().startswith("{"):
            resp_inj = r_inj.json()
            for team_block in resp_inj.get('injuries', []):
                equipo = team_block.get('displayName', '')
                for item in team_block.get('injuries', []):
                    atleta = item.get('athlete', {})
                    lesiones.append({
                        'Equipo': equipo,
                        'Jugador': atleta.get('displayName', ''),
                        'Posicion': atleta.get('position', {}).get('abbreviation', ''),
                        'Estado': item.get('status', ''),
                        'Detalle': item.get('shortComment', '')
                    })
    except Exception as e:
        print(f"Aviso ESPN Injuries: {e}")

    pd.DataFrame(lesiones).to_csv('nba_lesiones_hoy.csv', index=False)
    print(f" -> nba_lesiones_hoy.csv guardado: {len(lesiones)} filas.")

def descargar_cuotas():
    filas_partidos = []
    filas_props = []

    print("3. Descargando cuotas de partidos (The Odds API)...")
    try:
        # SIN barra final después de /odds
        url_partidos = "https://the-odds-api.com"
        params = {
            "apiKey": ODDS_API_KEY,
            "regions": "eu,us",
            "markets": "h2h,spreads,totals",
            "oddsFormat": "decimal"
        }
        r = requests.get(url_partidos, params=params, timeout=25)
        print(f" -> Status Odds API: {r.status_code}")
        resp = r.json()
        eventos_ids = []

        if isinstance(resp, list):
            print(f" -> Partidos encontrados: {len(resp)}")
            for evento in resp:
                partido_str = f"{evento['away_team']} @ {evento['home_team']}"
                eventos_ids.append((evento['id'], partido_str))
                for bookie in evento.get('bookmakers', []):
                    for market in bookie.get('markets', []):
                        for outcome in market.get('outcomes', []):
                            filas_partidos.append({
                                'partido': partido_str,
                                'hora_utc': evento['commence_time'],
                                'casa': bookie['key'],
                                'mercado': market['key'],
                                'seleccion': outcome['name'],
                                'linea': outcome.get('point', ''),
                                'cuota': outcome['price']
                            })
        else:
            print("Respuesta API cuotas:", resp)

        print("4. Descargando Player Props...")
        for event_id, nombre_partido in eventos_ids[:8]:
            url_props = f"https://the-odds-api.com{event_id}/odds"
            params_p = {
                "apiKey": ODDS_API_KEY,
                "regions": "eu,us",
                "markets": "player_points,player_rebounds,player_assists,player_threes",
                "oddsFormat": "decimal"
            }
            r_prop = requests.get(url_props, params=params_p, timeout=20).json()
            for bookie in r_prop.get('bookmakers', []):
                for market in bookie.get('markets', []):
                    for outcome in market.get('outcomes', []):
                        filas_props.append({
                            'partido': nombre_partido,
                            'casa': bookie['key'],
                            'mercado': market['key'],
                            'jugador': outcome.get('description', ''),
                            'tipo': outcome['name'],
                            'linea': outcome.get('point', ''),
                            'cuota': outcome['price']
                        })
            time.sleep(0.4)
    except Exception as e:
        print(f"Error The Odds API: {e}")

    pd.DataFrame(filas_partidos).to_csv('cuotas_partidos_hoy.csv', index=False)
    print(f" -> cuotas_partidos_hoy.csv guardado: {len(filas_partidos)} filas.")

    pd.DataFrame(filas_props).to_csv('cuotas_jugadores_hoy.csv', index=False)
    print(f" -> cuotas_jugadores_hoy.csv guardado: {len(filas_props)} filas.")

if __name__ == "__main__":
    descargar_datos_nba()
    descargar_cuotas()
    with open('ultima_actualizacion.txt', 'w') as f:
        f.write(f"Actualizado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("Proceso terminado.")
