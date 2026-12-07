import os
import time
import requests
import pandas as pd
from datetime import datetime
from nba_api.stats.endpoints import leaguedashteamstats, playergamelogs

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://nba.com',
    'Origin': 'https://nba.com',
    'Connection': 'keep-alive'
}

def descargar_stats_nba():
    print("1. Descargando estadísticas de equipos (Temporada 2026-27)...")
    teams_season = leaguedashteamstats.LeagueDashTeamStats(
        season='2026-27',
        measure_type_detailed_defense='Advanced',
        headers=HEADERS,
        timeout=40
    ).get_data_frames()[0]
    cols_team = ['TEAM_NAME', 'GP', 'W', 'L', 'OFF_RATING', 'DEF_RATING', 'NET_RATING', 'PACE']
    teams_season[cols_team].to_csv('nba_equipos_temporada.csv', index=False)
    time.sleep(2)

    print("2. Descargando estadísticas de equipos (Últimos 10 partidos)...")
    teams_l10 = leaguedashteamstats.LeagueDashTeamStats(
        season='2026-27',
        measure_type_detailed_defense='Advanced',
        last_n_games=10,
        headers=HEADERS,
        timeout=40
    ).get_data_frames()[0]
    teams_l10[cols_team].to_csv('nba_equipos_L10.csv', index=False)
    time.sleep(2)

    print("3. Descargando registros de jugadores (Últimos 15 partidos)...")
    players_logs = playergamelogs.PlayerGameLogs(
        season_nullable='2026-27',
        last_n_games_nullable=15,
        headers=HEADERS,
        timeout=40
    ).get_data_frames()[0]
    cols_player = [
        'PLAYER_NAME', 'TEAM_ABBREVIATION', 'GAME_DATE', 'MATCHUP', 'MIN',
        'PTS', 'REB', 'AST', 'FG3M', 'FG3A', 'FGA', 'FTA', 'PLUS_MINUS'
    ]
    players_logs[cols_player].to_csv('nba_jugadores_L15.csv', index=False)

def descargar_cuotas_bet365():
    if not ODDS_API_KEY:
        print("Falta ODDS_API_KEY. Saltando descarga de cuotas.")
        return

    print("4. Descargando cuotas de partidos (Bet365 y Pinnacle)...")
    url_partidos = f"https://the-odds-api.com{ODDS_API_KEY}&regions=eu,uk&markets=h2h,spreads,totals&bookmakers=bet365,pinnacle"
    resp = requests.get(url_partidos).json()
    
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

    print("5. Descargando Player Props de Bet365...")
    filas_props = []
    mercados_props = "player_points,player_rebounds,player_assists,player_threes"
    
    for event_id, nombre_partido in eventos_ids[:10]:
        url_props = f"https://the-odds-api.com{event_id}/odds?apiKey={ODDS_API_KEY}&regions=eu,uk&markets={mercados_props}&bookmakers=bet365"
        r_prop = requests.get(url_props).json()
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
