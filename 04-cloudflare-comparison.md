# 04 — Cloudflare DNS Evaluation and Resolver Comparison

Date: 2026-12-09 08:22–08:30 +03, Wi-Fi `wlp61s0` (R314), Riyadh. All tests from this machine.
Raw data: `evidence/phase3-dig-basic.txt`, `phase3-encrypted-dns.txt`, `phase3-extra.txt`.
Nothing here is based on a single speed test or brand reputation.

## Measured

| Resolver | Identity | UDP latency (6 uncached queries) | TCP/53 | DoT 853 | DoH 443 |
|---|---|---|---|---|---|
| Cloudflare 1.1.1.1 / 1.0.0.1 | `ruh04` | 15–27 ms | OK | OK (verified TLS) | OK |
| Cloudflare family 1.1.1.2 / 1.1.1.3 | `ruh04` | 19–51 ms | OK | not tested | OK |
| Google 8.8.8.8 | no id | 115–133 ms | OK | OK | OK |
| Quad9 9.9.9.9 (and .11) | `res100.ruh` | 83–121 ms | OK | OK | OK (5053 endpoint timed out) |
| ISP/router 192.168.10.1 | SERVFAIL to CHAOS | 17–251 ms (uncached 251) | OK | not tested | not offered |
| Local AdGuard 127.0.0.1 (current path) | rejects CHAOS | 75–562 ms (varies) | OK | n/a | n/a |

Conclusions from measurement: all candidates are reachable and reliable from this network;
Cloudflare is 5–8× faster than Google/Quad9 on this Wi-Fi at this hour; the local AdGuard path is
much slower and highly variable for uncached names (it recursively resolves via encrypted upstream).
Latency is one factor only: AdGuard adds filtering and DNSSEC before the query leaves the machine.

## Filtering behaviour (probed, not assumed)

| Resolver | doubleclick.net | malware.testcategory.com | phishing.testcategory.com |
|---|---|---|---|
| 1.1.1.1 | real IP | real IP | real IP |
| 1.1.1.2 | real IP | **0.0.0.0 (blocked)** | **0.0.0.0 (blocked)** |
| 1.1.1.3 | real IP | **0.0.0.0 (blocked)** | **0.0.0.0 (blocked)** |
| 8.8.8.8 | real IP | real IP | real IP |
| 9.9.9.9 / 9.9.9.11 | real IP | real IP (test domain not in its lists) | real IP |
| 127.0.0.1 (AdGuard) | **0.0.0.0 (blocked)** | real IP | real IP |
| 192.168.10.1 | real IP | real IP | real IP |

Notes: the family-filter probe is verified for Cloudflare malware/phishing. The adult test domain
was not blocked by 1.1.1.3 in this probe (test-domain limitation, not proof the adult filter is
absent). Quad9 filtering could not be triggered with these test domains → **INCONCLUSIVE** by probe;
its filtering is documented (9.9.9.9 malware, 9.9.9.10 unfiltered, 9.9.9.11 malware+adult).

## Privacy / retention (from official policy documents, fetched 2026-12-09)

| Resolver | Retention | Source handling | Notes |
|---|---|---|---|
| Cloudflare 1.1.1.1 | logs deleted within 25 h; IP truncated (last IPv4 octet / last 80 bits v6), truncated IP deleted ≤25 h | no sale/ad targeting; APNIC gets anonymized query metadata | audited, binding commitment |
| Google 8.8.8.8 | temporary logs with full IP+query 24–48 h (longer for abuse cases); sampled permanent logs with IP replaced by city-level location | no ad targeting, no cross-correlation with other Google services | |
| Quad9 9.9.9.9 | Reply-To IP never written to storage; only integer counters kept | Swiss non-profit foundation; no user accounts | strongest retention posture |
| Router/ISP | unknown | unknown | ISP can see queries in plaintext unless encrypted |

## Availability through a proxy (relevant to FlClash)

Not testable: no proxy exists on this machine. Design note for Phase 5: DoH/DoT over TCP 443/853
survives a proxy (and can run through it), while plain UDP 53 may be blocked or spoofed by networks
and does not traverse HTTP proxies. This favours encrypted DNS in any FlClash DNS design.

## Verdict

- **Cloudflare standard (1.1.1.1/1.0.0.1): VERIFIED WORKING** for plain, DoT and DoH, lowest latency
  here, strong published privacy commitments, no content filtering.
- **Cloudflare family (1.1.1.2/1.1.1.3): VERIFIED WORKING** including malware/phishing blocking;
  choose only if family filtering is wanted, it is not "more secure DNS" in general.
- **Google 8.8.8.8: VERIFIED WORKING**, reachable and encrypted-capable, but ~7× the latency of
  Cloudflare here and retains query+IP pairs longer than Cloudflare/Quad9.
- **Quad9: VERIFIED WORKING**, ~90 ms, best privacy posture, optional malware filtering;
  filtering could not be probed successfully from here (INCONCLUSIVE).
- **ISP/router DNS: VERIFIED WORKING but not recommended as primary** (unknown retention, no
  encrypted transport offered, plaintext on the LAN path; only reachable latency is good).
- Cloudflare is **not automatically the best resolver**: it wins latency and has a strong policy, but
  Quad9 has the stronger retention story and built-in malware filtering. Choice depends on priority,
  see 05 and 09.
