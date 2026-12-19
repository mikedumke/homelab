import os
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI

app = FastAPI()
DSN = os.environ["DATABASE_URL"]

def query(sql, params=()):
    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        return conn.execute(sql, params).fetchall()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/games")
def games():
    # Every game with its latest total. Totals only go up, so MAX is the latest.
    return query("""
        SELECT g.app_id, g.name, MAX(s.total_minutes) AS total_minutes
        FROM games g JOIN playtime_snapshots s USING (app_id)
        GROUP BY g.app_id, g.name
        ORDER BY total_minutes DESC
    """)

@app.get("/played")
def played(days: int = 7):
    # What you played in the last N days, from the daily_playtime view
    return query("""
        SELECT name, SUM(minutes_played) AS minutes
        FROM daily_playtime
        WHERE captured_on > CURRENT_DATE - %s::int AND minutes_played > 0
        GROUP BY name
        ORDER BY minutes DESC
    """, (days,))

@app.get("/games/{app_id}/daily")
def game_daily(app_id: int):
    # Day-by-day minutes for one game (handy for a chart later)
    return query("""
        SELECT captured_on, minutes_played
        FROM daily_playtime
        WHERE app_id = %s
        ORDER BY captured_on
    """, (app_id,))