import os
import time
import requests
import pandas as pd
from datetime import datetime

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
}

def descargar_stats_nba():
    print("1. Descargando estadísticas avanzadas de equipos (Basketball-Reference 2026-27)...")
    url_teams = "https://basketball-reference.com"
    resp_t = requests.get(url_teams, headers=HEADERS, timeout=30)
    tablas_t = pd.read_html(resp_t.text)
    
    # Buscar la tabla de estadísticas avanzadas (tiene ORtg, DRtg, Pace)
    df_adv = None
    for t in tablas_t:
        if isinstance(t.columns, pd.MultiIndex):
            t.columns = [col[1] for col in t.columns]
        if 'ORtg' in t.columns and 'DRtg' in t.columns and 'Pace' in t.columns:
            df_adv = t.copy()
            break
            
    if df_adv is not None:
        df_adv = df_adv[df_adv['Team'] != 'League Average'].dropna(subset=['Team'])
        df_adv['Team'] = df_adv['Team'].str.replace('*', '', regex=False).str.strip()
        cols_keep = [c for c in ['Team', 'W', 'L', 'ORtg', 'DRtg', 'NRtg', 'Pace'] if c in df_adv.columns]
        df_adv[cols_keep].to_csv('nba_equipos_temporada.csv', index=False)
        print(" -> Equipos guardados correctamente.")

    time.sleep(3)

    print("2. Descargando estadísticas de jugadores por partido (Basketball-Reference 2026-27)...")
    url_players = "https://basketball-reference.com"
    resp_p = requests.get(url_players, headers=HEADERS, timeout=30)
    df_players = pd.read_html(resp_p.text)[0]
    df_players = df_players[df_players['Player'] != 'Player'].drop_duplicates(subset=['Player'], keep='first')
    cols_p = [c for c in ['Player', 'Team', 'Pos', 'G', 'MP', 'PTS', 'TRB', 'AST', '3P', '3PA', 'FGA', 'FTA'] if c in df_players.columns]
    df_players[cols_p].to_csv('nba_jugadores_temporada.csv', index=False)
    print(" -> Jugadores guardados correctamente.")

def descargar_cuotas_bet365():
    if not ODDS_API_KEY:
        print("Falta ODDS_API_KEY. Saltando descarga de cuotas.")
        return

    print("3. Descargando cuotas de partidos (Bet365 y Pinnacle)...")
    url_partidos = f"https://the-odds-api.com{ODDS_API_KEY}&regions=eu,uk&markets=h2h,spreads,totals&bookmakers=bet365,pinnacle"
    resp = requests.get(url_partidos, timeout=30).json()
    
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
    pd.DataFrame(filas_partidos).to_csv('cuotas_partidos_hoy.csv', index=False)

    print("4. Descargando Player Props de Bet365...")
    filas_props = []
    mercados_props = "player_points,player_rebounds,player_assists,player_threes"
    
    for event_id, nombre_partido in eventos_ids[:10]:
        url_props = f"https://the-odds-api.com{event_id}/odds?apiKey={ODDS_API_KEY}&regions=eu,uk&markets={mercados_props}&bookmakers=bet365"
        r_prop = requests.get(url_props, timeout=30).json()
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
        time.sleep(0.5)
    pd.DataFrame(filas_props).to_csv('cuotas_jugadores_hoy.csv', index=False)

if __name__ == "__main__":
    descargar_stats_nba()
    descargar_cuotas_bet365()
    with open('ultima_actualizacion.txt', 'w') as f:
        f.write(f"Actualizado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("Actualización finalizada con éxito.")
