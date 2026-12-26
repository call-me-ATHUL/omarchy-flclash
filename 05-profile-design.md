# 05 — Profile and DNS Design (proposed, not applied)

Date: 2026-12-09. Nothing in this document has been applied. Every Mihomo key used below was
confirmed to exist in the installed core binary (v1.19.34, see 02). FlClash-specific settings are
based on the observed `shared_preferences.json`/DB schema.

## Constraints this design respects

- No proxy nodes exist on the machine yet → proxy-group design is a template, not an active config.
- AdGuard Home already resolves with filtering + DNSSEC over encrypted upstream, loopback-only.
- No global IPv6 address/route → `ipv6: false` until the router provides IPv6.
- UFW default-deny inbound, loopback anti-spoof nft table; TUN needs care with routes and DNS hijack.
- FlClash can apply per-profile overrides (`profiles.overrides`) so a provider subscription never
  has to be rewritten.

## DNS design comparison (Mihomo `dns:` block)

### Design A — Cloudflare primary ("performance/direct-first")

```yaml
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter: [ '*.lan', '*.local', '+.home.arpa', '*.msftncsi.com', 'connectivity-check.ubuntu.com' ]
  default-nameserver: [ 1.1.1.1, 192.168.10.1 ]     # bootstrap only, plain IPs
  proxy-server-nameserver: [ 1.1.1.1 ]              # resolve proxy node hostnames DIRECTLY
  nameserver: [ 'https://cloudflare-dns.com/dns-query', 'tls://1.1.1.1' ]
  direct-nameserver: [ 127.0.0.1 ]                  # DIRECT traffic keeps AdGuard filtering+DNSSEC
  nameserver-policy:
    '+.lan': 192.168.10.1
    '+.local': 192.168.10.1
    '+.home.arpa': 192.168.10.1
  respect-rules: true
```

### Design B — Quad9 primary ("privacy-first")

```yaml
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter: [ '*.lan', '*.local', '+.home.arpa', '*.msftncsi.com', 'connectivity-check.ubuntu.com' ]
  default-nameserver: [ 1.1.1.1, 192.168.10.1 ]
  proxy-server-nameserver: [ 1.1.1.1 ]
  nameserver: [ 'https://dns.quad9.net/dns-query', 'tls://9.9.9.9' ]
  direct-nameserver: [ 127.0.0.1 ]
  nameserver-policy:
    '+.lan': 192.168.10.1
    '+.local': 192.168.10.1
    '+.home.arpa': 192.168.10.1
  respect-rules: true
```

### Evidence-based comparison

| Criterion | A (Cloudflare) | B (Quad9) |
|---|---|---|
| Local RTT (measured) | 15–27 ms | 83–121 ms |
| DoT/DoH verified here | yes | yes |
| Retention policy | 25 h, truncated IP | IP never stored |
| Threat filtering | none (family optional) | malware filtering by default |
| Filtering verified by probe | family blocks malware/phishing | could not trigger (INCONCLUSIVE) |
| Jurisdiction | US (Cloudflare/APNIC partnership) | Switzerland (non-profit) |
| Through-proxy latency | determined by proxy exit, not by local RTT | same |
| Direct-path latency | best | ~5× worse than CF here |

Key insight from measurement: when `respect-rules: true` and DNS is resolved **through the proxy**
for proxied domains, local RTT to the resolver is irrelevant. Local RTT only matters for the
bootstrap (`default-nameserver`), proxy-node resolution (`proxy-server-nameserver`) and
direct-routed traffic. That is exactly where Cloudflare wins on this network.

### Recommendation: hybrid (best of both)

```yaml
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter: [ '*.lan', '*.local', '+.home.arpa', '*.msftncsi.com', 'connectivity-check.ubuntu.com' ]
  default-nameserver: [ 1.1.1.1, 192.168.10.1 ]
  proxy-server-nameserver: [ 1.1.1.1 ]
  nameserver: [ 'https://dns.quad9.net/dns-query', 'https://cloudflare-dns.com/dns-query' ]
  direct-nameserver: [ 127.0.0.1 ]
  nameserver-policy:
    '+.lan': 192.168.10.1
    '+.local': 192.168.10.1
    '+.home.arpa': 192.168.10.1
  respect-rules: true
```

Rationale: bootstrap and node resolution use the fastest verified resolver direct (Cloudflare,
16 ms); proxied names go through the tunnel to Quad9 (strongest retention posture) with Cloudflare
as a fallback; direct-routed names still pass through AdGuard so the existing filter lists and
DNSSEC continue to apply. `respect-rules: true` is only safe because `proxy-server-nameserver` is
configured with a plain, direct resolver (breaks the resolve-proxy → need-proxy loop).

Separate direct/proxy DNS: **yes, it makes sense here** precisely because the machine already has a
filtering local resolver for direct traffic while proxied traffic should not leak names to the
home ISP.

Do not copy this blindly: the fake-ip filter list must grow if applications misbehave (STUN, local
discovery), and `nameserver-policy` should include any internal domains actually used.

## TUN settings (proposed; requires approval)

```yaml
tun:
  enable: true
  stack: gvisor            # start conservative; 'system' can be tried later
  device: Meta
  auto-route: true
  auto-detect-interface: true
  strict-route: false      # true only after verifying LAN reachability under UFW
  dns-hijack: [ 'any:53', 'tcp://any:53' ]
```

`dns-hijack` catches application DNS that would otherwise bypass Mihomo. Loopback traffic
(systemd-resolved → AdGuard) is not TUN traffic and is unaffected.

## Proxy group design (template; applies once nodes exist)

```yaml
proxy-groups:
  - name: Proxy
    type: select
    proxies: [ Auto, Fallback, Direct ]      # + real node names after import
  - name: Auto
    type: url-test
    url: http://www.gstatic.com/generate_204
    interval: 300
    tolerance: 50
    proxies: [ /* all real nodes */ ]
  - name: Fallback
    type: fallback
    url: http://www.gstatic.com/generate_204
    interval: 300
    proxies: [ /* all real nodes */ ]
  - name: Direct
    type: select
    proxies: [ DIRECT ]
```

Behaviour: `Proxy` is the single manual switch; `Auto` picks the lowest-latency node and re-tests
every 5 min (tolerance 50 ms avoids flapping); `Fallback` takes over when the preferred node fails;
`Direct` exists only as an explicit escape hatch, never as a default.

## Rule design (ordered, no default-direct)

```yaml
rules:
  - DOMAIN-SUFFIX,lan,DIRECT
  - DOMAIN-SUFFIX,local,DIRECT
  - DOMAIN-SUFFIX,home.arpa,DIRECT
  - IP-CIDR,127.0.0.0/8,DIRECT,no-resolve
  - IP-CIDR,192.168.0.0/16,DIRECT,no-resolve
  - IP-CIDR,10.0.0.0/8,DIRECT,no-resolve
  - IP-CIDR,172.16.0.0/12,DIRECT,no-resolve
  - IP-CIDR,169.254.0.0/16,DIRECT,no-resolve
  - PROCESS-NAME,flclash,DIRECT            # core must not proxy itself (name check pending)
  - MATCH,Proxy                           # default is PROXY, never DIRECT
```

No rule providers initially: GeoIP/GeoSite data is bundled, fewer moving parts, no unvalidated
external rule sources. Any rule-set added later must be pinned and reviewed.

## Representative destination tests (to run once a profile exists)

| Destination | Expected policy | Expected evidence |
|---|---|---|
| `example.com` | Proxy | connection log: rule MATCH → Proxy; exit IP differs from home IP |
| `192.168.10.1` | DIRECT | rule IP-CIDR 192.168/16; LAN latency, no proxy connection |
| `dns.quad9.net`, `cloudflare-dns.com` | Proxy (when resolving through tunnel) | DNS log shows proxied upstream |
| a geo-restricted service | Proxy | exit IP country matches node |
| `localhost` / `*.lan` | DIRECT | no proxy connection |
| internal domain via AdGuard | DIRECT + AdGuard filter | 0.0.0.0 for blocked names |
