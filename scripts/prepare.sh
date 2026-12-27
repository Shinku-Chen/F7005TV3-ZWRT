#!/usr/bin/env bash
# Run in a fresh ZWRT checkout, with this repository outside the source tree.
set -euo pipefail
recipe=$(cd "$(dirname "$0")/.." && pwd)
cfg="$recipe/configs"
[[ -f scripts/feeds && -d target/linux/zte ]] || { echo "Expected a ZWRT checkout" >&2; exit 1; }
edition=${EDITION:-standard}
case "$edition" in
    standard|full) ;;
    *) echo "Invalid edition: $edition" >&2; exit 1 ;;
esac

mkdir -p package/shinku
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

# Import only the package directories. iStore manages its own runtime APK repo.
cp "$cfg/packages.extra.conf" shinku-sources.txt
if [[ "$edition" == full ]]; then
    cat "$cfg/packages.full.conf" >> shinku-sources.txt
fi
while IFS='|' read -r repo rev subdir; do
    [[ -z "$repo" || "$repo" == \#* ]] && continue
    src="$scratch/${repo##*/}"
    git init -q "$src"
    if [[ "$rev" == "HEAD" ]]; then
        echo "Importing $repo at default branch HEAD"
        git -C "$src" fetch -q --depth=1 "https://github.com/$repo.git" HEAD
        git -C "$src" checkout -q --detach FETCH_HEAD
    else
        [[ "$rev" =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid ref for $repo: $rev" >&2; exit 1; }
        echo "Importing $repo at $rev"
        git -C "$src" fetch -q --depth=1 "https://github.com/$repo.git" "$rev"
        git -C "$src" checkout -q --detach "$rev"
    fi
    if [[ "$subdir" == . ]]; then
        dest="package/shinku/${repo##*/}"
        mkdir "$dest"
        git -C "$src" archive HEAD | tar -x -C "$dest"
        test -f "$dest/Makefile"
    elif [[ -f "$src/$subdir/Makefile" ]]; then
        cp -a "$src/$subdir" package/shinku/
    else
        for pkg in "$src/$subdir"/*/Makefile; do
            test -f "$pkg"
            cp -a "$(dirname "$pkg")" package/shinku/
        done
    fi
done < shinku-sources.txt

if [[ "$edition" == full ]]; then
    bash "$recipe/scripts/mihomo.sh" "$scratch"
fi

./scripts/feeds update -a
./scripts/feeds install -a

# Keep Argon's configuration migration and registration without switching themes.
argon=feeds/luci/themes/luci-theme-argon/root/etc/uci-defaults/30_luci-theme-argon
grep -Fq 'set luci.themes.Argon=/luci-static/argon' "$argon"
sed -i '\|^[[:space:]]*set luci\.main\.mediaurlbase=/luci-static/argon$|d' "$argon"
if grep -Fq 'mediaurlbase' "$argon"; then
    echo "Review Argon theme selection in $argon" >&2
    exit 1
fi
# Ship UPnP disabled by default without touching restored user settings.
grep -Eq '^[[:space:]]*option[[:space:]]+enabled[[:space:]]+0$' feeds/packages/net/miniupnpd/files/upnpd.config

# Leave CONFIG_CMDLINE untouched. Require the reviewed ZTE automatic ROOT_DEV path.
kernel_cfg=target/linux/zte/zx279133/config-7.3
patch_file=target/linux/zte/patches-7.3/265-mtd-ubi-auto-rootfs-ubiblock.patch
git ls-files --error-unmatch "$patch_file" >/dev/null || { echo "Missing upstream patch $patch_file" >&2; exit 1; }
git diff --quiet -- "$patch_file" || { echo "Upstream patch modified: $patch_file" >&2; exit 1; }
test -s "$patch_file"
sha256sum "$patch_file" > upstream-kernel-patch.sha256
for key in MTD_UBI MTD_UBI_BLOCK SQUASHFS CMDLINE_FORCE; do
    grep -Fxq "CONFIG_${key}=y" "$kernel_cfg" || { echo "Review kernel $key" >&2; exit 1; }
done
sed -n 's/^CONFIG_CMDLINE="\(.*\)"$/\1/p' "$kernel_cfg" > upstream-cmdline.txt
if ! grep -q 'rootfstype=squashfs' upstream-cmdline.txt ||
   grep -Eq '(^| )(root|ubi\.block)=' upstream-cmdline.txt; then
    echo 'Review upstream root selection before building' >&2
    exit 1
fi
install -Dm755 "$recipe/files/etc/uci-defaults/99-shinku-defaults" files/etc/uci-defaults/99-shinku-defaults

cp "$cfg/base.config" .config
if [[ "$edition" == full ]]; then
    echo '# CONFIG_RUBY_ENABLE_YJIT is not set' >> .config
fi
{
    cat "$cfg/plugins.conf" "$cfg/plugins-zte_f7005tv3.conf"
    if [[ "$edition" == full ]]; then cat "$cfg/plugins-full.conf"; fi
    printf '\n%s\n' "${EXTRA_PACKAGES:-}" | tr '[:space:]' '\n'
} | sed '/^#/d; /^$/d' | LC_ALL=C sort -u > shinku-packages.txt
while read -r pkg; do
    [[ "$pkg" =~ ^[a-zA-Z0-9][a-zA-Z0-9._+-]*$ ]] || { echo "Invalid package: $pkg" >&2; exit 1; }
    printf 'CONFIG_PACKAGE_%s=y\n' "$pkg" >> .config
done < shinku-packages.txt

make defconfig
if grep -Fxq 'CONFIG_PACKAGE_ethtool-full=y' .config; then
    echo 'ethtool-full conflicts with ethtool' >&2
    exit 1
fi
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
if [[ "$edition" == full ]] && grep -qx 'CONFIG_RUBY_ENABLE_YJIT=y' .config; then
    echo 'Unexpected Ruby YJIT dependency' >&2
    exit 1
fi
exit "$missing"
