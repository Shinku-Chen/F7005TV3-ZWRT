#!/usr/bin/env bash
# OpenClash core branch latest Meta arm64 core. Never run the target ELF on the host.
set -euo pipefail
archive="$1/clash-linux-arm64.tar.gz"
curl -fsSL --retry 3 --max-time 180 -o "$archive" \
    "https://raw.githubusercontent.com/vernesong/OpenClash/core/master/meta/clash-linux-arm64.tar.gz"
tar -xOzf "$archive" clash > "$1/clash"
LC_ALL=C readelf -h "$1/clash" | grep -E 'Machine: +AArch64'
install -Dm755 "$1/clash" files/etc/openclash/core/clash_meta
sha256sum files/etc/openclash/core/clash_meta | cut -d' ' -f1 > mihomo.sha256
