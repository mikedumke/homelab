# Phase 6: Python app behind Nginx (pi-app)

## What I built
- A FastAPI app (`app/main.py`) in a Docker container on pi-app that reads my Steam playtime data from PostgreSQL on pi-db.
  - `/games`: every game with its total playtime
  - `/played?days=7`: what I played in the last N days (from the `daily_playtime` view)
  - `/games/<app_id>/daily`: one game, day by day
  - `/health`: quick "am I alive" check
  - `/docs`: FastAPI's built-in page for trying every endpoint
- `app/collector.py`: calls Steam's `GetOwnedGames` API and saves one snapshot per game per day. It uses an upsert (`ON CONFLICT ... DO UPDATE`), so a second run on the same day just refreshes the numbers.
- Secrets live in `docker/app/.env`, which is git-ignored: `DATABASE_URL`, `STEAM_API_KEY`, `STEAM_ID`.
- The container listens only on `127.0.0.1:8000`. Nginx on the host listens on port 80 and passes requests through (a reverse proxy).
- Cron on pi-app, 3:30 AM: `cd ~/homelab/docker/app && docker compose run --rm api python collector.py >> ~/steam-collector.log 2>&1`

## Key files
- `app/requirements.txt`: `fastapi`, `uvicorn[standard]`, `psycopg[binary]`
- `app/Dockerfile`: starts from `python:3.14-slim`, installs requirements, copies `*.py`, runs uvicorn on port 8000
- `docker/app/compose.yaml`: builds `../../app`, loads `.env`, publishes `127.0.0.1:8000:8000`, `restart: unless-stopped`
- `/etc/nginx/sites-available/api`: proxies port 80 to `127.0.0.1:8000`

## Workflow
1. On the laptop: `cd ~/homelab/app`, `python3 -m venv .venv`, `source .venv/bin/activate`, `pip install -r requirements.txt`
2. Load secrets and run locally: `set -a; source ../docker/app/.env; set +a`, then `uvicorn main:app --reload`, then open `http://127.0.0.1:8000/docs`
3. Check `git status` (no `.env`, no `.venv`), then commit and push
4. On pi-app, the first time: `git clone`, then `scp` the `.env` over separately. After that: `git pull`
5. In `docker/app`: `docker compose up -d --build`

## Q&A from this phase
- **Did Phase 6 need changing for the Steam tables?** Yes. The example used a `books` table. I rewrote it for `games` / `playtime_snapshots` / `daily_playtime`.
- **How does Steam data get in?** Through `collector.py`. It needs a Steam Web API key, my SteamID64 (the 17-digit number starting with 7656), and Profile → Privacy → Game details set to Public.
- **What does the Dockerfile do?** It's the recipe for the image. `requirements.txt` is copied before the code so Docker can cache the slow `pip install` step, which makes rebuilds fast.
- **Who creates requirements.txt?** I do, next to `main.py`.
- **What is a venv?** A private set of Python libraries for one project. Create it once, then activate it each session.
- **Error `can't open file .../venv`?** I left out the `-m`. The command is `python3 -m venv .venv`.
- **500 error / "permission denied for table games"?** I created the tables as `postgres`, so `appuser` had no access. Fixed on pi-db:
  `GRANT SELECT, INSERT, UPDATE ON games, playtime_snapshots TO appuser;`
  `GRANT SELECT ON daily_playtime TO appuser;`
  `GRANT USAGE ON SEQUENCE playtime_snapshots_id_seq TO appuser;`
- **Doesn't cloning copy all my docs too?** Yes, but text files are tiny. If needed, `git sparse-checkout` can pull only some folders.
- **"Directory already exists" when re-cloning?** Clone is one-time only. Update with `git pull`. If history changed: `git fetch` then `git reset --hard origin/main`.
- **Why Nginx if the app already runs?** The app is bound to `127.0.0.1`, because Docker-published ports skip ufw. Nginx is the one front door on port 80, which ufw controls. It also makes HTTPS, logs and multiple apps easier later.
- **What do the Nginx commands do?**
  - `ln -s` into `sites-enabled` turns a site on
  - removing `default` drops the demo page
  - `nginx -t && systemctl reload nginx` tests the config before applying it
  - `ufw allow from 192.168.68.0/24 to any port 80 proto tcp` opens port 80 to my LAN only

## Troubleshooting
- `sudo tail -f /var/log/nginx/error.log`
- `docker compose logs -f api`
- `tail ~/steam-collector.log`
