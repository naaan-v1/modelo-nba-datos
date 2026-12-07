import os
import time
import requests
import pandas as pd
from datetime import datetime

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()

def descargar_datos_espn():
    print("1. Descargando clasificación y estadísticas NBA desde ESPN...")
    equipos = []
    try:
        url = "https://espn.com"
        resp = requests.get(url, timeout=20).json()
        for conf in resp.get('children', []):
            for entry in conf.get('standings', {}).get('entries', []):
                team_name = entry['team']['displayName']
                stats = {s['name']: s['displayValue'] for s in entry.get('stats', [])}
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
        print(f"Error en ESPN Standings: {e}")

    pd.DataFrame(equipos).to_csv('nba_equipos_temporada.csv', index=False)
    print(f" -> nba_equipos_temporada.csv creado con {len(equipos)} filas.")

    print("2. Descargando lesiones oficiales desde ESPN...")
    lesiones = []
    try:
        url_inj = "https://espn.com"
        resp_inj = requests.get(url_inj, timeout=20).json()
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
        print(f"Error en ESPN Injuries: {e}")

    pd.DataFrame(lesiones).to_csv('nba_lesiones_hoy.csv', index=False)
    print(f" -> nba_lesiones_hoy.csv creado con {len(lesiones)} filas.")

def descargar_cuotas_bet365():
    filas_partidos = []
    filas_props = []

    if not ODDS_API_KEY:
        print("AVISO: No se encontró ODDS_API_KEY en Secrets.")
    else:
        print("3. Descargando cuotas de partidos (Bet365 y Pinnacle)...")
        try:
            url_partidos = f"https://the-odds-api.com{ODDS_API_KEY}&regions=eu,uk&markets=h2h,spreads,totals&bookmakers=bet365,pinnacle"
            resp = requests.get(url_partidos, timeout=25).json()
            eventos_ids = []

            if isinstance(resp, list):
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

            print("4. Descargando Player Props de Bet365...")
            mercados_props = "player_points,player_rebounds,player_assists,player_threes"
            for event_id, nombre_partido in eventos_ids[:10]:
                url_props = f"https://the-odds-api.com{event_id}/odds?apiKey={ODDS_API_KEY}&regions=eu,uk&markets={mercados_props}&bookmakers=bet365"
                r_prop = requests.get(url_props, timeout=20).json()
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
            print(f"Error en The Odds API: {e}")

    pd.DataFrame(filas_partidos).to_csv('cuotas_partidos_hoy.csv', index=False)
    print(f" -> cuotas_partidos_hoy.csv creado con {len(filas_partidos)} filas.")

    pd.DataFrame(filas_props).to_csv('cuotas_jugadores_hoy.csv', index=False)
    print(f" -> cuotas_jugadores_hoy.csv creado con {len(filas_props)} filas.")

if __name__ == "__main__":
    descargar_datos_espn()
    descargar_cuotas_bet365()
    with open('ultima_actualizacion.txt', 'w') as f:
        f.write(f"Actualizado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("Proceso terminado con éxito.")
