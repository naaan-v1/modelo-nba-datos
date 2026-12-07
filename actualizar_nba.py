import os
import time
import requests
import pandas as pd
from datetime import datetime

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

def descargar_datos_espn():
    print("1. Descargando clasificación, ritmos y estadísticas NBA desde ESPN...")
    try:
        url = "https://espn.com"
        resp = requests.get(url, timeout=20).json()
        equipos = []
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
        pd.DataFrame(equipos).to_csv('nba_equipos_temporada.csv', index=False)
        print(f" -> {len(equipos)} equipos guardados correctamente.")
    except Exception as e:
        print(f"Aviso en ESPN Standings: {e}")

    print("2. Descargando calendario y lesiones/bajas oficiales desde ESPN...")
    try:
        url_inj = "https://espn.com"
        resp_inj = requests.get(url_inj, timeout=20).json()
        lesiones = []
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
        pd.DataFrame(lesiones).to_csv('nba_lesiones_hoy.csv', index=False)
        print(f" -> {len(lesiones)} registros de lesiones guardados.")
    except Exception as e:
        print(f"Aviso en ESPN Injuries: {e}")

def descargar_cuotas_bet365():
    if not ODDS_API_KEY:
        print("ERROR: No se detectó ODDS_API_KEY en los Secrets de GitHub.")
        return

    print("3. Descargando cuotas de partidos (Bet365 y Pinnacle)...")
    try:
        url_partidos = f"https://the-odds-api.com{ODDS_API_KEY}&regions=eu,uk&markets=h2h,spreads,totals&bookmakers=bet365,pinnacle"
        resp = requests.get(url_partidos, timeout=25).json()
        
        filas_partidos = []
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
            print("Respuesta inesperada de The Odds API:", resp)

        pd.DataFrame(filas_partidos).to_csv('cuotas_partidos_hoy.csv', index=False)
        print(f" -> {len(filas_partidos)} cuotas de partidos guardadas.")

        print("4. Descargando Player Props de Bet365...")
        filas_props = []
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
        pd.DataFrame(filas_props).to_csv('cuotas_jugadores_hoy.csv', index=False)
        print(f" -> {len(filas_props)} player props guardados.")
    except Exception as e:
        print(f"Aviso en The Odds API: {e}")

if __name__ == "__main__":
    descargar_datos_espn()
    descargar_cuotas_bet365()
    with open('ultima_actualizacion.txt', 'w') as f:
        f.write(f"Actualizado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("Proceso terminado.")
