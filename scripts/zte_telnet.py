#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZTE F7005TV3 原厂 telnet 批量命令小工具：python zte_telnet.py "cmd1" "cmd2" ..."""
import os
import socket
import sys
import time

HOST = os.environ.get("ZTE_HOST", "192.168.1.1")
PORT = 23
USER = os.environ.get("ZTE_USER", "root")
PASS = os.environ.get("ZTE_PASS", "Zte521")
IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240


class Telnet:
    def __init__(self, host, port, timeout=15):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(0.5)
        self.buf = b""

    def _process(self, raw):
        text = bytearray()
        rep = bytearray()
        i = 0
        while i < len(raw):
            if raw[i] != IAC:
                text.append(raw[i])
                i += 1
                continue
            if i + 1 >= len(raw):
                return bytes(text), bytes(rep), raw[i:]
            cmd = raw[i + 1]
            if cmd == IAC:
                text.append(IAC)
                i += 2
                continue
            if cmd in (DO, WILL):
                if i + 2 >= len(raw):
                    return bytes(text), bytes(rep), raw[i:]
                opt = raw[i + 2]
                rep += bytes([IAC, WONT if cmd == DO else DONT, opt])
                i += 3
                continue
            if cmd in (DONT, WONT):
                if i + 2 >= len(raw):
                    return bytes(text), bytes(rep), raw[i:]
                i += 3
                continue
            if cmd == SB:
                j = raw.find(bytes([IAC, SE]), i + 2)
                if j < 0:
                    return bytes(text), bytes(rep), raw[i:]
                i = j + 2
                continue
            i += 2
        return bytes(text), bytes(rep), b""

    def read_until(self, patterns, timeout=20):
        deadline = time.time() + timeout
        chunks = bytearray()
        while time.time() < deadline:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
            except socket.timeout:
                continue
            text, rep, self.buf = self._process(self.buf + data)
            if rep:
                self.sock.sendall(rep)
            chunks += text
            for p in patterns:
                if p in chunks:
                    return bytes(chunks)
        return bytes(chunks)

    def send(self, s):
        self.sock.sendall((s + "\r\n").encode("utf-8", "replace"))

    def login(self):
        data = self.read_until([b"login:", b"Login:", b"username:", b"#", b"$"], 10)
        low = data.lower()
        if b"login:" in low or b"username:" in low:
            self.send(USER)
            data = self.read_until([b"assword", b"#", b"$", b">"], 10)
        if b"assword" in data.lower():
            self.send(PASS)
            data = self.read_until([b"#", b"$", b">"], 10)
        return data

    def run(self, cmd, timeout=30):
        marker = "__END__"
        self.send(cmd + " ; echo __EN''D__$?__")
        data = self.read_until([b"__END__"], timeout)
        text = data.decode("utf-8", "replace").replace("\r", "")
        return text

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def main():
    cmds = sys.argv[1:]
    timeout = 60
    if cmds and cmds[0].startswith("--timeout="):
        timeout = int(cmds[0].split("=", 1)[1])
        cmds = cmds[1:]
    if not cmds:
        print(__doc__)
        return 1
    t = Telnet(HOST, PORT)
    try:
        login_out = t.login()
        if b"assword" in login_out.lower() or b"incorrect" in login_out.lower():
            print("LOGIN FAILED:", login_out.decode("utf-8", "replace"))
            return 2
        for cmd in cmds:
            print("$ " + cmd)
            out = t.run(cmd, timeout=timeout)
            print(out)
    finally:
        t.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
