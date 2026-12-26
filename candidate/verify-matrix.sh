#!/usr/bin/env bash
# Read-only verification matrix for the FlClash audit (Phase 7).
# Runs only queries/inspections; changes nothing. Usage: ./verify-matrix.sh [label]
set -uo pipefail
LABEL="${1:-run}"
OUT="$HOME/Projects/omarchy-flclash/evidence/verify-${LABEL}-$(date +%Y%m%d-%H%M%S).txt"
exec > >(tee "$OUT") 2>&1
echo "=== verification matrix: $LABEL @ $(date -Is) ==="

echo; echo "--- interfaces / routes / TUN ---"
ip -br addr
ip route
ip -6 route
ip link show | grep -E 'tun|Meta|utun' || echo "no TUN interface"

echo; echo "--- listeners (proxy ports / controller / DNS) ---"
ss -ltnp | grep -E ':(7890|7891|9090|53) ' || echo "none of 7890/7891/9090/53 tcp"

echo; echo "--- system proxy ---"
gsettings get org.gnome.system.proxy mode 2>/dev/null

echo; echo "--- DNS path ---"
cat /etc/resolv.conf | grep -v '^#' | grep -v '^$'
resolvectl status --no-pager | sed -n '1,12p'

echo; echo "--- resolver identity / correctness ---"
for s in 127.0.0.1 127.0.0.53 1.1.1.1 9.9.9.9; do
  printf '%-12s ' "$s"; dig +time=3 +tries=1 +short CHAOS TXT id.server @"$s" 2>&1 | tr '\n' ' '; echo
done
printf 'example.com via stub: '; dig +time=3 +short example.com @127.0.0.53 | tr '\n' ' '; echo
printf 'dnssec-failed.org via stub: '; dig +time=3 +short dnssec-failed.org @127.0.0.53 | tr '\n' ' '; echo "(empty + SERVFAIL expected)"
printf 'doubleclick.net via stub: '; dig +time=3 +short doubleclick.net @127.0.0.53 | tr '\n' ' '; echo "(0.0.0.0 = AdGuard filter)"

echo; echo "--- encrypted DNS reachability ---"
for s in 1.1.1.1 9.9.9.9; do printf 'DoT %-8s ' "$s"; dig +tls +time=5 +tries=1 +short example.com @"$s" 2>&1 | tr '\n' ' '; echo; done
for h in cloudflare-dns.com dns.quad9.net; do printf 'DoH %-20s ' "$h"; dig +https +time=5 +tries=1 +short example.com @"$h" 2>&1 | tr '\n' ' '; echo; done

echo; echo "--- exit identity (direct vs proxied; compare before/after) ---"
curl -s --max-time 8 https://1.1.1.1/cdn-cgi/trace | grep -E '^(ip|warp|colo)=' || echo "trace failed"

echo; echo "--- IPv6 reachability ---"
dig +time=2 +tries=1 example.com @2620:fe::fe 2>&1 | head -2

echo; echo "--- FlClash processes ---"
pgrep -a -f 'FlClash' | grep -v verify-matrix || echo "not running"

echo; echo "=== done: $OUT ==="
