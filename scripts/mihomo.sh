#!/usr/bin/env bash
# OpenClash core/master, Meta arm64 alpha-gbc76c13. Never run the target ELF on the host.
set -euo pipefail
rev=cd9d3c8d8f310c05481ffcf52750390025418c5d
sha=aae510c46001b8784b1480be94c3c740db9b387e5419604abaafa4189cd99c6d
archive="$1/clash-linux-arm64.tar.gz"
curl -fsSL --retry 3 --max-time 180 -o "$archive" \
    "https://raw.githubusercontent.com/vernesong/OpenClash/$rev/master/meta/clash-linux-arm64.tar.gz"
echo "$sha  $archive" | sha256sum -c -
tar -xOzf "$archive" clash > "$1/clash"
LC_ALL=C readelf -h "$1/clash" | grep -E 'Machine: +AArch64'
install -Dm755 "$1/clash" files/etc/openclash/core/clash_meta
sha256sum files/etc/openclash/core/clash_meta | cut -d' ' -f1 > mihomo.sha256
