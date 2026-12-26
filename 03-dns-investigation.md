# 03 — DNS Investigation

Date: 2026-12-09 08:20–08:30 +03. Tools: `dig` 9.20.31 (installed during this audit), `resolvectl`,
minimal Python DNS client (`tools/dnsq.py`) for pre-install checks, `curl` 8.23.0.
Raw evidence: `evidence/phase3-*.txt`.

## The actual DNS path on this machine (verified)

```
application
  └─ getaddrinfo / resolv.conf
       └─ 127.0.0.53:53        systemd-resolved stub (resolv.conf → stub-resolv.conf)
            └─ 127.0.0.1:53   AdGuard Home (also [::1]:53), loopback-only
                 └─ encrypted upstream (DoH; per owner hardening README: Cloudflare + Quad9, DNSSEC on)
router 192.168.10.1:53  ← NOT in the active path; answers only when queried explicitly
```

Evidence:
- `/etc/resolv.conf` → `/run/systemd/resolve/stub-resolv.conf`, `nameserver 127.0.0.53`.
- `resolvectl status`: Global DNS Servers `127.0.0.1 ::1`; links have no DNS (NM `ignore-auto-dns yes`).
- `resolvectl query example.com`: answered via protocol DNS from the stub.
- Listeners: `127.0.0.53:53`, `127.0.0.54:53`, `127.0.0.1:53`, `[::1]:53` (systemd-resolved + AdGuard).
- AdGuard behavior visible from outside:
  - `doubleclick.net` via 127.0.0.1 → `0.0.0.0` (blocked locally by AdGuard filter list; every public resolver returns a real Google IP). This proves AdGuard is answering and filtering, not merely forwarding.
  - `dnssec-failed.org` via 127.0.0.1 → `SERVFAIL` (DNSSEC validation in the path).
  - Random `*.invalid` via 127.0.0.1 → `NXDOMAIN` (no NXDOMAIN hijack).
- Upstream transport encryption inside AdGuard is **not directly observable** from the `athul` user
  (AdGuard runs as user `adguardhome`; no process/socket attribution without root). At query time no
  established 443/853 sockets to resolver IPs were visible from the outside either way
  (`ss -tn`). Therefore: AdGuard→upstream encryption is stated per the machine's owner configuration
  (README), not independently proven in this audit. Behaviour proves AdGuard answers queries.

## DNS leak matrix

| State | Result | Evidence |
|---|---|---|
| 1. FlClash disabled | **TESTED (current state)**. All app lookups observed go to 127.0.0.53 → AdGuard. IPv6 resolvers unreachable (no global IPv6). | above |
| 2. FlClash Rule mode | **INCONCLUSIVE** — impossible: no profile exists, proxy cannot start. | 01/02 audit |
| 3. FlClash Global mode | **INCONCLUSIVE** — same reason. | 01/02 audit |
| 4. TUN enabled | **INCONCLUSIVE** — same reason. No TUN interface exists. | `ip link` |
| 5. TUN off + system proxy | **INCONCLUSIVE** — same reason. `gsettings ... proxy mode` = `none`; no mixed-port listener. | phase 1 |
| 6. IPv4 | TESTED: path above; all resolver candidates reachable over IPv4 (UDP+TCP 53, 853, DoH 443). | phase3-dig-basic, phase3-extra |
| 7. IPv6 | TESTED: **no global IPv6 connectivity** (link-local only; `dig @2606:4700:4700::1111` → network unreachable). IPv6 DNS leaks are effectively impossible until the router provides IPv6. | phase3-extra |
| 8. Browser DoH on/off | Chrome/Chromium `dns_over_https.mode` unset (default). Not toggled (would modify user config). | Preferences read |

## Five distinct findings

1. **DNS configured**: systemd-resolved stub → AdGuard loopback (`99-zero-trust.conf`, README).
   Also note: NetworkManager carries a stale Google-DNS global config
   (`/etc/NetworkManager/conf.d/20-omarchy-dns.conf`, 8.8.8.8/8.8.4.4) which is **not in effect**
   because resolved is in stub mode and owns resolv.conf.
2. **DNS requested by the application**: observed for all standard libc lookups → 127.0.0.53.
   Browser/apps with their own DoH could bypass this; Chrome's DoH is at browser default, so no
   evidence of a bypass today. Not exhaustively provable without root packet capture.
3. **DNS intercepted by FlClash**: **NO** — FlClash has no profile, no DNS hijack, no TUN.
4. **DNS forwarded to an upstream resolver**: AdGuard forwards (encrypted per owner config);
   upstream identity not externally observable from this account.
5. **Resolver observed by an external test**: NOT RUN. No external vantage point (a DNS-leak
   website) was used; the browser tooling isn't attached in this terminal session. Marked
   INCONCLUSIVE, not clean.

## Resolver identity probes (CHAOS `id.server`)

| Server | Identity | Note |
|---|---|---|
| 1.1.1.1 / 1.0.0.1 / 1.1.1.2 / 1.1.1.3 | `ruh04` | Cloudflare Riyadh PoP |
| 9.9.9.9 | `res100.ruh` | Quad9 Riyadh PoP |
| 8.8.8.8 | (no answer, SERVFAIL to CHAOS) | Google does not disclose |
| 127.0.0.1 (AdGuard) | timeout for CHAOS | AdGuard rejects CH class |
| 192.168.10.1 (router) | SERVFAIL | no CH support |

## NXDOMAIN hijacking

`nx-<random>.invalid` → `NXDOMAIN` on 1.1.1.1, 1.1.1.2, 8.8.8.8, 9.9.9.9, AdGuard and the router.
No hijacking observed anywhere.

## DoH/DoT observations

| Test | Result |
|---|---|
| `dig +tls` @1.1.1.1 / 8.8.8.8 / 9.9.9.9 | answered (cert-verified TLS) |
| `dig +https` @cloudflare-dns.com / dns.google / dns.quad9.net | answered |
| `curl` DoH JSON: cloudflare-dns.com, dns.google, dns.quad9.net | HTTP 200 |
| `curl` DoH JSON: dns.quad9.net:5053 | timed out at 8 s (port 5053 unreachable here) |
| `https://1.1.1.1/help` | HTTP 200 page, but its connectivity checks are client-side JS; equivalent server-side evidence: `/cdn-cgi/trace` → `colo=RUH warp=off gateway=off tls=TLSv1.3`, plus direct dig tests above. JS verdict itself unverified. |

## Caveats

- Packet capture was not used (needs root; the machine's sudo never caches). DoH traffic cannot be
  classified from packet metadata anyway.
- No fresh random hostname under a controlled domain was available, so cache-independent checks
  relied on random `*.invalid` and random `example.com` labels.
- Nothing in this section can be re-tested under FlClash until a usable profile exists.
