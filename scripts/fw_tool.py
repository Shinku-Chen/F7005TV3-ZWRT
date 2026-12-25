#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F7005TV3 不拆机刷机辅助工具（纯标准库）"""
import sys, io, os, gzip, zlib, hashlib, struct, tarfile

OLD_CMDLINE = b"earlycon console=ttyAMA0,115200n8 rootfstype=squashfs ro rootwait"
NEW_CMDLINE = b"console=ttyAMA0,115200 root=/dev/ubiblock0_0 ubi.block=0,rootfs"
ENV_SIZE = 0x20000


class Node:
    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.props = {}
        self.children = []


def parse_fdt(d):
    h = struct.unpack(">10I", d[:40])
    if h[0] != 0xD00DFEED:
        raise ValueError("not FDT")
    strings = d[h[3]:h[3] + h[8]]
    s = d[h[2]:h[2] + h[9]]

    def sname(o):
        e = strings.find(b"\x00", o)
        return strings[o:e].decode("latin-1")

    root = Node("")
    cur = root
    pos = 0
    while pos < len(s):
        tok = struct.unpack(">I", s[pos:pos + 4])[0]
        pos += 4
        if tok == 1:
            e = s.find(b"\x00", pos)
            n = Node(s[pos:e].decode("latin-1"), cur)
            cur.children.append(n)
            cur = n
            pos = (e + 1 + 3) & ~3
        elif tok == 2:
            cur = cur.parent
        elif tok == 3:
            ln, no = struct.unpack(">II", s[pos:pos + 8])
            pos += 8
            cur.props[sname(no)] = s[pos:pos + ln]
            pos = (pos + ln + 3) & ~3
        elif tok == 9:
            break
    if len(root.children) == 1 and root.children[0].name == "":
        r = root.children[0]
        r.parent = None
        return r
    return root


def fdt_strings(d):
    h = struct.unpack(">10I", d[:40])
    sb = d[h[3]:h[3] + h[8]]
    m = {}
    for off in range(len(sb)):
        if off == 0 or sb[off - 1] == 0:
            e = sb.find(b"\x00", off)
            if e < 0:
                break
            m.setdefault(sb[off:e].decode("latin-1"), off)
    return sb, m


def fdt_dump(root, base_strings, base_map):
    stridx = dict(base_map)
    strings = bytearray(base_strings)

    def sget(name):
        if name not in stridx:
            stridx[name] = len(strings)
            strings.extend(name.encode("latin-1") + b"\x00")
        return stridx[name]

    out = bytearray()

    def emit(node):
        out.extend(struct.pack(">I", 1))
        out.extend(node.name.encode("latin-1") + b"\x00")
        while len(out) % 4:
            out.append(0)
        for name, val in node.props.items():
            out.extend(struct.pack(">III", 3, len(val), sget(name)))
            out.extend(val)
            while len(out) % 4:
                out.append(0)
        for c in node.children:
            emit(c)
        out.extend(struct.pack(">I", 2))

    emit(root)
    out.extend(struct.pack(">I", 9))
    while len(out) % 4:
        out.append(0)
    off_struct = 40 + 16
    off_strings = off_struct + len(out)
    total = off_strings + len(strings)
    return struct.pack(">10I", 0xD00DFEED, total, off_struct, off_strings, 40, 17, 16, 0,
                       len(strings), len(out)) + b"\x00" * 16 + bytes(out) + bytes(strings)


def cmd_init(src, dst):
    d = open(src, "rb").read()
    root = parse_fdt(d)
    ss, smap = fdt_strings(d)
    imgs = [c for c in root.children if c.name == "images"][0]
    fn = [c for c in imgs.children if c.name == "fdt-1"][0]
    fdt = fn.props["data"]
    froot = parse_fdt(fdt)
    fss, fsmap = fdt_strings(fdt)
    removed = []

    def walk(n):
        if "label" in n.props and "read-only" in n.props:
            lab = n.props["label"].rstrip(b"\x00").decode("latin-1")
            if lab not in ("bbt_reserved",):
                del n.props["read-only"]
                removed.append(lab)
        for c in n.children:
            walk(c)

    walk(froot)
    new_fdt = fdt_dump(froot, fss, fsmap)
    fn.props["data"] = new_fdt
    for h in fn.children:
        algo = h.props.get("algo", b"").rstrip(b"\x00")
        if algo == b"crc32":
            h.props["value"] = zlib.crc32(new_fdt).to_bytes(4, "big")
        elif algo == b"sha1":
            h.props["value"] = hashlib.sha1(new_fdt).digest()
    out = fdt_dump(root, ss, smap)
    out = out + b"\xff" * (0x1000000 - len(out))
    open(dst, "wb").write(out)
    print("init ok", dst, len(out), "removed read-only:", removed)


def cmd_kernel(src, dst):
    t = tarfile.open(src)
    name = [n for n in t.getnames() if n.endswith("/kernel")][0]
    d = t.extractfile(name).read()
    root = parse_fdt(d)
    ss, smap = fdt_strings(d)
    imgs = [c for c in root.children if c.name == "images"][0]
    kn = [c for c in imgs.children if c.name == "kernel-1"][0]
    raw = gzip.decompress(kn.props["data"])
    if raw.count(OLD_CMDLINE) < 1:
        raise SystemExit("未找到内置 cmdline")
    new = NEW_CMDLINE + b"\x00" * (len(OLD_CMDLINE) - len(NEW_CMDLINE))
    raw2 = raw.replace(OLD_CMDLINE, new)
    data2 = gzip.compress(raw2, compresslevel=9, mtime=0)
    kn.props["data"] = data2
    for h in kn.children:
        algo = h.props.get("algo", b"").rstrip(b"\x00")
        if algo == b"crc32":
            h.props["value"] = zlib.crc32(data2).to_bytes(4, "big")
        elif algo == b"sha1":
            h.props["value"] = hashlib.sha1(data2).digest()
    out = fdt_dump(root, ss, smap)
    open(dst, "wb").write(out)
    print("kernel ok", dst, len(out), "md5", hashlib.md5(out).hexdigest())


def cmd_repack(src, kernel, dst):
    tf = tarfile.open(src)
    names = tf.getnames()
    boards = sorted({n.split("/")[0] for n in names if "/" in n})
    if len(boards) != 1:
        raise SystemExit("tar 结构异常: %s" % boards)
    board = boards[0]
    k = open(kernel, "rb").read()
    root = tf.extractfile(board + "/root").read()
    control = tf.extractfile(board + "/CONTROL").read()
    buf = io.BytesIO()
    t = tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT)
    for name, data, mode in ((board + "/", b"", 0o755), (board + "/CONTROL", control, 0o644),
                             (board + "/kernel", k, 0o644), (board + "/root", root, 0o644)):
        ti = tarfile.TarInfo(name)
        ti.size = len(data)
        ti.mode = mode
        ti.mtime = 1765200000
        ti.uid = ti.gid = 0
        ti.uname = ti.gname = "root"
        t.addfile(ti, io.BytesIO(data))
    t.close()
    out = buf.getvalue()
    open(dst, "wb").write(out)
    print("repack ok", dst, len(out), "md5", hashlib.md5(out).hexdigest(), "board", board)


def cmd_env(src, bootcmd, dst):
    d = open(src, "rb").read()
    sector = d[:ENV_SIZE]
    body = bytearray(sector[4:4 + (ENV_SIZE - 4)])
    entries = [e for e in bytes(body).split(b"\x00") if e]
    key = b"bootcmd="
    done = False
    for i, e in enumerate(entries):
        if e.startswith(key):
            entries[i] = key + bootcmd.encode()
            done = True
            break
    if not done:
        entries.append(key + bootcmd.encode())
    nb = b"\x00".join(entries) + b"\x00"
    if len(nb) > ENV_SIZE - 4:
        raise SystemExit("env 太长")
    nb = nb + b"\x00" * (ENV_SIZE - 4 - len(nb))
    crc = zlib.crc32(nb) & 0xFFFFFFFF
    out = struct.pack("<I", crc) + nb
    open(dst, "wb").write(out)
    print("env ok", dst, "crc", hex(crc), "bootcmd:", bootcmd)


def cmd_serve(port, root):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *a):
            print("[http] " + (fmt % a), flush=True)

        def _p(self):
            return os.path.join(root, os.path.basename(self.path.split("?")[0].lstrip("/")))

        def do_GET(self):
            p = self._p()
            if not os.path.isfile(p):
                self.send_response(404)
                self.end_headers()
                return
            size = os.path.getsize(p)
            self.send_response(200)
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with open(p, "rb") as f:
                while True:
                    c = f.read(1 << 20)
                    if not c:
                        break
                    self.wfile.write(c)

        def do_PUT(self):
            p = self._p()
            ln = int(self.headers.get("Content-Length", "0"))
            chunked = "chunked" in (self.headers.get("Transfer-Encoding") or "").lower()
            print("[http] PUT", p, "len=", ln, "chunked=", chunked, dict(self.headers), flush=True)
            if chunked:
                with open(p, "wb") as f:
                    while True:
                        line = self.rfile.readline().strip()
                        if not line:
                            continue
                        size = int(line.split(b";")[0], 16)
                        if size == 0:
                            while True:
                                tail = self.rfile.readline()
                                if tail in (b"", b"\r\n", b"\n"):
                                    break
                            break
                        left = size
                        while left > 0:
                            c = self.rfile.read(min(1 << 20, left))
                            if not c:
                                break
                            f.write(c)
                            left -= len(c)
                        self.rfile.readline()
            else:
                with open(p, "wb") as f:
                    while ln > 0:
                        c = self.rfile.read(min(1 << 20, ln))
                        if not c:
                            break
                        f.write(c)
                        ln -= len(c)
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(b"ok")
            self.close_connection = True
            print("[http] PUT", p, os.path.getsize(p), flush=True)

    print("[http] listening 0.0.0.0:%s dir=%s" % (port, root), flush=True)
    ThreadingHTTPServer(("0.0.0.0", int(port)), H).serve_forever()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    c = sys.argv[1]
    if c == "init":
        cmd_init(sys.argv[2], sys.argv[3])
    elif c == "kernel":
        cmd_kernel(sys.argv[2], sys.argv[3])
    elif c == "repack":
        cmd_repack(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "env":
        cmd_env(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "serve":
        cmd_serve(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
