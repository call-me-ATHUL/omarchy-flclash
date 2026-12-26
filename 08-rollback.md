# 08 — Rollback

Date: 2026-12-09. Every change made in this audit is reversible.

## 1. `dig` / bind package (the only system change made)

```bash
omarchy-shell -q omarchy.polkit expect "pacman -Rns --noconfirm bind" "Remove bind installed for the DNS audit"
pkexec pacman -Rns --noconfirm bind
```

`named.service` was never enabled or started, so removal is clean. Leaving it installed is also
safe (binaries only; the server unit is `disabled`/`inactive`).

## 2. FlClash state

Backup: `~/Projects/omarchy-flclash/backup-20261209-082817/` (path recorded in
`~/Projects/omarchy-flclash/.last-backup`), containing `config.yaml`,
`shared_preferences.json`, a consistent `database.sqlite` copy and the network state.

```bash
# quit FlClash first (tray → Quit), then:
D=~/.local/share/com.follow.clash
B=$(cat ~/Projects/omarchy-flclash/.last-backup)
cp -a "$B/config.yaml" "$B/shared_preferences.json" "$D/"
python3 -c "import sqlite3,sys; s=sqlite3.connect('$B/database.sqlite'); d=sqlite3.connect('$D/database.sqlite'); s.backup(d)"
```

Or simply delete the imported profile in the FlClash UI (nothing else was changed in the app).

## 3. Future network changes (once approved and applied)

- TUN: toggle off in FlClash. If the UI is unreachable, the TUN device disappearing removes its
  routes: `pkexec ip link set Meta down` (or `pkill -f FlClashCore`; FlClash recreates the core).
- System proxy: FlClash UI toggle; fallback `gsettings set org.gnome.system.proxy mode 'none'`.
- DNS: `resolvectl flush-caches`; if FlClash changed system DNS, `resolvectl revert wlp61s0` and
  `systemctl restart systemd-resolved` restore the stub → AdGuard chain.
- Wi-Fi: `nmcli connection up R314`.

## 4. Full-system rollback

The machine keeps Snapper rollback points: snapshot #2 `pre-zero-trust-hardening`, #3 after hardening.
`pkexec snapper -c root rollback <N>` then reboot. Backups of the pre-hardening config live in
`/root/hardening-backup-20261209/`. This audit made no change that requires it.

## Safety rule

Never disable the existing network connection without a tested recovery path. Wi-Fi plus the local
AdGuard resolver keep working even with FlClash fully stopped; TUN is the only component capable of
breaking connectivity, hence its staged approval gates in 06.
