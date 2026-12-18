# Phase 8: Monitoring with Prometheus and Grafana

## How it fits together
- **Exporters** are small programs on each Pi that publish metrics over HTTP:
  - `prometheus-node-exporter` on both Pis (port 9100): CPU, RAM, disk, temperature, network.
  - `prometheus-postgres-exporter` on pi-db (port 9187): connections, database size, query stats.
- **Prometheus** (on pi-app, in Docker) scrapes those every 15 s and stores the history.
- **Grafana** (on pi-app, in Docker) reads from Prometheus and draws dashboards and alerts.
- The firewall only lets pi-app read the exporters.

## Exporters
- Install: `sudo apt install prometheus-node-exporter` on both Pis. On pi-db also `sudo apt install prometheus-postgres-exporter`.
- Firewall on pi-db: `sudo ufw allow from 192.168.68.66 to any port 9100,9187 proto tcp`.
- Firewall on pi-app: Prometheus reaches pi-app's own exporter from inside its container, so also allow Docker's networks: `sudo ufw allow from 172.16.0.0/12 to any port 9100 proto tcp`.

### PostgreSQL exporter setup (pi-db)
The package starts the service, but it can't read anything until PostgreSQL has a role for it. No password is needed: the exporter runs as the Linux user `prometheus` and logs in over the local socket with peer auth, which the default `local all all peer` line in pg_hba already allows.
1. Create a read-only role. `pg_monitor` is PostgreSQL's built-in monitoring group:
   `sudo -u postgres psql -c "CREATE ROLE prometheus LOGIN; GRANT pg_monitor TO prometheus;"`
2. In `/etc/default/prometheus-postgres-exporter` (root-only, so use `sudo nano`), set:
   `DATA_SOURCE_NAME='user=prometheus host=/run/postgresql dbname=postgres'`
3. **Gotcha:** further down, the package's file also has an empty `DATA_SOURCE_NAME=''` line. The last line wins, so the empty one blanked out mine and the log said `empty dsn`. Delete it or put a `#` in front of it. To check: `sudo grep DATA_SOURCE /etc/default/prometheus-postgres-exporter` should show exactly one line without a `#`.
4. Restart: `sudo systemctl restart prometheus-postgres-exporter`
5. Check: `curl -s localhost:9187/metrics | grep '^pg_up'` should print `pg_up 1`.

### Reading the logs
- `journalctl` cuts long lines at the screen edge (a `>` at the end). Use `journalctl -u <service> -n 20 --no-pager` to see full lines.
- `Error loading config ... postgres_exporter.yml` is harmless, because that file is optional. `Failed to create PostgresCollector ... empty dsn` was the real problem.

## Prometheus + Grafana stack (pi-app)
`docker/monitoring/compose.yml`:
```yaml
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prom-data:/prometheus
    ports:
      - "127.0.0.1:9090:9090"
    restart: unless-stopped
  grafana:
    image: grafana/grafana
    environment:
      - GF_SERVER_ROOT_URL=http://192.168.68.66/grafana/
      - GF_SERVER_SERVE_FROM_SUB_PATH=true
    volumes:
      - grafana-data:/var/lib/grafana
    ports:
      - "127.0.0.1:3000:3000"
    restart: unless-stopped
volumes:
  prom-data:
  grafana-data:
```
`docker/monitoring/prometheus.yml`:
```yaml
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: node
    static_configs:
      - targets: ['192.168.68.86:9100', '192.168.68.66:9100']
  - job_name: postgres
    static_configs:
      - targets: ['192.168.68.86:9187']
```
- Both ports are bound to `127.0.0.1` on purpose. Docker-published ports skip ufw, and Grafana starts with admin/admin.
- Workflow: push from the laptop, `git pull` on pi-app, then `docker compose up -d` from the stack folder. Once the Ansible role existed, I ran `ansible-playbook site.yml` instead (see below).
- **YAML indentation matters:** `environment:` must be indented like `volumes:` (4 spaces), with its items at 6. At the wrong level, Compose says `additional properties 'environment' not allowed`. Use spaces, never tabs.

## Getting into Grafana
### SSH tunnel (how I started)
- `ssh -L 3000:localhost:3000 pi-app`, then open `http://localhost:3000` on the laptop. Type `exit` to close the tunnel.
- `-L 3000:localhost:3000` means "open port 3000 on my laptop and send it to port 3000 *as seen from pi-app*". To Grafana, the request comes from pi-app itself.
- `-N` gives a tunnel with no shell prompt (Ctrl+C closes it). Port 3000 busy on the laptop? Use `-L 3001:localhost:3000`.
- Prometheus works the same way: `ssh -N -L 9090:localhost:9090 pi-app`, then **Status → Targets** should show every target as **UP**.
- Shortcut: `alias grafana='ssh -N -L 3000:localhost:3000 pi-app'` in `~/.bashrc`.

### Behind Nginx (permanent)
- Changed the admin password first.
- Added the two `GF_SERVER_...` environment lines (above) and a `location /grafana/` block to the Nginx site file:
```nginx
    location /grafana/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
    }
```
- Now `http://192.168.68.66/grafana/` works from any device on the home network. Grafana still only listens on 127.0.0.1, and Nginx is the single entry point. Never port-forward this on the router.
- If you get a redirect loop or a blank page: the root URL must end in `/grafana/`, and `proxy_pass` must have no path after `:3000`.

## Dashboards
- Grafana keeps no data of its own. It reads a **data source** and draws **dashboards**.
- Data source: **Connections → Data sources → Add → Prometheus**, URL `http://prometheus:9090`. They're in the same compose stack, so they find each other by service name. Then **Save & test**.
- Imported community dashboards via **Dashboards → New → Import**, using the ID and my Prometheus data source:
  - **Node Exporter Full** (ID 1860): one Pi at a time, picked from the host dropdown.
  - **PostgreSQL Database** (ID 9628).
- The data source, dashboards and alerts live in the `grafana-data` volume, not in Git. (Grafana "provisioning" is a stretch goal.)

## Alerts
- **Alert rule** = a query plus a threshold, checked every minute. It goes Normal → Pending → **Firing** once the threshold has been crossed for the whole **pending period**. A **contact point** (email, Discord...) decides where the notification goes.
- **Disk over 80%:** **Alerting → Alert rules → New alert rule**, code query:
  `100 * (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})`, IS ABOVE 80, folder `Homelab`, evaluation group `homelab-1m` (1m), pending 1m.
- **Pi over 75 °C:** `max by (instance) (node_hwmon_temp_celsius)` IS ABOVE 75.
- **Testing:** a 50 GB file won't fill a 1 TB SSD, so I temporarily lowered the threshold to 2, watched the rule go to Firing, then set it back to 80.
- Optional notifications: a Discord webhook as a contact point. Treat the URL as a secret.

## Putting it all in Ansible
New roles, so a rebuild brings monitoring back:

| Role | Hosts | Does |
|---|---|---|
| `node_exporter` | pis | apt install, service enabled, ufw 9100 from pi-app only |
| `postgres_exporter` | db | apt install, creates the `prometheus` role if missing, writes `/etc/default/...` (whole file, so no stray empty DSN), restart handler, ufw 9187 |
| `monitoring` | app | copies `docker/monitoring/` to `/opt/monitoring`, `community.docker.docker_compose_v2` |

- `prometheus_server_ip: 192.168.68.66` lives in `group_vars/pis/vars.yml`, so it's typed once.
- The "create role" step is made safe to re-run: a `psql -tAc "SELECT 1 FROM pg_roles ..."` check (`changed_when: false`), then `CREATE ROLE` only `when` it returned nothing.
- The folder is still called `monitoring`, so Compose treats it as the same project. It reuses the same containers and volumes, so nothing was lost.
- I also filled in two roles that turned out to be **empty** since Phase 7:
  - `nginx`: the site file in `roles/nginx/files/api` (pulled from the Pi with `scp`), plus tasks for install, copy, `ln -s` (`file: state=link`), removing the default site, ufw 80 from the LAN, and the service. Its handler is `nginx -t && systemctl reload nginx`, so a typo can't take the site down.
  - `docker`: the Phase 5 commands as tasks (keyring, `docker.sources`, packages, service, `user: groups=docker append=true`). `append: true` matters, because without it Ansible would remove my other groups, including sudo.
- Reading `--diff`: **before** is the file on the Pi, and **after** is the source in my repo. `\ No newline at end of file` means my repo copy is missing a final newline.

## Problems I hit
| Problem | Cause | Fix |
|---|---|---|
| `pg_up 0`, `empty dsn` | The package's empty `DATA_SOURCE_NAME=''` line overrode mine | Comment it out (the role now writes the whole file) |
| `chmod: invalid mode: 'A+user:postgres:rx:allow'` | `become_user: postgres` needs the `acl` package to share temp files | Install `acl`, and add it to the common role |
| `acl : Depends: libacl1 (= ...build1) but ...build1.1 is to be installed` | pi-db's `ubuntu.sources` was missing `noble-updates`, so it never got bug-fix updates | Add `noble-updates` to the main block's `Suites:` line, then `apt update && apt upgrade` |
| `"/opt/monitoring" is not a directory` in `--check` | In a dry run, the copy only pretends to create the folder | `when: not ansible_check_mode` on the compose task |
| `additional properties 'environment' not allowed` | `environment:` indented at the wrong level | Indent it like `volumes:` |

### Smaller lessons
- `--check` never really installs anything, so install a missing prerequisite once with an ad-hoc command: `ansible db -b -m apt -a "name=acl state=present update_cache=true"` (`-b` = become, `-m` = module, `-a` = arguments).
- The `needrestart` list after an upgrade (my SSH sessions using old libraries) doesn't need a reboot. Only `/var/run/reboot-required` means one is needed.
- The second playbook run should show `changed=0`. That's the proof the roles match the real servers.

## Screenshots
Saved in `docs/images/` and linked from the README with relative paths (`![...](docs/images/...)`). Before committing, check them for anything private, since the repo is public.
