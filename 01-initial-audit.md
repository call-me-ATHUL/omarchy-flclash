# 01 — Initial Audit (read-only)

Date: 2026-12-09 ~08:15–08:21 +03 (Asia/Riyadh)
Host: Omarchy (Arch-based) laptop, kernel `7.3.6-15-omarchy`, Hyprland 0.57.2, 8 CPUs, 23 GiB RAM.
Method: read-only inspection (`pacman`, `ps`, `ss`, `ip`, `resolvectl`, `systemctl`, config files in `$HOME`).
No networking, DNS, firewall, profile or TUN state was modified.

## System

| Item | Observed |
|---|---|
| OS | Omarchy 4.6.0 (`ID=omarchy`, `ID_LIKE=arch`) |
| Kernel | 7.3.6-15-omarchy |
| Compositor | Hyprland 0.57.2 |
| Time zone | Asia/Riyadh (+03) |

## FlClash

| Item | Observed |
|---|---|
| Package | `flclash-bin 0.9.5-1` (pacman, installed 2026-12-09 07:27) |
| GUI binary | `/usr/lib/flclash/FlClash` (pid 17610, running since 07:29) |
| Core binary | `/usr/lib/flclash/FlClashCore` (pid 17938, arg `/tmp/FlClashSocket_3464.sock`) |
| Core version | **Mihomo v1.19.34** (version string embedded in `FlClashCore`; `strings` shows `mihomo`, `clash.meta` identifiers) |
| Helper | `/usr/lib/flclash/FlClashHelperService` (present, not running) |
| Data dir | `~/.local/share/com.follow.clash/` |
| Config file | `~/.local/share/com.follow.clash/config.yaml` (127 bytes: `mixed-port: 7890`, all other ports 0, `allow-lan: false`) |
| Settings | `shared_preferences.json` (JSON-in-JSON `flutter.config`) |
| Profile store | `database.sqlite` tables: `profiles, proxy_groups, rules, scripts, clash_providers, custom_proxies, proxy_dialers, ...` |

### FlClash state (critical)

- `profiles` table: **0 rows**. `currentProfileId` in settings: **null**.
- `proxy_groups`, `rules`, `scripts`, `clash_providers`, `custom_proxies`: **0 rows**.
- No profile YAML/Clash config exists anywhere under `$HOME` (searched `*.yaml|*.yml` containing `^proxies:`).
- Preferences: `systemProxy: true`, `vpnProps.enable: true`, `vpnProps.ipv6: false`,
  `vpnProps.dnsHijacking: false`, `bypassPrivateRoute: true`, `appendSystemDns: false`.
- Despite those preference flags, **nothing is actually active**:
  - No listener on `7890` (mixed port) or any controller port; core holds only the unix socket fd
    `/tmp/FlClashSocket_3464.sock` (mode `srw-------`).
  - No TUN interface exists (`ip link` shows only `lo`, `enp0s31f6` DOWN, `wlp61s0`).
  - GNOME/GTK system proxy is `'none'` (`gsettings get org.gnome.system.proxy mode`).
- Conclusion: FlClash is installed and its GUI+core processes run, but **no profile is loaded and no
  traffic is being proxied or intercepted**.

## Network

| Item | Observed |
|---|---|
| Interface | `wlp61s0` (Wi-Fi) UP, `192.168.10.234/24`, router `192.168.10.1` |
| Ethernet | `enp0s31f6` NO-CARRIER (DOWN) |
| Default route | `192.168.10.1 dev wlp61s0` metric 600 |
| IPv6 | Link-local `fe80::…/64` only. **No global IPv6 address, no IPv6 default route** (router does not hand out global IPv6) |
| NetworkManager | Active, connection profile `R314` (Wi-Fi), `ipv4/ipv6.ignore-auto-dns yes` |
| VPN | None running; `sshd`, Docker, avahi, VPN units disabled/masked by the machine's zero-trust hardening |

## DNS

| Item | Observed |
|---|---|
| `/etc/resolv.conf` | symlink → `/run/systemd/resolve/stub-resolv.conf`, `nameserver 127.0.0.53` |
| systemd-resolved | Active, stub listener on `127.0.0.53`, `127.0.0.54`, `[::1]` |
| resolved upstream | `DNS=127.0.0.1 ::1` (from `/etc/systemd/resolved.conf.d/99-zero-trust.conf`), `DNSOverTLS=no`, `DNSSEC=allow-upstream`, `FallbackDNS=` (empty) |
| AdGuard Home | Active, loopback-only on `127.0.0.1:53` + `[::1]:53`, UI `127.0.0.1:3000`; per owner README upstreams are Cloudflare+Quad9 DoH, DNSSEC on |
| NetworkManager global DNS | `/etc/NetworkManager/conf.d/20-omarchy-dns.conf` lists Google `8.8.8.8/8.8.4.4`; `resolvectl` shows it is **not** in effect (resolved uses 127.0.0.1/::1 only) |
| Router DNS | `192.168.10.1` answers (ISP/router resolver) |
| Browser DoH | Chrome/Chromium `dns_over_https.mode` unset (browser default) |

Observed resolution chain: application → `127.0.0.53` (systemd-resolved stub) → `127.0.0.1` (AdGuard Home) → encrypted upstream (per owner README: Cloudflare+Quad9 DoH).
Verified working: `dnsq example.com @127.0.0.1` answered in ~72 ms (cache miss), `@127.0.0.53` ~0.6 ms (cached), router `@192.168.10.1` ~82 ms.

## Firewall

- UFW enabled (`/etc/ufw/ufw.conf ENABLED=yes`), `hardening-fw.service` adds nft table `inet hardening`
  (input priority -100): default-deny input, loopback-only trust, drop off-loopback DNS/mDNS/LLMNR.
- `netguard.service` (eBPF monitor on `wlp61s0`) is active per unit definition; it is a monitor, not a proxy.
- Any FlClash TUN/route change would interact with these rules; UFW default deny incoming is unaffected by
  outbound proxying, but policy routing/redirect rules must be checked before enabling TUN.

## Secrets handling

Profile URLs, credentials, node UUIDs/keys never printed. `database.sqlite` contains no profiles at all.
All reports will continue to redact such fields.
