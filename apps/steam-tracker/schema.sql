-- One row per game you own
CREATE TABLE games (
    app_id      INTEGER PRIMARY KEY,          -- Steam's id for the game
    name        TEXT NOT NULL,
    first_seen  DATE NOT NULL DEFAULT CURRENT_DATE
);

-- One row per game per night: the running total Steam reports
CREATE TABLE playtime_snapshots (
    id            BIGSERIAL PRIMARY KEY,
    app_id        INTEGER NOT NULL REFERENCES games(app_id),
    captured_on   DATE NOT NULL DEFAULT CURRENT_DATE,
    total_minutes INTEGER NOT NULL CHECK (total_minutes >= 0),
    UNIQUE (app_id, captured_on)              -- at most one snapshot per game per day
);

CREATE INDEX ON playtime_snapshots (captured_on);

-- Minutes played each day, worked out from consecutive snapshots
CREATE VIEW daily_playtime AS
SELECT s.app_id,
       g.name,
       s.captured_on,
       s.total_minutes - LAG(s.total_minutes) OVER (
           PARTITION BY s.app_id ORDER BY s.captured_on) AS minutes_played
FROM playtime_snapshots s
JOIN games g USING (app_id);