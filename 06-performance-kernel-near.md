# 06 — Performance-tuned DNS/TUN design (kernel-near, proposed)

Date: 2026-12-09. Status: **proposed, not applied** (no proxy profile exists yet, see 02).
Companion to 05: this document revises only the TUN stack choice and adds the
kernel/hardware-near tuning that 05 deliberately left conservative.

## Method and evidence

- REA session on `/usr/lib/flclash/FlClashCore` (the shipped Mihomo core):
  `open_binary` → ELF x86-64, sha256 `000446f706e3199021736c7a82163cc619bd636faf2a3d336bd34f43c8481fd5`;
  `inspect_go_binary` → Go 1.27.1, module `core/cmd/core`, 126 dependencies
  (REA evidence `ev_2f17bd…`).
- REA's native binary-analysis providers are **not configured on this host** (no Ghidra,
  Hopper, IDA or Kuna), so no decompilation or cross-references were possible. The
  binary facts below therefore come from that same file's string inventory plus the Go
  metadata, not from disassembly.
- Config-key semantics: official Mihomo docs, TUN and DNS pages, fetched 2026-12-09
  (the shipped core is v1.19.34, see 02).

## 1. What "nearer the kernel" means in this core

The shipped binary contains (string evidence): `constant.TUNStack` with
`MarshalText`/`String`/`UnmarshalText`, `[]struct { key string; elem constant.TUNStack }`,
`*tun.Mixed`, `*tun.GVisor`, `*tun.GVisorTun`, the build tag `with_gvisor`, and the YAML
keys `stack`, `gso`, `gso-max-size`, `mtu`, `dns-mode`, `dns-hijack`, `auto-redirect`,
`udp-timeout`, `tcp-concurrent`, `fake-ip-ttl`, `cache-algorithm`, `prefer-h3`.

Mihomo defines the TUN stack values `system` / `gvisor` / `mixed` / `mips`
(default `mips`):

| Stack | Data path | Kernel-nearness |
|---|---|---|
| `system` | OS kernel TCP/IP stack | **highest** — packets stay in the kernel |
| `mixed` | TCP in kernel, UDP in gVisor | high for TCP, userspace UDP |
| `mips` | mihomo's own userspace stack (upstream default/recommended) | userspace |
| `gvisor` | gVisor userspace stack | userspace, strongest isolation |

Docs on `system`: "uses the system protocol stack, providing a more stable/comprehensive
TUN experience with relatively lower resource usage". Docs on `gvisor`: it "can yield
better network processing performance under specific conditions" (userspace avoids some
context switches). So kernel-near is not automatically fastest for every workload; it
must be measured. Upstream recommends `mips` as the default, which is why 05 started
with `gvisor`; this document deliberately overrides that for the kernel-near goal.

Additional near-hardware knob: `gso: true` (Generic Segmentation Offload, Linux only) and
`gso-max-size` (default 65536) let the TUN path hand larger segments to the stack instead
of many tiny packets. The NIC's own offloads are independent of this.

## 2. TUN choice

```yaml
tun:
  enable: true
  stack: system              # kernel TCP/IP stack (was gvisor in 05)
  device: Meta
  auto-route: true
  auto-detect-interface: true # picks wlp61s0 on this laptop
  strict-route: false        # true only after verifying LAN reachability under UFW
  gso: true                  # Linux GSO
  gso-max-size: 65536
  mtu: 1500
  dns-mode: hijack           # intercept port 53 at the TUN layer instead of relying on legacy default
  dns-hijack: [ 'any:53', 'tcp://any:53' ]
  udp-timeout: 300
```

Caveats, all requiring verification before use:

- Docs warn that when a firewall is enabled, `system` and `mixed` stacks may need an
  outbound allow on the TUN interface (Linux example: `iptables -A OUTPUT -o Meta -j ACCEPT`).
  This machine runs UFW plus the `inet hardening` nft table (01), so this must be checked
  rather than assumed.
- `dns-mode: hijack` on Linux additionally requires `auto-redirect`, which programs
  iptables/nftables and can interact with the hardening table. Alternative: leave
  `dns-mode` empty (legacy default hijacks when `auto-route` is on) and keep the explicit
  `dns-hijack` list from 05.
- `strict-route: false` stays until LAN reachability is verified.

## 3. DNS choice (speed, not just privacy)

Builds on the hybrid design in 05 (bootstrap/node lookups direct to Cloudflare,
proxied names via Quad9, direct traffic via AdGuard):

- `enhanced-mode: fake-ip` already removes the upstream round-trip for proxied names:
  the first lookup returns a synthetic address and the real resolution happens when the
  connection is established. `fake-ip-ttl` stays at its default (docs: do not modify
  unless absolutely necessary).
- `prefer-h3: false` (default): docs explicitly discourage it together with
  `respect-rules: true`, and HTTP/3 rides QUIC/UDP, which is the less predictable path
  through proxies.
- `cache-algorithm: arc` instead of the default `lru`: ARC adapts better to mixed
  recency/frequency lookup patterns. This is a reasoned choice, not benchmarked here.
- `tcp-concurrent: true` (top-level): documented option that races all resolved IPs and
  uses the first successful connection, cutting connect latency on multi-A records.

## 4. Proposed block (Design C)

```yaml
tcp-concurrent: true
dns:
  enable: true
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter: [ '*.lan', '*.local', '+.home.arpa', '*.msftncsi.com', 'connectivity-check.ubuntu.com' ]
  cache-algorithm: arc
  prefer-h3: false
  use-hosts: true
  use-system-hosts: true
  default-nameserver: [ 1.1.1.1, 192.168.10.1 ]
  proxy-server-nameserver: [ 1.1.1.1 ]
  nameserver: [ 'https://dns.quad9.net/dns-query', 'https://cloudflare-dns.com/dns-query' ]
  direct-nameserver: [ 127.0.0.1 ]
  nameserver-policy:
    '+.lan,+.local,+.home.arpa': 192.168.10.1
  respect-rules: true
```

## 5. Expected effect and how it will be measured

| Change | Expected effect | Measurement once a profile exists |
|---|---|---|
| `stack: system` | lower CPU per byte, kernel TCP/UDP path | throughput + CPU via `iperf3` through TUN; `ip -s link show Meta`; `nstat -az` |
| `gso: true` | fewer segments per syscall | TUN interface TX/RX packet counters vs bytes |
| `fake-ip` | no upstream RTT on first proxied lookup | DNS log timestamps; `dig` against configured listener |
| `cache-algorithm: arc` | higher cache hit rate on mixed traffic | hit/miss counters in logs |
| `tcp-concurrent` | lower connect latency | connection delay statistics in the API |

All figures are **pending**: there is no profile or proxy node on this machine (02), so
none of this can be benchmarked end-to-end today.

## 6. Risks and rollback

- `system` stack + firewall: if TUN traffic stalls, revert to `mips` (upstream default)
  or `mixed`; this is a one-line change.
- `auto-redirect` may conflict with the zero-trust nft rules; keep `strict-route: false`
  and test LAN reachability first.
- Nothing in this document is applied; 05 remains the baseline design.
