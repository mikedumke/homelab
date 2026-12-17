# Phase 4: PostgreSQL on pi-db

## What I did
- Installed PostgreSQL from Ubuntu's repo: version **16**, which suggests pi-db runs Ubuntu 24.04. Config lives in `/etc/postgresql/16/main/`.
- Created database `appdb` and login role `appuser` (least privilege: only what the app needs). Also a personal superuser `mdumke` for practice.
- Opened it to the LAN:
  - `postgresql.conf`: `listen_addresses = '*'`. The default `localhost` means only programs on the Pi itself can connect.
  - `pg_hba.conf`: `host appdb appuser 192.168.68.0/24 scram-sha-256` (password login from the LAN only)
  - `sudo ufw allow from 192.168.68.0/24 to any port 5432 proto tcp`
  - `sudo systemctl restart postgresql`
- Tested from the laptop: `psql -h 192.168.68.86 -U appuser -d appdb`

## Steam tracker schema
- `games` (app_id, name, first_seen)
- `playtime_snapshots` (app_id, captured_on, total_minutes; one row per game per day)
- view `daily_playtime`: the difference between consecutive snapshots = minutes played that day

Grants, so the app can use tables that `postgres` owns:
```sql
GRANT SELECT, INSERT, UPDATE ON games, playtime_snapshots TO appuser;
GRANT SELECT ON daily_playtime TO appuser;
GRANT USAGE ON SEQUENCE playtime_snapshots_id_seq TO appuser;
```

## Backups
- `scripts/pg-backup.sh` (written on the laptop): `set -euo pipefail`, then `pg_dump -Fc appdb` into `/var/backups/postgres/appdb-<date>.dump`, and deletes dumps older than 14 days.
- Installed on pi-db: `scp` to `/tmp`, then `sudo install -m 750 -o root -g root /tmp/pg-backup.sh /usr/local/bin/`. Tested by hand, then scheduled with `sudo crontab -e` at `0 2 * * *` (2 AM).
- Copied off pi-db (3-2-1 rule): pi-app pulls them nightly at 4 AM with `rsync` over SSH (its own key) into `~/db-backups`, and keeps 30 days. There's deliberately no `--delete`, so an empty source can't wipe the copies. Occasionally copy them to the laptop too, outside the repo.
- Test a restore: `createdb appdb_test`, then `pg_restore -d appdb_test <file>`, check the data, then `dropdb appdb_test`.

## Q&A from this phase
- **Role vs user?** In PostgreSQL they're the same thing. A "user" is just a role that can log in (`LOGIN`). Roles without login are handy as permission groups.
- **What does "listening" mean?** Which network addresses PostgreSQL accepts connections on. `localhost` = the Pi only, `*` = all of its network interfaces. `pg_hba.conf` and ufw then decide who actually gets in.
- **psql "could not translate host name pi-db"?** SSH aliases only work for ssh. Use the IP, or add `192.168.68.86 pi-db` to the laptop's `/etc/hosts`.
- **Why no password for pg_dump in the script?** It connects locally through a socket. `local all postgres peer` means the Linux user `postgres` is trusted. Cron runs the script as root, and `sudo -u postgres` switches to that user.
- **Do I run the new SQL now, or wait for Steam data?** Create the tables now. The collector fills them later.
- **chmod basics:** r=4, w=2, x=1 per user/group/others. `755` for scripts, `644` for files, `600` for private keys and `.env`. Never `777`.
- **Does cron use server time?** Yes, the Pi's clock and time zone. Check with `timedatectl`.
