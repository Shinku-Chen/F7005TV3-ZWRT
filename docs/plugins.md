# 已装扩展插件记录

> 光猫无外网（纯桥接），以下扩展多为 PC 端下载后离线安装 / 手动解包。

| 插件 | 版本 | 来源 | 安装方式与说明 |
| --- | --- | --- | --- |
| MaoFan 主题套件 (`luci-theme-maofan` / `luci-app-maofan` / `maofan-data` / `maofan-stun`) | 1.3.3-r1 | huladabang/luci-theme-maofan | 离线解包到 `/`（apk 系统）；已设为当前 LuCI 主题（`luci.main.mediaurlbase=/luci-static/maofan`） |
| iStore (`luci-app-store` + `luci-lib-taskd` + `luci-lib-xterm` + `taskd`) | 0.2.1-r1 / 1.0.26 / 4.18.0 / 1.0.3-r2 | istoreos/istore-repo（apk 包） | apk 正式安装；补齐 36 个依赖（curl、tar、luci-compat、luci-lua-runtime、lua、libuci-lua、mount-utils、script-utils、coreutils 等，来自 ImmortalWrt 25.12-SNAPSHOT 官方 feed）；补装 `librt` 1.2.5-r5 兼容包。离线时应用列表不可用 |
| 指定网关 (`luci-app-device-gateway`) | 1.0.0-r1 | huladabang/luci-app-device-gateway | 解包 ipk 到 `/`；菜单：网络 → 指定网关；`/etc/init.d/device-gateway` 已启用 |
| IPTV 专网 (`luci-app-zte-iptv` + `zte-iptv-msd` + `zte-iptv-omcproxy`) | 2.0.0-r18 / 1.0.0-r7 / 1.0.0-r7 | fxfall/ZWRT `package/zte/` | 两个 C 程序用 Zig 交叉编译（`aarch64-linux-musl`），其余文件手动解包到 `/`；rpcd ucode 插件 `luci.zte-iptv` 已注册；`zte-iptv` 服务已启用；默认 `enabled=0` 未启用业务 |

## iStore 额外安装的依赖（apk）

`curl`、`tar`、`luci-compat`、`luci-lua-runtime`、`luci-lib-jsonc`、`luci-lib-nixio`、`lua`、`libuci-lua`、`liblua5.1.5`、`liblucihttp-lua`、`libubus-lua`、`ucode-mod-lua`、`luci-lib-base`、`luci-lib-ip`、`mount-utils`、`script-utils`、`libmount1`、`libuuid1`、`libblkid1`、`libsmartcols1`、`coreutils`、`coreutils-stty`、`libcurl4`、`libnghttp2-14`、`libbz2-1.0`、`bzip2`、`libattr`、`libacl`、`libzstd`、`liblzma`、`xz-utils`、`xz`、`librt`