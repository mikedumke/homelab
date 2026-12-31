import json
import os
import random
import urllib.request
from datetime import date

GAMES_URL = os.environ.get("GAMES_URL", "http://192.168.68.66/games")
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
POWDER_INCHES = 6
BARELY_PLAYED_MINUTES = 120
FORECAST_DAYS = 3
NUMBER_OF_GAMES = 3

MOUNTAINS = [
    {"name": "Palisades", "lat": 39.196, "lon": -120.235, "elevation": 2324, "include": True},
    {"name": "Boreal", "lat": 39.332, "lon": -120.351, "elevation": 2271, "include": True},
    {"name": "Kirkwood", "lat": 38.684, "lon": -120.068, "elevation": 2682, "include": False},
    {"name": "Heavenly", "lat": 38.935, "lon": -119.940, "elevation": 2487, "include": False},
    {"name": "Northstar", "lat": 39.273, "lon": -120.103, "elevation": 2277, "include": False},
    {"name": "Mammoth", "lat": 37.631, "lon": -119.033, "elevation": 2897, "include": False}
]

def get_json(url):
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)

def get_snow(mountain):
    data = get_forecast(mountain)
    return sum(day['snow'] for day in data)

def get_forecast(mountain, days=FORECAST_DAYS):
    forecasts = []
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={mountain['lat']}&longitude={mountain['lon']}"
        f"&elevation={mountain['elevation']}"
        "&daily=snowfall_sum&precipitation_unit=inch"
        f"&timezone=America/Los_Angeles&forecast_days={days}"
    )
    data = get_json(url)
    for day,snow in zip(data["daily"]["time"], data["daily"]["snowfall_sum"]):
        forecasts.append({"date": day, "snow": snow})
    return forecasts

def get_all_forecasts(days=FORECAST_DAYS):
    all_forecasts = {}
    for mountain in MOUNTAINS:
        all_forecasts[mountain["name"]] = get_forecast(mountain,days)
    return all_forecasts

def format_forecasts(days=FORECAST_DAYS):
    lines = []
    for mountain,forecast in get_all_forecasts(days).items():
        lines.append(mountain)
        for day in forecast:
            readable_date = date.fromisoformat(day['date']).strftime("%a, %b %d")
            lines.append(f"    {readable_date} -- {day['snow']:.1f}\"")
    return "\n".join(lines)

def pick_game():
    barely_played = []
    for game in get_json(GAMES_URL):
        if game["total_minutes"] < BARELY_PLAYED_MINUTES:
            barely_played.append(game["name"])

    count = min(NUMBER_OF_GAMES, len(barely_played))

    if not barely_played:
        return "an old favorite"
    return ", ".join(random.sample(barely_played, k=count))

def random_games(amount=NUMBER_OF_GAMES):
    games = []
    for game in get_json(GAMES_URL):
        games.append(game["name"])
    count = min(amount, len(games))
    return "\n".join(random.sample(games, k=count))

def build_message():
    best_name = ""
    best_total = -1
    for mountain in MOUNTAINS:
        if mountain["include"]:
            total = get_snow(mountain)
            if total > best_total:
                best_name = mountain["name"]
                best_total = total

    if best_total >= POWDER_INCHES:
        return f"Go ride {best_name}! {best_total:.1f} inches in the next {FORECAST_DAYS} days."
    return f"Not much snow ({best_total:.1f} inches at best). Play {pick_game()}."

def post_to_discord(message):
    body = json.dumps({"content": message, "username": "Snow Report"}).encode()
    request = urllib.request.Request(
        WEBHOOK_URL,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "ride-or-play/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as resp:
        print(f"Discord answered {resp.status}")

if __name__ == "__main__":
    message = build_message()

    print(message)

    if WEBHOOK_URL:
        post_to_discord(message)
    else:
        print("No DISCORD_WEBHOOK_URL set, so nothing was posted.")