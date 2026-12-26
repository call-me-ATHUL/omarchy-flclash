#!/usr/bin/env python3
"""Minimal read-only DNS query tool (no dependencies).

Usage: dnsq.py NAME [QTYPE] [@SERVER] [--tcp] [--timeout S]
Sends a single recursive DNS query and prints the response records plus
server identity (CHAOS id.server TXT is queried separately with --id).
"""
import socket, struct, sys, time

QTYPES = {"A": 1, "NS": 2, "CNAME": 5, "PTR": 12, "TXT": 16, "AAAA": 28, "SRV": 33,
          "HTTPS": 65, "ANY": 255}

def build_query(name, qtype, qclass=1, rd=True, qid=None):
    qid = qid if qid is not None else (int(time.time() * 1000) & 0xFFFF)
    flags = 0x0100 if rd else 0
    header = struct.pack(">HHHHHH", qid, flags, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode() for p in name.rstrip(".").split(".")) + b"\x00"
    return header + qname + struct.pack(">HH", qtype, qclass), qid

def read_name(data, off):
    parts = []
    while True:
        ln = data[off]
        if ln == 0:
            off += 1
            break
        if ln & 0xC0 == 0xC0:
            ptr = struct.unpack(">H", data[off:off+2])[0] & 0x3FFF
            sub, _ = read_name(data, ptr)
            parts.append(sub)
            off += 2
            break
        parts.append(data[off+1:off+1+ln].decode(errors="replace"))
        off += 1 + ln
    return ".".join(p for p in parts if p), off

def parse(data):
    qid, flags, qd, an, ns, ar = struct.unpack(">HHHHHH", data[:12])
    off = 12
    for _ in range(qd):
        _, off = read_name(data, off); off += 4
    rcode = flags & 0xF
    recs = []
    for section, count in (("AN", an), ("NS", ns), ("AR", ar)):
        for _ in range(count):
            name, off = read_name(data, off)
            rtype, rclass, ttl, rdlen = struct.unpack(">HHIH", data[off:off+10])
            off += 10
            rdata = data[off:off+rdlen]
            if rtype == 1:
                val = socket.inet_ntop(socket.AF_INET, rdata)
            elif rtype == 28:
                val = socket.inet_ntop(socket.AF_INET6, rdata)
            elif rtype in (2, 5, 12):
                val, _ = read_name(data, off)
            elif rtype == 16:
                txts, o = [], 0
                while o < len(rdata):
                    l = rdata[o]; txts.append(rdata[o+1:o+1+l].decode(errors="replace")); o += 1 + l
                val = " ".join(txts)
            else:
                val = rdata.hex()
            recs.append((section, name, rtype, ttl, val))
            off += rdlen
    return rcode, recs

def query(name, qtype, server, tcp=False, timeout=3.0, rd=True, qclass=1):
    pkt, qid = build_query(name, qtype, qclass=qclass, rd=rd)
    fam = socket.AF_INET6 if ":" in server else socket.AF_INET
    t0 = time.time()
    if tcp:
        with socket.socket(fam, socket.SOCK_STREAM) as s:
            s.settimeout(timeout); s.connect((server, 53))
            s.sendall(struct.pack(">H", len(pkt)) + pkt)
            ln = struct.unpack(">H", s.recv(2))[0]
            data = b""
            while len(data) < ln:
                data += s.recv(ln - len(data))
    else:
        with socket.socket(fam, socket.SOCK_DGRAM) as s:
            s.settimeout(timeout); s.sendto(pkt, (server, 53))
            data, _ = s.recvfrom(65535)
    ms = (time.time() - t0) * 1000
    return parse(data), ms

def main():
    args = [a for a in sys.argv[1:]]
    tcp = "--tcp" in args
    timeout = 3.0
    if "--timeout" in args:
        i = args.index("--timeout"); timeout = float(args[i+1]); del args[i:i+2]
    if "--tcp" in args: args.remove("--tcp")
    server = "127.0.0.1"
    qclass = 1
    if "--ch" in args:
        args.remove("--ch"); qclass = 3
    if args and args[-1].startswith("@"):
        server = args.pop()[1:]
    name = args[0] if args else "example.com"
    qtype = QTYPES.get((args[1] if len(args) > 1 else "A").upper(), 1)
    try:
        (rcode, recs), ms = query(name, qtype, server, tcp, timeout, qclass=qclass)
    except Exception as e:
        print(f"FAIL server={server} name={name} err={e}")
        return 2
    print(f"; server={server} name={name} rcode={rcode} time={ms:.1f}ms")
    for sec, n, t, ttl, v in recs:
        print(f"{sec} {n} {t} ttl={ttl} {v}")
    return 0 if rcode == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
