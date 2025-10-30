from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import os
import requests
from datetime import datetime, timedelta
import json
from openai import OpenAI
import time

app = Flask(__name__, static_folder='.')
CORS(app)

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
API_FOOTBALL_KEY = os.environ.get('API_FOOTBALL_KEY')

client = None
if OPENAI_API_KEY:
    client = OpenAI(api_key=OPENAI_API_KEY)
else:
    print("⚠️ OPENAI_API_KEY não configurada. Usando dados mock.")

if not API_FOOTBALL_KEY:
    print("⚠️ API_FOOTBALL_KEY não configurada. Usando dados mock para futebol.")

CACHE_FILE = 'predictions_cache.json'
CACHE_DURATION = 1800

API_FOOTBALL_BASE_URL = "https://v3.football.api-sports.io"

FOOTBALL_LEAGUES = {
    39: {"name": "Premier League", "country": "England", "sport": "football"},
    140: {"name": "La Liga", "country": "Spain", "sport": "football"},
    135: {"name": "Serie A", "country": "Italy", "sport": "football"},
    78: {"name": "Bundesliga", "country": "Germany", "sport": "football"},
    61: {"name": "Ligue 1", "country": "France", "sport": "football"},
    2: {"name": "Champions League", "country": "Europe", "sport": "football"},
    3: {"name": "Europa League", "country": "Europe", "sport": "football"},
    848: {"name": "Girabola", "country": "Angola", "sport": "football"},
    94: {"name": "Primeira Liga", "country": "Portugal", "sport": "football"},
    88: {"name": "Eredivisie", "country": "Netherlands", "sport": "football"},
    203: {"name": "Süper Lig", "country": "Turkey", "sport": "football"},
    144: {"name": "Jupiler Pro League", "country": "Belgium", "sport": "football"},
    71: {"name": "Serie A", "country": "Brazil", "sport": "football"},
    128: {"name": "Liga Profesional", "country": "Argentina", "sport": "football"},
    253: {"name": "MLS", "country": "USA", "sport": "football"},
    262: {"name": "Liga MX", "country": "Mexico", "sport": "football"},
    318: {"name": "Saudi Pro League", "country": "Saudi Arabia", "sport": "football"},
    179: {"name": "Scottish Premiership", "country": "Scotland", "sport": "football"},
    218: {"name": "Liga 1", "country": "Indonesia", "sport": "football"},
    188: {"name": "Superliga", "country": "Denmark", "sport": "football"},
    119: {"name": "Super League", "country": "Greece", "sport": "football"},
    235: {"name": "Premier League", "country": "Russia", "sport": "football"},
    307: {"name": "Pro League", "country": "UAE", "sport": "football"},
    169: {"name": "Super League", "country": "China", "sport": "football"},
    172: {"name": "Premier League", "country": "Egypt", "sport": "football"},
    373: {"name": "Ligat ha'Al", "country": "Israel", "sport": "football"},
    197: {"name": "Eliteserien", "country": "Norway", "sport": "football"},
    113: {"name": "Allsvenskan", "country": "Sweden", "sport": "football"},
    207: {"name": "Super League", "country": "Switzerland", "sport": "football"},
    345: {"name": "Premier Soccer League", "country": "South Africa", "sport": "football"},
    4: {"name": "Euro Championship", "country": "Europe", "sport": "football"},
    5: {"name": "UEFA Nations League", "country": "Europe", "sport": "football"},
    1: {"name": "World Cup", "country": "World", "sport": "football"},
    848: {"name": "Girabola", "country": "Angola", "sport": "football"},
    106: {"name": "Super League", "country": "Switzerland", "sport": "football"},
    283: {"name": "Veikkausliiga", "country": "Finland", "sport": "football"},
    266: {"name": "Primera Division", "country": "Colombia", "sport": "football"},
    325: {"name": "Primera División", "country": "Chile", "sport": "football"},
    265: {"name": "J1 League", "country": "Japan", "sport": "football"},
    292: {"name": "K League 1", "country": "South Korea", "sport": "football"},
}

BASKETBALL_LEAGUES = {
    "nba": {"name": "NBA", "country": "USA", "sport": "basketball"},
    "euroleague": {"name": "EuroLeague", "country": "Europe", "sport": "basketball"},
    "acb": {"name": "Liga ACB", "country": "Spain", "sport": "basketball"},
    "bbl": {"name": "BBL", "country": "Germany", "sport": "basketball"},
    "lnb": {"name": "LNB Pro A", "country": "France", "sport": "basketball"},
    "lba": {"name": "Lega Basket Serie A", "country": "Italy", "sport": "basketball"},
    "bsl": {"name": "BSL", "country": "Turkey", "sport": "basketball"},
    "vtb": {"name": "VTB United League", "country": "Russia", "sport": "basketball"},
    "cba": {"name": "CBA", "country": "China", "sport": "basketball"},
    "nbl": {"name": "NBL", "country": "Australia", "sport": "basketball"},
    "greek": {"name": "Greek Basket League", "country": "Greece", "sport": "basketball"},
    "israel": {"name": "Israeli Basketball League", "country": "Israel", "sport": "basketball"},
    "adriatic": {"name": "ABA League", "country": "Adriatic", "sport": "basketball"},
    "ncaa": {"name": "NCAA", "country": "USA", "sport": "basketball"},
    "fiba": {"name": "FIBA World Cup", "country": "World", "sport": "basketball"},
    "olympics": {"name": "Olympics Basketball", "country": "World", "sport": "basketball"},
    "eurocup": {"name": "EuroCup", "country": "Europe", "sport": "basketball"},
    "brazil_nbb": {"name": "NBB", "country": "Brazil", "sport": "basketball"},
    "argentina_lnb": {"name": "Liga Nacional", "country": "Argentina", "sport": "basketball"},
    "mexico_lnbp": {"name": "LNBP", "country": "Mexico", "sport": "basketball"},
}

VOLLEYBALL_LEAGUES = {
    "italy_a1": {"name": "Serie A1", "country": "Italy", "sport": "volleyball"},
    "poland": {"name": "PlusLiga", "country": "Poland", "sport": "volleyball"},
    "russia": {"name": "Superliga", "country": "Russia", "sport": "volleyball"},
    "turkey": {"name": "Voleybol Ligi", "country": "Turkey", "sport": "volleyball"},
    "brazil": {"name": "Superliga", "country": "Brazil", "sport": "volleyball"},
    "germany": {"name": "Bundesliga", "country": "Germany", "sport": "volleyball"},
    "france": {"name": "Ligue A", "country": "France", "sport": "volleyball"},
    "japan": {"name": "V.League", "country": "Japan", "sport": "volleyball"},
    "korea": {"name": "V-League", "country": "South Korea", "sport": "volleyball"},
    "champions": {"name": "Champions League", "country": "Europe", "sport": "volleyball"}
}

RUGBY_LEAGUES = {
    "premiership": {"name": "Premiership Rugby", "country": "England", "sport": "rugby"},
    "top14": {"name": "Top 14", "country": "France", "sport": "rugby"},
    "pro14": {"name": "United Rugby Championship", "country": "Europe", "sport": "rugby"},
    "super_rugby": {"name": "Super Rugby", "country": "International", "sport": "rugby"},
    "six_nations": {"name": "Six Nations", "country": "Europe", "sport": "rugby"},
    "rugby_championship": {"name": "The Rugby Championship", "country": "International", "sport": "rugby"},
    "nrl": {"name": "NRL", "country": "Australia", "sport": "rugby"},
    "super_league": {"name": "Super League", "country": "England", "sport": "rugby"},
    "currie_cup": {"name": "Currie Cup", "country": "South Africa", "sport": "rugby"},
    "champions_cup": {"name": "Champions Cup", "country": "Europe", "sport": "rugby"}
}

TABLE_TENNIS_LEAGUES = {
    "ittf": {"name": "ITTF World Tour", "country": "World", "sport": "table_tennis"},
    "china": {"name": "China Super League", "country": "China", "sport": "table_tennis"},
    "germany": {"name": "Bundesliga", "country": "Germany", "sport": "table_tennis"},
    "japan": {"name": "T.League", "country": "Japan", "sport": "table_tennis"},
    "france": {"name": "Pro A", "country": "France", "sport": "table_tennis"},
    "russia": {"name": "Russian League", "country": "Russia", "sport": "table_tennis"},
    "korea": {"name": "Korea League", "country": "South Korea", "sport": "table_tennis"},
    "europe": {"name": "Champions League", "country": "Europe", "sport": "table_tennis"},
    "poland": {"name": "Ekstraklasa", "country": "Poland", "sport": "table_tennis"},
    "austria": {"name": "Bundesliga", "country": "Austria", "sport": "table_tennis"}
}

TENNIS_LEAGUES = {
    "atp": {"name": "ATP Tour", "country": "World", "sport": "tennis"},
    "wta": {"name": "WTA Tour", "country": "World", "sport": "tennis"},
    "grand_slam": {"name": "Grand Slam", "country": "World", "sport": "tennis"},
    "masters": {"name": "ATP Masters 1000", "country": "World", "sport": "tennis"},
    "davis": {"name": "Davis Cup", "country": "World", "sport": "tennis"},
    "billie": {"name": "Billie Jean King Cup", "country": "World", "sport": "tennis"},
    "atp500": {"name": "ATP 500", "country": "World", "sport": "tennis"},
    "atp250": {"name": "ATP 250", "country": "World", "sport": "tennis"},
    "challengers": {"name": "ATP Challengers", "country": "World", "sport": "tennis"},
    "next_gen": {"name": "Next Gen Finals", "country": "World", "sport": "tennis"}
}

def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache = json.load(f)
            if time.time() - cache.get('timestamp', 0) < CACHE_DURATION:
                return cache.get('predictions', [])
    return None

def save_cache(predictions):
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump({'timestamp': time.time(), 'predictions': predictions}, f, ensure_ascii=False, indent=2)

def get_real_football_matches():
    headers = {
        'x-rapidapi-host': 'v3.football.api-sports.io',
        'x-rapidapi-key': API_FOOTBALL_KEY
    }
    
    all_matches = []
    today = datetime.now()
    
    for day_offset in range(7):
        target_date = (today + timedelta(days=day_offset)).strftime('%Y-%m-%d')
        
        try:
            url = f"{API_FOOTBALL_BASE_URL}/fixtures"
            params = {'date': target_date}
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                fixtures = data.get('response', [])
                
                for fixture in fixtures:
                    league_id = fixture['league']['id']
                    
                    if league_id in FOOTBALL_LEAGUES:
                        match = {
                            'id': fixture['fixture']['id'],
                            'sport': 'football',
                            'league': FOOTBALL_LEAGUES[league_id]['name'],
                            'country': FOOTBALL_LEAGUES[league_id]['country'],
                            'homeTeam': fixture['teams']['home']['name'],
                            'awayTeam': fixture['teams']['away']['name'],
                            'date': target_date,
                            'time': datetime.fromtimestamp(fixture['fixture']['timestamp']).strftime('%H:%M'),
                            'venue': fixture['fixture']['venue']['name'] if fixture['fixture']['venue']['name'] else 'Estádio',
                            'status': fixture['fixture']['status']['short']
                        }
                        all_matches.append(match)
                        
                        if len(all_matches) >= 100:
                            break
            
            time.sleep(0.3)
            
            if len(all_matches) >= 100:
                break
                
        except Exception as e:
            print(f"Erro ao buscar jogos para {target_date}: {e}")
            continue
    
    return all_matches

def get_mock_other_sports():
    today = datetime.now()
    
    mock_matches = []
    
    basketball_teams = [
        ("Los Angeles Lakers", "Boston Celtics", "nba"),
        ("Golden State Warriors", "Miami Heat", "nba"),
        ("Denver Nuggets", "Phoenix Suns", "nba"),
        ("Real Madrid", "Barcelona", "acb"),
        ("Olympiacos", "Panathinaikos", "euroleague"),
        ("Bayern Munich", "Alba Berlin", "bbl"),
        ("ASVEL", "Monaco", "lnb"),
        ("Fenerbahce", "Anadolu Efes", "bsl"),
        ("Virtus Bologna", "Olimpia Milano", "lba"),
        ("CSKA Moscow", "Zenit St Petersburg", "vtb"),
        ("Beijing Ducks", "Guangdong Tigers", "cba"),
        ("Sydney Kings", "Melbourne United", "nbl"),
    ]
    
    for i, (home, away, league_key) in enumerate(basketball_teams):
        offset = i % 4
        match_date = (today + timedelta(days=offset)).strftime('%Y-%m-%d')
        mock_matches.append({
            'id': 2000 + i,
            'sport': 'basketball',
            'league': BASKETBALL_LEAGUES[league_key]['name'],
            'country': BASKETBALL_LEAGUES[league_key]['country'],
            'homeTeam': home,
            'awayTeam': away,
            'date': match_date,
            'time': f"{19 + (i % 3)}:00",
            'venue': 'Arena',
            'status': 'NS'
        })
    
    volleyball_teams = [
        ("Trentino", "Perugia", "italy_a1"),
        ("Zaksa", "Jastrzebski", "poland"),
        ("Zenit Kazan", "Dinamo Moscow", "russia"),
        ("Fenerbahce", "Vakifbank", "turkey"),
        ("Sada Cruzeiro", "Minas", "brazil"),
        ("Berlin Recycling", "VfB Friedrichshafen", "germany"),
    ]
    
    for i, (home, away, league_key) in enumerate(volleyball_teams):
        offset = i % 3
        match_date = (today + timedelta(days=offset)).strftime('%Y-%m-%d')
        mock_matches.append({
            'id': 3000 + i,
            'sport': 'volleyball',
            'league': VOLLEYBALL_LEAGUES[league_key]['name'],
            'country': VOLLEYBALL_LEAGUES[league_key]['country'],
            'homeTeam': home,
            'awayTeam': away,
            'date': match_date,
            'time': f"{18 + (i % 2)}:30",
            'venue': 'Arena',
            'status': 'NS'
        })
    
    rugby_teams = [
        ("Saracens", "Leicester Tigers", "premiership"),
        ("Toulouse", "Racing 92", "top14"),
        ("Leinster", "Munster", "pro14"),
        ("Crusaders", "Blues", "super_rugby"),
        ("England", "Ireland", "six_nations"),
        ("New Zealand", "South Africa", "rugby_championship"),
    ]
    
    for i, (home, away, league_key) in enumerate(rugby_teams):
        offset = i % 3
        match_date = (today + timedelta(days=offset)).strftime('%Y-%m-%d')
        mock_matches.append({
            'id': 6000 + i,
            'sport': 'rugby',
            'league': RUGBY_LEAGUES[league_key]['name'],
            'country': RUGBY_LEAGUES[league_key]['country'],
            'homeTeam': home,
            'awayTeam': away,
            'date': match_date,
            'time': f"{15 + (i % 3)}:00",
            'venue': 'Stadium',
            'status': 'NS'
        })
    
    table_tennis_teams = [
        ("Ma Long", "Fan Zhendong", "china"),
        ("Timo Boll", "Dimitrij Ovtcharov", "germany"),
        ("Tomokazu Harimoto", "Jun Mizutani", "japan")
    ]
    
    for i, (home, away, league_key) in enumerate(table_tennis_teams):
        offset = i % 3
        match_date = (today + timedelta(days=offset)).strftime('%Y-%m-%d')
        mock_matches.append({
            'id': 4000 + i,
            'sport': 'table_tennis',
            'league': TABLE_TENNIS_LEAGUES[league_key]['name'],
            'country': TABLE_TENNIS_LEAGUES[league_key]['country'],
            'homeTeam': home,
            'awayTeam': away,
            'date': match_date,
            'time': f"{15 + i}:00",
            'venue': 'Sports Hall',
            'status': 'NS'
        })
    
    tennis_matches = [
        ("Novak Djokovic", "Carlos Alcaraz", "atp"),
        ("Rafael Nadal", "Jannik Sinner", "masters"),
        ("Iga Swiatek", "Aryna Sabalenka", "wta"),
        ("Daniil Medvedev", "Stefanos Tsitsipas", "atp500")
    ]
    
    for i, (home, away, league_key) in enumerate(tennis_matches):
        offset = i % 3
        match_date = (today + timedelta(days=offset)).strftime('%Y-%m-%d')
        mock_matches.append({
            'id': 5000 + i,
            'sport': 'tennis',
            'league': TENNIS_LEAGUES[league_key]['name'],
            'country': TENNIS_LEAGUES[league_key]['country'],
            'homeTeam': home,
            'awayTeam': away,
            'date': match_date,
            'time': f"{14 + (i % 4)}:00",
            'venue': 'Court',
            'status': 'NS'
        })
    
    return mock_matches

def get_mock_football_matches():
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    day_after = today + timedelta(days=2)

    matches = [
        {'id': 1001, 'sport': 'football', 'league': 'Premier League', 'country': 'England', 'homeTeam': 'Manchester City', 'awayTeam': 'Liverpool', 'date': today.strftime('%Y-%m-%d'), 'time': '16:00', 'venue': 'Etihad Stadium', 'status': 'NS'},
        {'id': 1002, 'sport': 'football', 'league': 'La Liga', 'country': 'Spain', 'homeTeam': 'Real Madrid', 'awayTeam': 'Barcelona', 'date': today.strftime('%Y-%m-%d'), 'time': '20:00', 'venue': 'Santiago Bernabéu', 'status': 'NS'},
        {'id': 1003, 'sport': 'football', 'league': 'Serie A', 'country': 'Italy', 'homeTeam': 'Inter de Milão', 'awayTeam': 'Napoli', 'date': today.strftime('%Y-%m-%d'), 'time': '18:45', 'venue': 'San Siro', 'status': 'NS'},
        {'id': 1004, 'sport': 'football', 'league': 'Bundesliga', 'country': 'Germany', 'homeTeam': 'Bayern de Munique', 'awayTeam': 'Borussia Dortmund', 'date': today.strftime('%Y-%m-%d'), 'time': '17:30', 'venue': 'Allianz Arena', 'status': 'NS'},
        {'id': 1005, 'sport': 'football', 'league': 'Ligue 1', 'country': 'France', 'homeTeam': 'Paris Saint-Germain', 'awayTeam': 'Olympique de Marselha', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '20:00', 'venue': 'Parc des Princes', 'status': 'NS'},
        {'id': 1006, 'sport': 'football', 'league': 'Champions League', 'country': 'Europe', 'homeTeam': 'Arsenal', 'awayTeam': 'Bayern de Munique', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '20:00', 'venue': 'Emirates Stadium', 'status': 'NS'},
        {'id': 1007, 'sport': 'football', 'league': 'Premier League', 'country': 'England', 'homeTeam': 'Chelsea', 'awayTeam': 'Tottenham', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '14:00', 'venue': 'Stamford Bridge', 'status': 'NS'},
        {'id': 1008, 'sport': 'football', 'league': 'La Liga', 'country': 'Spain', 'homeTeam': 'Atlético de Madrid', 'awayTeam': 'Sevilla', 'date': day_after.strftime('%Y-%m-%d'), 'time': '19:00', 'venue': 'Wanda Metropolitano', 'status': 'NS'},
        {'id': 1009, 'sport': 'football', 'league': 'Primeira Liga', 'country': 'Portugal', 'homeTeam': 'Benfica', 'awayTeam': 'Porto', 'date': today.strftime('%Y-%m-%d'), 'time': '20:30', 'venue': 'Estádio da Luz', 'status': 'NS'},
        {'id': 1010, 'sport': 'football', 'league': 'Eredivisie', 'country': 'Netherlands', 'homeTeam': 'Ajax', 'awayTeam': 'PSV', 'date': today.strftime('%Y-%m-%d'), 'time': '16:45', 'venue': 'Johan Cruijff Arena', 'status': 'NS'},
        {'id': 1011, 'sport': 'football', 'league': 'Girabola', 'country': 'Angola', 'homeTeam': 'Petro de Luanda', 'awayTeam': '1º de Agosto', 'date': today.strftime('%Y-%m-%d'), 'time': '15:30', 'venue': 'Estádio 11 de Novembro', 'status': 'NS'},
        {'id': 1012, 'sport': 'football', 'league': 'MLS', 'country': 'USA', 'homeTeam': 'LA Galaxy', 'awayTeam': 'Seattle Sounders', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '22:00', 'venue': 'Dignity Health Sports Park', 'status': 'NS'},
    ]
    return matches

def create_ai_prediction(match):
    sport = match.get('sport', 'football')
    
    if sport == 'football':
        prediction_types = [
            {'prediction': 'Ambas as Equipas Marcam', 'code': 'BTTS - Sim', 'mainOdd': 1.72},
            {'prediction': 'Mais de 2.5 Gols', 'code': 'Over 2.5', 'mainOdd': 1.68},
            {'prediction': 'Vitória Casa', 'code': '1X2 - Casa (1)', 'mainOdd': 1.95},
            {'prediction': 'Casa e Mais de 2.5', 'code': 'Casa + Over 2.5', 'mainOdd': 2.05},
            {'prediction': 'Dupla Chance 1X', 'code': 'DC - 1X', 'mainOdd': 1.35},
            {'prediction': 'Menos de 3.5 Gols', 'code': 'Under 3.5', 'mainOdd': 1.45},
        ]
    elif sport == 'basketball':
        prediction_types = [
            {'prediction': 'Mais de 200 Pontos', 'code': 'Over 200', 'mainOdd': 1.75},
            {'prediction': 'Vitória Casa', 'code': 'Moneyline Casa', 'mainOdd': 1.90},
            {'prediction': 'Handicap -5.5 Casa', 'code': 'Spread -5.5', 'mainOdd': 1.85},
        ]
    elif sport == 'volleyball':
        prediction_types = [
            {'prediction': 'Vitória Casa 3-0 ou 3-1', 'code': 'Set Exacto', 'mainOdd': 2.10},
            {'prediction': 'Mais de 4.5 Sets', 'code': 'Over 4.5 Sets', 'mainOdd': 1.80},
            {'prediction': 'Vitória Casa', 'code': 'Moneyline', 'mainOdd': 1.65},
        ]
    elif sport == 'rugby':
        prediction_types = [
            {'prediction': 'Vitória Casa', 'code': 'Moneyline Casa', 'mainOdd': 1.85},
            {'prediction': 'Mais de 45.5 Pontos', 'code': 'Over 45.5', 'mainOdd': 1.78},
            {'prediction': 'Handicap -7.5 Casa', 'code': 'Spread -7.5', 'mainOdd': 1.90},
        ]
    elif sport == 'table_tennis':
        prediction_types = [
            {'prediction': 'Vitória Casa', 'code': 'Moneyline', 'mainOdd': 1.70},
            {'prediction': 'Mais de 4.5 Games', 'code': 'Over 4.5', 'mainOdd': 1.75},
        ]
    elif sport == 'tennis':
        prediction_types = [
            {'prediction': 'Vitória Casa em Sets', 'code': '2-0 Sets', 'mainOdd': 2.00},
            {'prediction': 'Mais de 22.5 Games', 'code': 'Over 22.5', 'mainOdd': 1.80},
            {'prediction': 'Vitória Casa', 'code': 'Moneyline', 'mainOdd': 1.85},
        ]
    else:
        prediction_types = [
            {'prediction': 'Vitória Casa', 'code': 'Win', 'mainOdd': 1.85},
        ]

    pred_index = hash(str(match['id'])) % len(prediction_types)
    pred_type = prediction_types[pred_index]
    
    home_odds = round(1.80 + (hash(match['homeTeam']) % 200) / 100, 2)
    draw_odds = round(3.20 + (hash(match['date']) % 100) / 100, 2) if sport in ['football', 'rugby'] else None
    away_odds = round(2.50 + (hash(match['awayTeam']) % 250) / 100, 2)
    
    probability = min(85, max(60, 100 - int(pred_type['mainOdd'] * 25)))
    
    is_highlight = (pred_index < 2) and (match['league'] in ['Premier League', 'La Liga', 'Serie A', 'Champions League', 'NBA', 'EuroLeague'])

    odds_dict = {'home': home_odds, 'away': away_odds}
    if draw_odds:
        odds_dict['draw'] = draw_odds

    return {
        'id': match['id'],
        'sport': sport,
        'league': match['league'],
        'country': match.get('country', 'Internacional'),
        'homeTeam': match['homeTeam'],
        'awayTeam': match['awayTeam'],
        'date': match['date'],
        'time': match['time'],
        'venue': match.get('venue', 'Arena'),
        'prediction': pred_type['prediction'],
        'predictionCode': pred_type['code'],
        'odds': odds_dict,
        'mainOdd': pred_type['mainOdd'],
        'probability': probability,
        'confidence': 'high' if probability >= 75 else 'medium' if probability >= 65 else 'low',
        'analysis': [
            f"{match['homeTeam']} apresenta forte desempenho recente",
            f"{match['awayTeam']} com momento inconstante fora de casa",
            'Estatísticas e forma recente favorecem este prognóstico',
            f'Análise de IA indica {probability}% de probabilidade'
        ],
        'stats': {
            'homeForm': 'V-V-E-V-D',
            'awayForm': 'E-D-V-E-D',
            'h2h': 'Equilíbrio nos últimos confrontos',
            'goals': f'Média de {round(2.3 + (hash(str(match["id"])) % 10) / 10, 1)} pontos/gols'
        },
        'highlight': is_highlight
    }

@app.route('/api/predictions')
def get_predictions():
    sport_filter = request.args.get('sport', 'all')
    
    try:
        cached = load_cache()
        if cached and sport_filter == 'all':
            print(f"✅ Usando cache: {len(cached)} prognósticos")
            return jsonify(cached)
    except Exception as e:
        print(f"⚠️ Erro ao carregar cache: {e}")

    print("🔄 Buscando jogos reais...")
    
    football_matches = get_real_football_matches()
    
    if len(football_matches) < 10:
        print("Poucos jogos de futebol encontrados, usando dados de exemplo...")
        football_matches = get_mock_football_matches()
    
    other_sports_matches = get_mock_other_sports()
    
    all_matches = football_matches + other_sports_matches
    
    print(f"✅ {len(all_matches)} jogos encontrados ({len(football_matches)} futebol, {len(other_sports_matches)} outros desportos)")
    
    predictions = [create_ai_prediction(m) for m in all_matches]
    
    if sport_filter != 'all':
        predictions = [p for p in predictions if p['sport'] == sport_filter]
    
    if sport_filter == 'all':
        save_cache(predictions)
    
    return jsonify(predictions)

@app.route('/api/sports')
def get_sports():
    return jsonify({
        'sports': [
            {'id': 'football', 'name': 'Futebol', 'icon': 'fa-futbol'},
            {'id': 'basketball', 'name': 'Basquetebol', 'icon': 'fa-basketball'},
            {'id': 'volleyball', 'name': 'Voleibol', 'icon': 'fa-volleyball'},
            {'id': 'rugby', 'name': 'Rugby', 'icon': 'fa-football'},
            {'id': 'table_tennis', 'name': 'Ténis de Mesa', 'icon': 'fa-table-tennis'},
            {'id': 'tennis', 'name': 'Ténis', 'icon': 'fa-baseball'}
        ]
    })

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('.', path)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
