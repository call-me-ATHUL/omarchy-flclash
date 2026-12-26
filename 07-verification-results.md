# 07 — Verification Results

Date: 2026-12-09. Evidence files under `~/Projects/omarchy-flclash/evidence/`.
Verdict vocabulary: VERIFIED WORKING / WORKING WITH LIMITATIONS / MISCONFIGURED / NOT WORKING / INCONCLUSIVE.

| Test | Evidence collected | Verdict |
|---|---|---|
| DNS correctness | `example.com` A/AAAA identical via 1.1.1.1, 8.8.8.8, 9.9.9.9, AdGuard, router; `dnssec-failed.org` → SERVFAIL everywhere (validation active); `*.invalid` → NXDOMAIN (no hijack) | VERIFIED WORKING |
| DNS encryption | `dig +tls` and `dig +https` succeed to 1.1.1.1, 8.8.8.8, 9.9.9.9, cloudflare-dns.com, dns.google, dns.quad9.net with certificate verification. AdGuard→upstream transport not externally observable from this account | WORKING WITH LIMITATIONS (machine path encrypted per configuration; not independently proven) |
| DNS routing | App → 127.0.0.53 stub; `resolvectl status` shows 127.0.0.1/::1; AdGuard answers and filters (`doubleclick.net` → 0.0.0.0 only via 127.0.0.1) | VERIFIED WORKING |
| DNS leaks | No external vantage point; FlClash Rule/Global/TUN states impossible (no profile); browser DoH at default | INCONCLUSIVE (no evidence of a leak, not proof of none) |
| IPv4 | wlp61s0 192.168.10.234/24, default via 192.168.10.1; all resolvers reachable over IPv4 UDP/TCP/DoT/DoH | VERIFIED WORKING |
| IPv6 | Only fe80::/64 on wlan, no global address, no default route; `dig @2606:4700:4700::1111` and `@2620:fe::fe` → network unreachable | VERIFIED ABSENT (therefore no IPv6 DNS/proxy leak path today) |
| TUN | No `tun`/`Meta` interface in `ip link`; `vpnProps.enable=true` preference only; no profile | INCONCLUSIVE (cannot exist without a profile) |
| Proxy | No listener on mixed port 7890, no controller TCP port, gsettings proxy mode `none`; FlClashCore idle on unix socket | NOT WORKING as a proxy (nothing is proxied) |
| Rules | `rules` table empty; no rule engine running | INCONCLUSIVE (none defined) |
| DNS failures | SERVFAIL domains stay SERVFAIL (no hijack); AdGuard upstream redundancy is per owner config, not tested by inducing an upstream failure | WORKING WITH LIMITATIONS |
| Persistence | Not tested — restarting FlClash would disrupt the session and there is nothing to persist | INCONCLUSIVE |
| FlClash identity/version | `flclash-bin 0.9.5-1`, core Mihomo v1.19.34 (strings) | VERIFIED |
| Encrypted DNS availability of candidates | DoT and DoH both verified to Cloudflare, Google, Quad9 from this network | VERIFIED WORKING |
| Cloudflare filtering (family) | 1.1.1.2/1.1.1.3 return 0.0.0.0 for malware/phishing test domains; 1.1.1.1 does not | VERIFIED WORKING |
| Quad9 filtering | test domains not blocked by 9.9.9.9/9.9.9.11 | INCONCLUSIVE (probe didn't trigger) |
| AdGuard local filtering | `doubleclick.net` → 0.0.0.0 via 127.0.0.1, real IP via every public resolver | VERIFIED WORKING |
