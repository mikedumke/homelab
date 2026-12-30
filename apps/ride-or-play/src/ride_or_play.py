import json
import os
import random
import urllib.request

GAMES_URL = os.environ.get("GAMES_URL", "http://192.168.68.66/games")
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
POWDER_INCHES = 6
BARELY_PLAYED_MINUTES = 120

MOUNTAINS = [
    {"name": "Palisades", "lat": 39.196, "lon": -120.235, "elevation": 2324},
    {"name": "Kirkwood", "lat": 38.684, "lon": -120.068, "elevation": 2682},
    {"name": "Heavenly", "lat": 38.935, "lon": -119.940, "elevation": 2487},
    {"name": "Northstar", "lat": 39.273, "lon": -120.103, "elevation": 2277}
]

def get_json(url):
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)

def get_snow(mountain):
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={mountain['lat']}&longitude={mountain['lon']}"
        f"&elevation={mountain['elevation']}"
        "&daily=snowfall_sum&precipitation_unit=inch"
        "&timezone=America/Los_Angeles&forecast_days=3"
    )
    data = get_json(url)
    return sum(data["daily"]["snowfall_sum"])

def pick_game():
    barely_played = []
    for game in get_json(GAMES_URL):
        if game["total_minutes"] < BARELY_PLAYED_MINUTES:
            barely_played.append(game["name"])

    count = min(3, len(barely_played))

    if not barely_played:
        return "an old favorite"
    return ", ".join(random.sample(barely_played, k=count))

def build_message():
    best_name = ""
    best_total = -1
    for mountain in MOUNTAINS:
        total = get_snow(mountain)
        if total > best_total:
            best_name = mountain["name"]
            best_total = total

    if best_total >= POWDER_INCHES:
        return f"Go ride {best_name}! {best_total:.1f} inches in the next 3 days."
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