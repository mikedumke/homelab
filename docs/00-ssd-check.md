# Phase 0: Check and wipe the old SSDs (Pop!_OS laptop)

## What I did
- Connected each old SATA SSD to the Pop!_OS laptop with a Sabrent USB 3.0-to-SATA adapter.
- Mounted it read-only, copied off anything worth keeping, then checked its health with SMART.
- Wiped both drives so they're ready to be boot drives for the Pis.

## Results
| Drive | Becomes | SMART | Power-on hours | Power cycles | Wear |
|---|---|---|---|---|---|
| Samsung 1 TB SSD | pi-db | PASSED | 2,086 | 385 | wear-leveling raw value 3 (healthy) |
| Crucial MX100 256 GB | pi-app | PASSED | 18,356 | 2,667 | 15% lifetime remaining |

The Crucial is well used. It's fine for a lab, but worth keeping an eye on, and pi-app is the easier Pi to rebuild if it dies.

## Useful commands
- `lsblk`: list drives and partitions, to find the SSD (for example `/dev/sda`)
- `sudo smartctl -a /dev/sdX`: full SMART health report
- `sudo mount -o ro /dev/sdX1 /mnt/old`: mount read-only to rescue files
- `sudo umount /mnt/old`: unmount before wiping

## Q&A from this phase
- **The laptop froze when I plugged the SSD in.** The adapter was on the Dell K16A dock. Plugged straight into the laptop's USB port, it works fine. Keep SSDs off that dock.
- **lsblk shows two partitions. Is that OK?** Yes. They're left over from the drive's old life. The wipe and the Phase 1 flash replace them.

## Notes
- Don't put drive serial numbers in this public repo.
