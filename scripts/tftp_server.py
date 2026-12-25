import os
import socket
import struct
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 69
BIND = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"

RRQ, WRQ, DATA, ACK, ERROR, OACK = 1, 2, 3, 4, 5, 6


def log(msg):
    print(time.strftime("[%H:%M:%S]"), msg, flush=True)


def parse_req(pkt):
    parts = pkt[2:].split(b"\x00")
    filename = parts[0].decode("utf-8", "replace")
    mode = parts[1].decode("ascii", "replace") if len(parts) > 1 else "octet"
    opts = {}
    i = 2
    while i + 1 < len(parts) - 1:
        k = parts[i].decode("ascii", "replace").lower()
        v = parts[i + 1].decode("ascii", "replace")
        if k:
            opts[k] = v
        i += 2
    return filename, mode, opts


def err(sock, addr, code, msg):
    sock.sendto(struct.pack("!HH", ERROR, code) + msg.encode() + b"\x00", addr)


def serve_rrq(filename, addr, opts):
    path = os.path.normpath(os.path.join(ROOT, filename))
    if not path.startswith(ROOT) or not os.path.isfile(path):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind((BIND, 0))
        err(s, addr, 1, "File not found: " + filename)
        s.close()
        log("RRQ %s from %s -> NOT FOUND" % (filename, addr[0]))
        return

    blksize = 512
    if "blksize" in opts:
        try:
            blksize = max(512, min(1468, int(opts["blksize"])))
        except ValueError:
            pass

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((BIND, 0))
    sock.settimeout(3.0)

    if opts:
        oack = b""
        if "blksize" in opts:
            oack += b"blksize\x00" + str(blksize).encode() + b"\x00"
        if "tsize" in opts:
            oack += b"tsize\x00" + str(os.path.getsize(path)).encode() + b"\x00"
        sock.sendto(struct.pack("!H", OACK) + oack, addr)
        try:
            pkt, _ = sock.recvfrom(1024)
            op = struct.unpack("!H", pkt[:2])[0]
            if op == ERROR:
                sock.close()
                log("RRQ %s from %s -> client aborted" % (filename, addr[0]))
                return
        except socket.timeout:
            sock.close()
            log("RRQ %s from %s -> OACK timeout" % (filename, addr[0]))
            return

    log("RRQ %s from %s (blksize=%d, size=%d)" % (filename, addr[0], blksize, os.path.getsize(path)))
    seq = 1
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(blksize)
            payload = struct.pack("!HH", DATA, seq & 0xFFFF) + chunk
            for attempt in range(5):
                sock.sendto(payload, addr)
                try:
                    pkt, _ = sock.recvfrom(1024)
                    op, ack_seq = struct.unpack("!HH", pkt[:4])
                    if op == ACK and (ack_seq & 0xFFFF) == (seq & 0xFFFF):
                        break
                    if op == ERROR:
                        sock.close()
                        log("RRQ %s from %s -> client error" % (filename, addr[0]))
                        return
                except socket.timeout:
                    continue
            else:
                sock.close()
                log("RRQ %s from %s -> timeout at block %d" % (filename, addr[0], seq))
                return
            if len(chunk) < blksize:
                break
            seq += 1
    sock.close()
    log("DONE %s -> %s" % (filename, addr[0]))


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    srv.bind((BIND, PORT))
    log("TFTP server on %s:%d serving %s" % (BIND, PORT, ROOT))
    while True:
        pkt, addr = srv.recvfrom(2048)
        if len(pkt) < 4:
            continue
        try:
            op = struct.unpack("!H", pkt[:2])[0]
            if op == RRQ:
                filename, mode, opts = parse_req(pkt)
                serve_rrq(filename, addr, opts)
            elif op == WRQ:
                filename, mode, opts = parse_req(pkt)
                log("WRQ %s from %s -> refused" % (filename, addr[0]))
                err(srv, addr, 2, "Write not allowed")
        except Exception as exc:
            log("ERROR handling request from %s: %r" % (addr, exc))


if __name__ == "__main__":
    main()
