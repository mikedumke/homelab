"""Nightly Steam snapshot: saves each game's total playtime for today."""
import json
import os
import urllib.parse
import urllib.request

import psycopg

DSN = os.environ["DATABASE_URL"]
KEY = os.environ["STEAM_API_KEY"]
STEAM_ID = os.environ["STEAM_ID"]

params = urllib.parse.urlencode({
    "key": KEY,
    "steamid": STEAM_ID,
    "include_appinfo": 1,            # include game names
    "include_played_free_games": 1,  # include free-to-play games
    "format": "json",
})
url = f"https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/?{params}"
with urllib.request.urlopen(url, timeout=30) as resp:
    games = json.load(resp)["response"].get("games", [])

if not games:
    raise SystemExit("Steam returned no games: check STEAM_ID and that Game details is Public")

with psycopg.connect(DSN) as conn:  # commits automatically at the end
    for g in games:
        conn.execute(
            "INSERT INTO games (app_id, name) VALUES (%s, %s) "
            "ON CONFLICT (app_id) DO UPDATE SET name = EXCLUDED.name",
            (g["appid"], g["name"]),
        )
        conn.execute(
            "INSERT INTO playtime_snapshots (app_id, total_minutes) VALUES (%s, %s) "
            "ON CONFLICT (app_id, captured_on) DO UPDATE SET total_minutes = EXCLUDED.total_minutes",
            (g["appid"], g["playtime_forever"]),
        )

print(f"Saved {len(games)} games")