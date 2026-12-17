# Phase 2: SSH, firewall and fixed IPs

## What I did
- **Fixed IPs** via DHCP reservations in the router (likely a TP-Link Deco): pi-db = `192.168.68.86`, pi-app = `192.168.68.66`. The router always hands each Pi the same address, and nothing is configured on the Pi itself.
- **SSH aliases** in `~/.ssh/config` on the laptop, so `ssh pi-db` works:
  ```
  Host pi-db
      HostName 192.168.68.86
      User <pi-user>
  Host pi-app
      HostName 192.168.68.66
      User <pi-user>
  ```
  These names only work for `ssh`/`scp`. Other tools (`psql`, browsers) need the IP, or lines in `/etc/hosts`.
- **Updates:** `sudo apt update && sudo apt full-upgrade`
- **Firewall (ufw):** block everything incoming except SSH from my LAN:
  ```
  sudo ufw default deny incoming
  sudo ufw default allow outgoing
  sudo ufw allow from 192.168.68.0/24 to any port 22 proto tcp
  sudo ufw enable
  sudo ufw status verbose
  ```
- **Time zone:** `timedatectl`, then `sudo timedatectl set-timezone <Area/City>` so cron times are local.

## Health-check commands
| Command | What it shows | When |
|---|---|---|
| `htop` | Live CPU, RAM and processes (q to quit) | Pi feels slow |
| `df -h` | Disk space per drive | Before big installs, or when writes fail |
| `free -h` | Memory and swap | Out-of-memory crashes |
| `systemctl list-units --failed` | Services that crashed | First check after a reboot |
| `journalctl -u ssh` | Logs for one service | Login problems |
| `less /var/log/auth.log` | Logins and sudo use | Who tried to log in |
| `sudo vcgencmd get_throttled` | Power/heat throttling (`0x0` = fine) | Random freezes |

## Q&A from this phase
- **Access from outside my network?** Not by opening router ports. Later, Tailscale or a Cloudflare Tunnel.
- **fail2ban keeps crashing (`No module named 'asynchat'`).** It's a packaging bug with newer Python (Launchpad #2055114). Since SSH is key-only and limited to the LAN, I removed it: `sudo apt remove fail2ban`. The Ansible role no longer installs it either.
- **It showed "active" but `list-units` said failed?** It was crashing right after each start.
