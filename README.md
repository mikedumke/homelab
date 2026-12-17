# Homelab: Raspberry Pi server cluster

A two-node home server lab built on Raspberry Pi 5s booting from recycled SATA SSDs. It runs a real project, a **Steam playtime tracker**. Each night it pulls my game stats from the Steam Web API, stores them in PostgreSQL, and serves them through a containerized Python API behind Nginx. Everything is configured with Ansible.

I built it to get hands-on with Linux server administration, databases, containers and infrastructure as code. Every step is documented in [`docs/`](docs/).

## Architecture

```mermaid
flowchart LR
    Laptop["Pop!_OS laptop<br/>(Ansible controller, dev)"]
    Steam["Steam Web API"]
    subgraph LAN["Home network"]
        subgraph app["pi-app"]
            Nginx["Nginx :80"] --> API["FastAPI container<br/>127.0.0.1:8000"]
            Collector["collector.py<br/>(nightly cron)"]
        end
        subgraph db["pi-db"]
            PG[("PostgreSQL 16<br/>appdb")]
            Backup["pg-backup.sh<br/>(nightly cron)"]
        end
    end
    Laptop -- SSH / Ansible --> app
    Laptop -- SSH / Ansible --> db
    Collector -- HTTPS --> Steam
    Collector -- writes --> PG
    API -- reads --> PG
    Backup -. rsync copy .-> app
```

## Hardware

| | pi-db | pi-app |
|---|---|---|
| Board | Raspberry Pi 5, 8 GB | Raspberry Pi 5, 8 GB |
| Storage | Samsung 1 TB SATA SSD over USB 3 | Crucial MX100 256 GB SATA SSD over USB 3 |
| Power | Official 27 W USB-C | Official 27 W USB-C |
| Role | Database, backups | App, reverse proxy, backup copies |

Both SSDs came from an old desktop. I checked them with SMART before reusing them ([Phase 0](docs/00-ssd-check.md)).

## Tech stack

- **OS:** Ubuntu Server LTS, booting from USB SSD
- **Security:** SSH keys only, ufw firewall limited to the LAN, secrets kept out of Git (`.env`, Ansible Vault)
- **Database:** PostgreSQL 16, least-privilege app role, nightly `pg_dump` backups copied off-host
- **App:** Python 3, FastAPI, psycopg, Docker + Compose, Nginx reverse proxy
- **Automation:** Ansible roles (`common`, `postgres`, `docker`, `nginx`), Vault for secrets, tested against VMs before the Pis

## What it does

| Endpoint | Returns |
|---|---|
| `/games` | Every game with its total playtime |
| `/played?days=7` | What I played in the last N days |
| `/games/<app_id>/daily` | One game, minutes per day |
| `/docs` | Interactive API docs (FastAPI) |

**Nightly schedule:**

| Time | Where | Job |
|---|---|---|
| 2:00 AM | pi-db | `pg_dump` backup, keeps 14 days |
| 3:30 AM | pi-app | Steam collector saves today's snapshot |
| 4:00 AM | pi-app | `rsync` pulls the backups from pi-db, keeps 30 days |

Steam only reports total minutes per game. The schema stores one snapshot per game per day, and a SQL view (`daily_playtime`, using `LAG()`) turns those into minutes played per day.

## Repository layout

```
ansible/   inventory, site.yml, roles/, group_vars/ (secrets encrypted with Vault)
app/       FastAPI app, Steam collector, Dockerfile
docker/    Compose stacks
scripts/   backup script
docs/      step-by-step notes for each phase
```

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
| 8 | Monitoring with Prometheus and Grafana *(next)* |

## Problems I hit and solved

- **Boot loop on first power-up.** The boot screen showed a 3 A supply. A Pi 5 booting from a USB SSD needs the 27 W (5 A) supply.
- **Laptop froze when the SSD was plugged in.** The USB-SATA adapter misbehaved behind a docking station, and worked when plugged in directly.
- **fail2ban crashing at startup.** A packaging bug with newer Python. I removed it, since SSH is key-only and limited to the LAN.
- **API returned 500 "permission denied".** The tables were owned by `postgres`. Fixed with explicit `GRANT`s, which is least privilege in practice.
- **Docker ports bypass ufw.** The app binds to `127.0.0.1` only, and Nginx is the single entry point.

## Next steps

- [ ] Phase 8: Prometheus + Grafana with node and PostgreSQL exporters
- [ ] Restrict the admin database role to a single IP
- [ ] Automate the database, roles and grants with `community.postgresql`
- [ ] HTTPS on Nginx
- [ ] A small dashboard for the Steam data
