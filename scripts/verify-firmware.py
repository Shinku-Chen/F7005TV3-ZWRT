#!/usr/bin/env python3
"""Check a native F7005TV3 sysupgrade archive without rewriting it."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys
import tarfile
import zlib

from fw_tool import parse_fdt

BOARD = "zte_f7005tv3"
COMPAT = "zte,f7005tv3"
MIB = 1 << 20


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def child(node, name):
    found = [c for c in node.children if c.name == name]
    require(len(found) == 1, f"Missing or duplicate FIT node: {name}")
    return found[0]


def payload(images, name):
    node = child(images, name)
    data = node.props["data"]
    require(node.children, f"Missing hashes for {name}")
    for h in node.children:
        algo = h.props["algo"].rstrip(b"\0").decode()
        digest = (struct.pack(">I", zlib.crc32(data)) if algo == "crc32"
                  else hashlib.new(algo, data).digest())
        require(digest == h.props["value"], f"Bad {algo} for {name}")
    return data


def check_layout(dtb):
    require(COMPAT.encode() in dtb.props["compatible"].split(b"\0"), "Wrong board DTB")
    parts = {}

    def visit(node):
        if node.name.startswith("partition@"):
            label = node.props["label"].rstrip(b"\0").decode()
            require(label not in parts, f"Duplicate partition: {label}")
            parts[label] = node.props
        for item in node.children:
            visit(item)

    visit(dtb)
    sizes = {"u-boot": 3, "others": 2, "parameter tags": 4, "wlan": 4,
             "usercfg": 8, "dbus": 2, "kernel": 16, "ubi": 216, "bbt_reserved": 1}
    require(parts.keys() == sizes.keys(), "Unexpected flash partitions")
    offset = 0
    for label, size in sizes.items():
        props = parts[label]
        require(props["reg"] == struct.pack(">II", offset, size * MIB), f"Bad layout: {label}")
        require(("read-only" in props) == (label not in ("kernel", "ubi")), f"Bad flags: {label}")
        offset += size * MIB
    require(parts["ubi"].get("compatible") == b"linux,ubi\0", "Missing UBI auto-attach")


def check_fit(fit, cmdline):
    require(0 < len(fit) <= 16 * MIB, "Kernel outside 16 MiB slot")
    tree = parse_fdt(fit)
    config = child(child(tree, "configurations"), "config-1")
    require(config.props["kernel"] == b"kernel-1\0" and config.props["fdt"] == b"fdt-1\0"
            and "ramdisk" not in config.props, "Wrong FIT boot configuration")
    images = child(tree, "images")
    check_layout(parse_fdt(payload(images, "fdt-1")))
    raw = gzip.decompress(payload(images, "kernel-1"))
    require(cmdline and cmdline + b"\0" in raw, "Kernel cmdline differs from upstream")
    require(b"ubiblock: device ubiblock%d_%d (%s) set to be root filesystem" in raw and
            b"UBI error: block: can't add '%s' volume" in raw, "Missing ZTE auto-rootfs code")


def main(out):
    image, = out.glob("*-zte_f7005tv3-squashfs-sysupgrade.bin")
    manifest, = out.glob("*-zte_f7005tv3.manifest")
    packages = {line.split()[0] for line in manifest.read_text().splitlines() if line.strip()}
    wanted = set((out / "shinku-packages.txt").read_text().split())
    wanted.add("luci-i18n-base-zh-cn")
    require(wanted and wanted <= packages, f"Missing packages: {sorted(wanted - packages)}")
    # Extracted by the ZWRT host fwtool, which validates trailer CRC.
    meta = json.loads((out / "metadata.json").read_bytes())
    require(COMPAT in meta["supported_devices"] and meta["version"]["board"] == BOARD
            and meta["version"]["target"] == "zte/zx279133", "Wrong sysupgrade metadata")
    with tarfile.open(image) as archive:
        prefix = f"sysupgrade-{BOARD}/"
        check_fit(archive.extractfile(prefix + "kernel").read(),
                  (out / "upstream-cmdline.txt").read_bytes().strip())
        root = archive.getmember(prefix + "root")
        require(0 < root.size < 216 * MIB and archive.extractfile(root).read(4) == b"hsqs",
                "Expected SquashFS inside shared UBI")
    print(f"{image.name}: {len(packages)} packages, {root.size} bytes squashfs, FIT and layout OK")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
