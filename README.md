# Homelab: Raspberry Pi server cluster

A two-node home server lab built on Raspberry Pi 5s booting from recycled SATA SSDs. It runs a real project, a **Steam playtime tracker**. Each night it pulls my game stats from the Steam Web API, stores them in PostgreSQL, and serves them through a containerized Python API behind Nginx. Prometheus and Grafana watch both Pis, and everything is configured with Ansible.

A second, smaller app, **Ride or Play**, checks the Tahoe snow forecast and posts to Discord: go snowboarding, or play a game I've barely touched. It gets the games from the Steam tracker's API. It posts every morning from pi-app, and a Discord bot answers slash commands for the same forecast and game picks at any time.

I built it to get hands-on with Linux server administration, databases, containers and infrastructure as code. Every step is documented in [`docs/`](docs/).

## Architecture

```mermaid
flowchart LR
    Laptop["Pop!_OS laptop<br/>(Ansible controller, dev)"]
    Steam["Steam Web API"]
    Meteo["Open-Meteo API"]
    Discord["Discord"]
    subgraph LAN["Home network"]
        subgraph app["pi-app"]
            Nginx["Nginx :80"] --> API["FastAPI container<br/>127.0.0.1:8000"]
            Collector["collector.py<br/>(nightly cron)"]
            Ride["ride_or_play.py<br/>(morning cron)"] -- reads games --> API
            Bot["ride_or_play_bot.py<br/>(always on)"] -- reads games --> API
            Prom["Prometheus"] --> Graf["Grafana<br/>/grafana/"]
            Nginx --> Graf
        end
        subgraph db["pi-db"]
            PG[("PostgreSQL 16<br/>appdb")]
            Backup["pg-backup.sh<br/>(nightly cron)"]
            Exp["node + postgres<br/>exporters"]
        end
    end
    Laptop -- SSH / Ansible --> app
    Laptop -- SSH / Ansible --> db
    Collector -- HTTPS --> Steam
    Collector -- writes --> PG
    Ride -- snow forecast --> Meteo
    Ride -- posts by webhook --> Discord
    Bot -- snow forecast --> Meteo
    Bot <-- slash commands --> Discord
    API -- reads --> PG
    Backup -. rsync copy .-> app
    Prom -- scrapes --> Exp
```

## Dashboards

Grafana dashboards fed by Prometheus. Node exporter metrics come from both Pis, and PostgreSQL metrics from pi-db.

![Node Exporter Full dashboard](docs/images/grafana_node_exporter_full.png)

![PostgreSQL Database dashboard](docs/images/grafana_postgresql_database.png)

Alert rules fire when an SSD passes 80% full or a Pi passes 75 °C.

## Hardware

| | pi-db | pi-app |
|---|---|---|
| Board | Raspberry Pi 5, 8 GB | Raspberry Pi 5, 8 GB |
| Storage | Samsung 1 TB SATA SSD over USB 3 | Crucial MX100 256 GB SATA SSD over USB 3 |
| Power | Official 27 W USB-C | Official 27 W USB-C |
| Role | Database, backups, exporters | App, reverse proxy, monitoring, backup copies |

Both SSDs came from an old desktop. I checked them with SMART before reusing them ([Phase 0](docs/00-ssd-check.md)).

## Tech stack

- **OS:** Ubuntu Server LTS, booting from USB SSD
- **Security:** SSH keys only, ufw firewall limited to the LAN, secrets kept out of Git (`.env`, Ansible Vault)
- **Database:** PostgreSQL 16, least-privilege app role, nightly `pg_dump` backups copied off-host
- **App:** Python 3, FastAPI, psycopg, Docker + Compose, Nginx reverse proxy
- **Scripting:** Ride or Play's morning script uses only Python's standard library, with the Open-Meteo API and a Discord webhook. Its bot uses discord.py
- **Monitoring:** Prometheus, Grafana (dashboards + alerts), node exporter, postgres exporter with a read-only `pg_monitor` role
- **Automation:** Ansible roles (`common`, `postgres`, `docker`, `nginx`, `node_exporter`, `postgres_exporter`, `monitoring`, `homelab_repo`, `steam_tracker`, `ride_or_play`, `backups`), Vault for secrets, tested against VMs before the Pis

## What it does

| Endpoint | Returns |
|---|---|
| `/games` | Every game with its total playtime |
| `/played?days=7` | What I played in the last N days |
| `/games/<app_id>/daily` | One game, minutes per day |
| `/docs` | Interactive API docs (FastAPI) |
| `/grafana/` | Monitoring dashboards (home network only) |

**Discord commands** (Ride or Play bot):

| Command | Returns |
|---|---|
| `/rideorplay` | Where to ride, or games to play if there isn't much snow |
| `/forecasts` | Daily snowfall for every mountain, for the next 1 to 7 days (3 by default) |
| `/randomgame` | 1 to 25 random games from my Steam library (3 by default) |

**Daily schedule:**

| Time | Where | Job |
|---|---|---|
| 2:00 AM | pi-db | `pg_dump` backup, keeps 14 days |
| 3:30 AM | pi-app | Steam collector saves today's snapshot |
| 4:00 AM | pi-app | `rsync` pulls the backups from pi-db, keeps 30 days |
| 6:30 AM | pi-app | Ride or Play posts the snow forecast or a game pick to Discord |

Steam only reports total minutes per game. The schema stores one snapshot per game per day, and a SQL view (`daily_playtime`, using `LAG()`) turns those into minutes played per day.

## Repository layout

```
apps/      one folder per app, with everything it needs to build and run
  steam-tracker/   compose.yaml, compose.dev.yaml, Dockerfile, schema.sql, src/ (API + collector)
  ride-or-play/    compose.yaml, Dockerfile, requirements.txt, src/ (morning script + Discord bot)
infra/     lab-wide services (monitoring: Prometheus + Grafana)
ansible/   inventory, site.yml, roles/, group_vars/ (secrets encrypted with Vault)
scripts/   backup script
docs/      step-by-step notes for each phase, images/ for screenshots
```

Each app's secrets live in a git-ignored `.env` next to its compose file, with a committed `.env.example` showing the settings. On pi-app, Ansible writes the `.env` from Vault. See [Phase 9](docs/09-directory-restructure.md) for why the repo is laid out this way.

## Run it locally

Changes are tested on the laptop before they reach the Pis, against a throwaway PostgreSQL built from `schema.sql`:

```bash
cd apps/steam-tracker
docker compose -f compose.yaml -f compose.dev.yaml up --build
docker compose -f compose.yaml -f compose.dev.yaml run --rm api python collector.py
curl localhost:8000/games
```

`compose.dev.yaml` is only used on the laptop. pi-app reads `compose.yaml` alone.

Ride or Play needs no database, only a `.env` with a Discord webhook URL, a bot token and the address of the Steam tracker's `/games`:

```bash
cd apps/ride-or-play
docker compose build
docker compose run --rm app   # the morning script, posts a real message
docker compose up bot         # the bot, Ctrl+C to stop
```

Name the service with `up`. Plain `docker compose up` starts both, so it posts the forecast too.

## Rebuild from scratch

```bash
cd ansible
ansible-playbook site.yml --check --diff   # preview the changes
ansible-playbook site.yml                  # apply
```

The roles are idempotent: a second run reports `changed=0`. I test changes against two Ubuntu VMs (KVM/libvirt on a Fedora laptop) with a separate `inventory-lab.ini` before running them on the Pis.

## Build log

| Phase | Topic |
|---|---|
| [0](docs/00-ssd-check.md) | Check and wipe the old SSDs |
| [1](docs/01-os-install.md) | Ubuntu Server, USB SSD boot |
| [2](docs/02-ssh-security.md) | SSH keys, firewall, fixed IPs |
| [3](docs/03-github-portfolio.md) | This repo, secrets handling |
| [4](docs/04-postgresql-database.md) | PostgreSQL, schema, backups |
| [5](docs/05-docker-pi-app.md) | Docker and Compose |
| [6](docs/06-python-app.md) | Python API behind Nginx |
| [7](docs/07-ansible-work.md) | Ansible roles and Vault |
| [8](docs/08-monitoring.md) | Monitoring with Prometheus and Grafana, alerts |
| [9](docs/09-directory-restructure.md) | Repo restructure: one folder per app, local dev testing |
| [10](docs/10-ride-or-play.md) | Ride or Play: first Python project, snow forecast and game picker to Discord, then a bot with slash commands |

## Problems I hit and solved

- **Boot loop on first power-up.** The boot screen showed a 3 A supply. A Pi 5 booting from a USB SSD needs the 27 W (5 A) supply.
- **Laptop froze when the SSD was plugged in.** The USB-SATA adapter misbehaved behind a docking station, and worked when plugged in directly.
- **fail2ban crashing at startup.** A packaging bug with newer Python. I removed it, since SSH is key-only and limited to the LAN.
- **API returned 500 "permission denied".** The tables were owned by `postgres`. Fixed with explicit `GRANT`s, which is least privilege in practice.
- **Docker ports bypass ufw.** The app and Grafana bind to `127.0.0.1` only, and Nginx is the single entry point.
- **Postgres exporter reported `pg_up 0`.** The package's config file ends with an empty `DATA_SOURCE_NAME=''` line that overrode mine. The Ansible role now writes the whole file.
- **apt couldn't install `acl` because of a version mismatch.** pi-db's apt sources were missing `noble-updates`, so it had been missing bug-fix updates all along. I fixed the sources and upgraded.
- **Ansible `become_user: postgres` failed with an odd `chmod` error.** It needs the `acl` package, which is now part of the common role.
- **Hand-set permissions had drifted.** When the new `app` role ran, it showed that `.env` (database password and Steam key) was readable by every account on the Pi (`0664`), and that the backup folder was world-readable (`0755`). The role now enforces `0600` and `0750` on every run, so a manual change can't quietly loosen them again.
- **A leftover task would have stopped rebuilds.** While splitting the `app` role into `homelab_repo`, `steam_tracker` and `backups`, a second copy of the git task stayed in `steam_tracker`. It would have re-registered `repo` as unchanged, so new code would be pulled but never built. Removed it, and checked the task list with `--list-tasks`.
- **Two roles were empty.** Running the roles against the live servers showed that `docker` and `nginx` had never been filled in. Both are written now.
- **Discord post failed with `unknown url type`.** The script had been given the placeholder from `.env`, not the real webhook URL. I put in the real one and loaded the file again, because a terminal keeps the old value until you do.
- **The Discord bot froze while it fetched forecasts.** The fetching code is ordinary blocking Python, so no other command could be answered until it finished. The bot now replies "thinking..." straight away (`defer`) and does the slow work in a separate thread (`asyncio.to_thread`).

## Next steps

- [x] Phase 8: Prometheus + Grafana with node and PostgreSQL exporters, alerts
- [x] Phase 9: one folder per app, local dev database, Ansible roles split up
- [x] Phase 10: Ride or Play, posting to Discord every morning, plus a bot with slash commands
- [ ] Discord reaction bot as the third app (`apps/reaction-bot/`, `reaction_bot` role)
- [ ] Restrict the admin database role to a single IP
- [ ] Automate the database, roles and grants with `community.postgresql`
- [ ] HTTPS on Nginx
- [ ] A small dashboard for the Steam data
- [ ] Grafana provisioning, so data sources and dashboards live in Git
