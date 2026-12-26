# 09 — Final Recommendation

Date: 2026-12-09. Verdicts: VERIFIED WORKING / WORKING WITH LIMITATIONS / MISCONFIGURED /
NOT WORKING / INCONCLUSIVE. Observations are separated from assumptions and recommendations.

## The ten questions

1. **Is FlClash actually working?**
   **NOT WORKING as a proxy.** The GUI and core run (FlClash 0.9.5, Mihomo v1.19.34), but there is
   no profile, no listener on the mixed port, no TUN, and no system proxy. Nothing is proxied.
   (Observation; the app itself launches fine.)

2. **Is the active profile valid?**
   **None exists.** `profiles` = 0 rows, `currentProfileId` = null. Nothing to validate.
   A provider profile can be imported later and validated against Mihomo 1.19.34.

3. **Which proxy node and group should be selected?**
   **No node or group exists.** I will not invent one. Required: a subscription URL/profile file
   or node credentials. Design ready in 05 (`Proxy` select ← `Auto` url-test / `Fallback`).

4. **Does DNS actually go through the intended resolver?**
   **VERIFIED WORKING for the system path**: apps → 127.0.0.53 (systemd-resolved) → 127.0.0.1
   (AdGuard Home), proven by AdGuard-specific filtering (`doubleclick.net` → 0.0.0.0) and DNSSEC
   validation. AdGuard's own upstream is encrypted per the owner configuration, but its identity
   is not observable from this account.

5. **Is Cloudflare working, or is its setting merely configured?**
   **Cloudflare resolvers are VERIFIED WORKING from this network** (plain DNS, DoT and DoH all
   answered; identity `ruh04`, Riyadh; `/cdn-cgi/trace`: `colo=RUH`, `warp=off`, TLS 1.3). Whether
   Cloudflare is the *active upstream* of AdGuard is **INCONCLUSIVE** (configured per README, not
   externally verifiable). Nothing on this machine is "set to Cloudflare" in the system resolver.

6. **Is DNS encrypted?**
   **WORKING WITH LIMITATIONS.** App→AdGuard is plaintext on loopback (local-only, acceptable).
   AdGuard→upstream is DoH per configuration (Cloudflare+Quad9), but this audit could not prove
   the transport from outside AdGuard's process. Encrypted DNS to every candidate was verified
   independently (DoT/DoH).

7. **Is there evidence of DNS leakage?**
   **No leak evidence found; INCONCLUSIVE overall.** Current-state checks are clean (stub→AdGuard
   path, no NXDOMAIN hijack, IPv6 absent). Rule/Global/TUN-mode leak tests are impossible without a
   profile, and no external vantage test was run.

8. **Is IPv6 routed safely?**
   **VERIFIED ABSENT / safe by absence.** No global IPv6 address or default route; IPv6 resolvers
   are unreachable. Revisit if the router starts advertising IPv6 (then set `ipv6: true` and retest).

9. **Is TUN working correctly?**
   **INCONCLUSIVE / not present.** No TUN interface exists; FlClash cannot create one without a
   profile. The preference `vpnProps.enable=true` is inert.

10. **What remains unverified?**
    DNS behaviour and leaks under FlClash Rule/Global/TUN modes; proxy exit IP and routing; rule
    matching; setting persistence across restart; AdGuard upstream identity/transport; Quad9
    filtering (probe inconclusive); browser-side DoH behaviour beyond its default setting.

## Observations

- Current DNS chain is coherent and locally filtered: stub → AdGuard (filter + DNSSEC) → DoH upstream.
- Cloudflare is the fastest verified resolver here (15–27 ms vs Quad9 83–121 ms, Google 115–133 ms).
- Quad9 has the strongest documented retention posture (no IP storage); Cloudflare keeps 25 h truncated logs.
- NetworkManager still carries a stale Google-DNS global config that is not in effect (cleanup candidate).
- FlClash is a clean, idle install; nothing is misconfigured, because nothing is configured.

## Assumptions

- The AdGuard upstreams are as the owner README states (Cloudflare+Quad9 DoH, DNSSEC on); this was not
  re-read from AdGuard's root-only config.
- The user wants proxy capability on this machine (FlClash installed and `vpnProps.enable=true`).

## Recommendations

1. Provide a profile source (subscription URL or nodes) so the proxy can be validated; import it,
   then re-run 02 checks before any override.
2. Keep the current direct DNS chain for direct traffic (AdGuard filtering + DNSSEC are working).
3. For FlClash DNS, apply the hybrid design from 05: Cloudflare for bootstrap/proxy-node resolution
   (fastest, verified), Quad9 DoH (+Cloudflare fallback) for proxied names, `respect-rules: true`,
   `direct-nameserver: [127.0.0.1]`, fake-ip with a local-domain filter, `ipv6: false`.
4. Enable TUN only after approval, gvisor stack, `strict-route: false` first, `dns-hijack: any:53`.
5. Do not switch to 1.1.1.2/1.1.1.3 family DNS unless malware/adult filtering is explicitly wanted;
   AdGuard already filters locally.
6. Clean up the ineffective Google DNS entry in `/etc/NetworkManager/conf.d/20-omarchy-dns.conf`
   (low priority; it does nothing while resolved owns resolv.conf).
7. Re-run the 07 test matrix under Rule, Global and TUN modes once a profile exists; only then can
   questions 7 and 9 leave INCONCLUSIVE.
