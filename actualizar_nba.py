import os
import json
import time
import subprocess
import pandas as pd
from datetime import datetime

RAW_KEY = os.environ.get("ODDS_API_KEY", "")
ODDS_API_KEY = "".join(RAW_KEY.split())

def fetch_json(url):
    cmd = [
        "curl", "-s", "-L",
        "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "-H", "Accept: application/json",
        url
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    txt = res.stdout.strip()
    if not txt:
        return None, "Respuesta vacía"
    try:
        return json.loads(txt), "OK"
    except Exception:
        return None, f"No es JSON (inicio: {txt[:120]!r})"

def descargar_datos_nba():
    print("1. Descargando clasificación y estadísticas NBA...")
    equipos = []
    data, msg = fetch_json("https://espn.com")
    if isinstance(data, dict):
        for conf in data.get('children', []):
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
    else:
        print(f"Aviso ESPN Standings: {msg}")

    pd.DataFrame(equipos).to_csv('nba_equipos_temporada.csv', index=False)
    print(f" -> nba_equipos_temporada.csv guardado: {len(equipos)} filas.")

    print("2. Descargando lesiones oficiales...")
    lesiones = []
    data_inj, msg_inj = fetch_json("https://espn.com")
    if isinstance(data_inj, dict):
        for team_block in data_inj.get('injuries', []):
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
    else:
        print(f"Aviso ESPN Injuries: {msg_inj}")

    pd.DataFrame(lesiones).to_csv('nba_lesiones_hoy.csv', index=False)
    print(f" -> nba_lesiones_hoy.csv guardado: {len(lesiones)} filas.")

def descargar_cuotas():
    filas_partidos = []
    filas_props = []

    print("3. Descargando cuotas de partidos (The Odds API)...")
    url_p = f"https://the-odds-api.com{ODDS_API_KEY}&regions=eu,us&markets=h2h,spreads,totals&oddsFormat=decimal"
    resp, msg_o = fetch_json(url_p)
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
        print(f"Aviso Odds API: {msg_o} | Resp: {resp}")

    print("4. Descargando Player Props...")
    for event_id, nombre_partido in eventos_ids[:8]:
        url_pr = f"https://the-odds-api.com{event_id}/odds?apiKey={ODDS_API_KEY}&regions=eu,us&markets=player_points,player_rebounds,player_assists,player_threes&oddsFormat=decimal"
        r_prop, _ = fetch_json(url_pr)
        if isinstance(r_prop, dict):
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
