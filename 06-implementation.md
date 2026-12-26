# 06 — Implementation

Date: 2026-12-09. This document separates what was actually done from what is blocked.

## Done (approved, minimal)

| Change | Why | Verification |
|---|---|---|
| Installed `bind 9.20.31` (provides `dig`) via `pkexec pacman -S` | The machine had no DNS query tool; the audit needs `dig` (the user asked for it) | `dig -v` → `DiG 9.20.31`; `named` is `disabled` + `inactive` (no DNS server started) |
| Created `~/Projects/omarchy-flclash/` with reports, `tools/dnsq.py`, `tools/dotq.py`, `evidence/` | Deliverables + reproducible minimal DNS helpers | files present |
| Backup `~/Projects/omarchy-flclash/backup-20261209-082817/` | FlClash state rollback point | `config.yaml`, `shared_preferences.json`, consistent `database.sqlite` backup (sqlite backup API), saved network state |

**No network, DNS, route, firewall, TUN, or FlClash profile state was modified.**
`bind` only adds binaries; `named.service` was not enabled and stays inactive.

## Blocked (requires a usable profile first)

Everything that changes or tests FlClash behaviour cannot be implemented yet, because
`profiles` is empty and no proxy nodes exist:

1. Importing/creating a profile (needs subscription URL, profile file, or node credentials).
2. Applying the DNS override (05) to that profile via FlClash overrides.
3. Switching Rule/Global/Direct mode; enabling system proxy or TUN.
4. DNS leak re-tests under Rule/Global/TUN modes.
5. Proxy group and rule testing.

## When a profile exists (approval gates)

1. **Approval 1** after 05 is reviewed: import the profile; capture its effective YAML.
2. Re-run 02 checks against the real profile (compatibility, groups, rule order, DNS).
3. **Approval 2**: apply the DNS override only; test with system proxy, TUN off.
4. **Approval 3**: enable TUN (gvisor, `strict-route: false`), watch `ip route`, LAN reachability,
   and UFW counters; only then consider `strict-route: true`.
5. Independent verification per 07, then keep or roll back per 08.

## Configuration mechanisms to use

- FlClash UI/DB: profile import, per-profile overrides (`profiles.overrides`), scripts.
- Do **not** edit the provider's subscription YAML in place.
- Local controller stays loopback: `external-controller: 127.0.0.1:9090` with a generated `secret`;
  FlClash's current unix-socket controller (`/tmp/FlClashSocket_3464.sock`, mode `srw-------`) is
  already loopback-equivalent and stays.
- `allow-lan: false`, mixed port only on 127.0.0.1.
