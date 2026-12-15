#!/usr/bin/env bash
set -euo pipefail
mkdir -p /var/backups/postgres
sudo -u postgres pg_dump -Fc appdb > /var/backups/postgres/appdb-$(date +%F).dump
find /var/backups/postgres -name '*.dump' -mtime +14 -delete
