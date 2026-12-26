# 02 — Profile Analysis

Date: 2026-12-09. Method: read-only inspection of `~/.local/share/com.follow.clash/database.sqlite`,
`shared_preferences.json`, the FlClashCore binary, and a filesystem search for profile YAML files.

## What exists

| Store | Content |
|---|---|
| `profiles` | **0 rows** |
| `proxy_groups` | 0 rows |
| `rules` | 0 rows |
| `scripts` | 0 rows |
| `clash_providers` | 0 rows |
| `custom_proxies` | 0 rows |
| `proxy_dialers` | 0 rows |
| `currentProfileId` | `null` |
| Profile YAML files under `$HOME` | **none** (`grep -rl '^proxies:' --include='*.yaml' --include='*.yml' ~`) |

## Core capability (Mihomo v1.19.34, embedded in FlClashCore)

Protocol identifiers present in the core binary (strings evidence): `vmess`, `vless`, `trojan`,
`hysteria`, `hysteria2`, `tuic`, `shadowsocks`, `wireguard`, `ssh`, `socks5`, `http`,
`anytls`, `masque`, `sudoku`, `trusttunnel`.
DNS schema keys present: `default-nameserver`, `nameserver-policy`, `proxy-server-nameserver`,
`proxy-server-nameserver-policy`, `direct-nameserver`, `respect-rules`, `enhanced-mode`,
`fake-ip-filter`, `dns-hijack`, `fallback-filter`.
Geo assets are bundled in the app data dir (`GEOIP.dat`, `GEOSITE.dat`, `GEOIP.metadb`, `ASN.mmdb`).

## Profile-level items requested by the mission

| Item | Result |
|---|---|
| Profile type/format | N/A — no profile |
| Proxy groups / selection behaviour | N/A |
| Rule ordering / default policy | N/A |
| Direct/proxy/block behaviour | N/A |
| DNS configuration | N/A (only the 127-byte runtime `config.yaml` with `mixed-port: 7890`) |
| TUN settings / DNS hijacking | N/A (preference `vpnProps.dnsHijacking=false`, nothing active) |
| IPv6 behaviour | N/A |
| Fake-IP vs redir-host | N/A |
| GeoIP/GeoSite rule-set deps | N/A |
| Remote rule-set/subscription deps | N/A |
| Overrides changing effective config | N/A (overrides column exists in `profiles` schema; no rows) |

## Compatibility with installed core

Not assessable without a profile. The installed core is Mihomo 1.19.34 (current-generation
Clash.Meta schema); a Clash.Meta-format profile from any mainstream provider would be
compatible, but this must be checked against the actual YAML after import.

## FlClash mechanisms available for future work (from DB schema)

- `profiles.overrides` and `profiles.extend_type`/`script_id`/`match_target`/`exit_targets`:
  per-profile overrides/merge/script support, so a provider subscription need **not** be rewritten.
- `scripts` table: JS scripts attachable to profiles.
- `clash_providers` table: rule-set providers.
- `selected_map`, `unfold_set`: proxy group selections.

## Missing information (blocking)

1. A subscription URL or an imported profile file containing real proxy servers, or
2. Manually entered proxy server(s) (protocol, host, port, credentials), or
3. Nothing, if this machine is meant to run without a proxy.

No proxy servers are invented and no subscription credentials are fabricated in this report set.
