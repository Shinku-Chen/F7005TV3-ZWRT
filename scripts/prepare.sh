#!/usr/bin/env bash
# Run in a fresh ZWRT checkout, with this repository outside the source tree.
set -euo pipefail
recipe=$(cd "$(dirname "$0")/.." && pwd)
cfg="$recipe/configs"
[[ -f scripts/feeds && -d target/linux/zte ]] || { echo "Expected a ZWRT checkout" >&2; exit 1; }
mkdir -p package/shinku
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

# Import only the package directories. iStore manages its own runtime APK repo.
while IFS='|' read -r repo rev subdir; do
    [[ -z "$repo" || "$repo" == \#* ]] && continue
    [[ "$rev" =~ ^[0-9a-f]{40}$ ]] || exit 1
    echo "Importing $repo at $rev"
    src="$scratch/${repo##*/}"
    git init -q "$src"
    git -C "$src" fetch -q --depth=1 "https://github.com/$repo.git" "$rev"
    git -C "$src" checkout -q --detach "$rev"
    if [[ "$subdir" == . ]]; then
        dest="package/shinku/${repo##*/}"
        mkdir "$dest"
        git -C "$src" archive "$rev" | tar -x -C "$dest"
        test -f "$dest/Makefile"
    else
        for pkg in "$src/$subdir"/*/Makefile; do
            test -f "$pkg"
            cp -a "$(dirname "$pkg")" package/shinku/
        done
    fi
done < "$cfg/packages.extra.conf"

./scripts/feeds update -a
./scripts/feeds install -a

# This image is for the existing kernel + shared UBI layout only.
kernel_cfg=target/linux/zte/zx279133/config-7.3
grep -qx 'CONFIG_CMDLINE_FORCE=y' "$kernel_cfg"
grep -Eq '^CONFIG_CMDLINE="[^"]*console=ttyAMA0,[^"]*rootwait[^"]*"$' "$kernel_cfg"
if grep -Eq '^CONFIG_CMDLINE=".*(root=|ubi\.block=)' "$kernel_cfg"; then
    echo 'Upstream boot parameters changed. Review root device selection.' >&2
    exit 1
fi
sed -i '/^CONFIG_CMDLINE=/s/"$/ root=\/dev\/ubiblock0_0 ubi.block=0,rootfs"/' "$kernel_cfg"
install -Dm755 "$recipe/files/etc/uci-defaults/99-shinku-defaults" files/etc/uci-defaults/99-shinku-defaults

cp "$cfg/base.config" .config
{
    cat "$cfg/plugins.conf" "$cfg/plugins-zte_f7005tv3.conf"
    printf '\n%s\n' "${EXTRA_PACKAGES:-}" | tr '[:space:]' '\n'
} | sed '/^#/d; /^$/d' | LC_ALL=C sort -u > shinku-packages.txt
while read -r pkg; do
    [[ "$pkg" =~ ^[a-zA-Z0-9][a-zA-Z0-9._+-]*$ ]] || { echo "Invalid package: $pkg" >&2; exit 1; }
    printf 'CONFIG_PACKAGE_%s=y\n' "$pkg" >> .config
done < shinku-packages.txt

make defconfig
missing=0
while read -r key; do
    if ! grep -Fxq "$key" .config; then
        echo "Not selected: $key" >&2
        missing=1
    fi
done < <(grep '=y$' "$cfg/base.config"; sed 's/^/CONFIG_PACKAGE_/;s/$/=y/' shinku-packages.txt)
if grep -Eq '^CONFIG_(TARGET_ROOTFS_INITRAMFS|FEED_istore)=y$' .config; then
    echo "Unexpected initramfs or runtime iStore feed" >&2
    exit 1
fi
exit "$missing"
