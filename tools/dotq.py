#!/usr/bin/env python3
"""DoT (DNS over TLS) test with certificate verification.
Usage: dotq.py NAME [A] [@SERVER[:PORT]] [--sni NAME]
Reuses the minimal DNS encoder from dnsq.py.
"""
import socket, ssl, struct, sys, time
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from dnsq import build_query, parse, QTYPES

def main():
    args = sys.argv[1:]
    server, sni = "1.1.1.1:853", None
    at = next((i for i, a in enumerate(args) if a.startswith("@")), None)
    if at is not None:
        server = args.pop(at)[1:]
    if "--sni" in args:
        i = args.index("--sni"); sni = args[i+1]; del args[i:i+2]
    name = args[0] if args else "example.com"
    qtype = QTYPES.get((args[1] if len(args) > 1 else "A").upper(), 1)
    host, _, port = server.partition(":")
    port = int(port or 853)
    sni = sni or host
    pkt, _ = build_query(name, qtype)
    ctx = ssl.create_default_context()
    def recv_exact(sock, n):
        buf = b""
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("EOF")
            buf += chunk
        return buf
    t0 = time.time()
    try:
        with socket.create_connection((host, port), timeout=5) as raw:
            with ctx.wrap_socket(raw, server_hostname=sni) as tls:
                tls.sendall(struct.pack(">H", len(pkt)) + pkt)
                ln = struct.unpack(">H", recv_exact(tls, 2))[0]
                data = recv_exact(tls, ln)
        ms = (time.time() - t0) * 1000
        rcode, recs = parse(data)
        print(f"; DoT server={host}:{port} sni={sni} tls={tls.version()} rcode={rcode} time={ms:.1f}ms")
        for sec, n, t, ttl, v in recs:
            print(f"{sec} {n} {t} ttl={ttl} {v}")
    except Exception as e:
        print(f"FAIL DoT server={host}:{port} sni={sni} err={e}")
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
