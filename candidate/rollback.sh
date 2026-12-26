#!/usr/bin/env bash
# Rollback helper (see 08-rollback.md). Does nothing destructive without --yes.
# Usage: ./rollback.sh [--yes]
set -euo pipefail
B=$(cat "$HOME/Projects/omarchy-flclash/.last-backup" 2>/dev/null || true)
D="$HOME/.local/share/com.follow.clash"

echo "backup: $B"
echo "flclash data dir: $D"
echo "steps that will be performed with --yes:"
echo "  1. stop FlClash (pkill -f /usr/lib/flclash/FlClash; core follows)"
echo "  2. restore config.yaml + shared_preferences.json + database.sqlite from the backup"
echo "  3. gsettings proxy mode -> none"
echo "  4. systemctl restart systemd-resolved (restores stub -> AdGuard chain)"
echo "  5. nmcli connection up R314"

if [[ "${1:-}" != "--yes" ]]; then
  echo "(dry run; pass --yes to execute)"
  exit 0
fi
pkill -f '/usr/lib/flclash/FlClash' 2>/dev/null || true
sleep 2
cp -a "$B/config.yaml" "$B/shared_preferences.json" "$D/"
python3 - "$B/database.sqlite" "$D/database.sqlite" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1]); dst = sqlite3.connect(sys.argv[2])
src.backup(dst); dst.close(); src.close()
PY
gsettings set org.gnome.system.proxy mode 'none' 2>/dev/null || true
# resolved restart needs root; the prompt is labeled, never run unattended
if [ "$(id -u)" -eq 0 ]; then
  systemctl restart systemd-resolved
else
  omarchy-shell -q omarchy.polkit expect "systemctl restart systemd-resolved" "Restore the stub DNS chain after FlClash rollback" || true
  pkexec systemctl restart systemd-resolved || true
fi
nmcli connection up R314 || true
echo "rollback done. Restart FlClash from the app launcher when needed."
