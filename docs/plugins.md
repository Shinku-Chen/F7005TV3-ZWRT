# 已装扩展插件记录

> 光猫无外网（纯桥接），以下扩展多为 PC 端下载后离线安装 / 手动解包。

| 插件 | 版本 | 来源 | 安装方式与说明 |
| --- | --- | --- | --- |
| MaoFan 主题套件 (`luci-theme-maofan` / `luci-app-maofan` / `maofan-data` / `maofan-stun`) | 1.3.3-r1 | huladabang/luci-theme-maofan | 离线解包到 `/`（apk 系统）；已设为当前 LuCI 主题（`luci.main.mediaurlbase=/luci-static/maofan`） |
| iStore (`luci-app-store` + `luci-lib-taskd` + `luci-lib-xterm` + `taskd`) | 0.2.1-r1 / 1.0.26 / 4.18.0 / 1.0.3-r2 | istoreos/istore-repo（apk 包） | apk 正式安装；补齐 36 个依赖（curl、tar、luci-compat、luci-lua-runtime、lua、libuci-lua、mount-utils、script-utils、coreutils 等，来自 ImmortalWrt 25.12-SNAPSHOT 官方 feed）；补装 `librt` 1.2.5-r5 兼容包。离线时应用列表不可用 |
| 指定网关 (`luci-app-device-gateway`) | 1.0.0-r1 | huladabang/luci-app-device-gateway | 解包 ipk 到 `/`；菜单：网络 → 指定网关；`/etc/init.d/device-gateway` 已启用 |
| IPTV 专网 (`luci-app-zte-iptv` + `zte-iptv-msd` + `zte-iptv-omcproxy`) | 2.0.0-r22（本地补丁） / 1.0.0-r10（本地补丁） / 1.0.0-r7 | fxfall/ZWRT `package/zte/` + `patches/zte-iptv-a-b-hybrid.patch` | 两个 C 程序用 Zig 交叉编译（`aarch64-linux-musl`），其余文件手动解包到 `/`；rpcd ucode 插件 `luci.zte-iptv` 已注册；`zte-iptv` 服务已启用；默认 `enabled=0` 未启用业务；补丁版新增 A+B 混合口桥接、仅直播 MSD、上海电信 EPG 自动播放列表与 4022 网页播放器（见下节） |

## 上海电信 A+B 双平面 IPTV（本地补丁）

自 `patches/zte-iptv-a-b-hybrid.patch` 起，构建会在固定 ZWRT 提交 `d8a351989e376e74d902a79430b51c3d828ba9c9` 上应用本地补丁（`scripts/prepare.sh` 中 `git apply`），把 `luci-app-zte-iptv` 升级为带 A+B 混合口桥接（`ipoe_bridge_hybrid`）、仅直播 MSD、播放列表获取与 4022 网页播放器的修改版 `2.0.0-r22`，`zte-iptv-msd` 升至 `1.0.0-r10`：

- 上游提交：A+B 混合口 + 仅直播 MSD 已通过 [fxfall/ZWRT#618](https://github.com/fxfall/ZWRT/pull/618) 合入上游 `next`（`ee027bb`）；上海电信 EPG 播放列表功能见新的上游 PR [fxfall/ZWRT#621](https://github.com/fxfall/ZWRT/pull/621)（未合并前由本仓库补丁一并携带）。因本仓库构建仍固定 `d8a3519`，补丁继续携带上述全部修改。
- 功能：所选 LAN 口保留在 `br-lan`，A 面未标记 VLAN 1 走主 LAN DHCP（插件自动写入/回滚 `dhcp.lan.dhcp_option_force` 的 Option 125 预设），B 面 tagged VLAN 85 + 组播 VLAN 51 映射；运行时 `vlan_filtering=1`、组播口非学习以启用 NPU L2 桥接卸载、nft 隔离，hotplug/init 自动恢复。
- 页面预设（一键填入）：`mode=ipoe_bridge_hybrid`、`wan_dev=pon`、`vlan_id=85`、`mcast_vlan=51`、`lan_ports=lan2`、`auth_type=none`、`bridge_igmp_snooping=0`、`hybrid_opt125=125,00:00:00:00:0c:02:06:48:47:57:2d:43:54:0b:02:00:55`。
- 实测状态（2026-12-26，F7005TV3 HW V3.1 + 上海电信 A+B 双平面机顶盒）：插件 `mode=ipoe_bridge_hybrid`，Option 125 生效、NPU L2 卸载槽位 active；修复 `multi_pon_ports` 后**点播、回看与连续直播正常**（用户真机确认）。
- 电脑看直播（仅直播预设）：MSD 启用时插件自动添加 `br-lan` VLAN 85 `tagged self` 并创建 `br-lan.85`（10.254.254.2/30）；`mcast_iface/igmp_iface=auto` 由 `zte-iptv-msd` init 解析为 `br-lan.85`，`igmp_version=2`、`enable_fcc=0`、`enable_rtsp=0`、端口 `4022`。实测 `curl /rtp/<组播IP>:<端口>` 持续输出 MPEG-TS、PotPlayer 播放正常；FCC/RTSP 回看未启用。
- 上海电信 EPG 播放列表与 4022 网页播放器（`2.0.0-r22` / `1.0.0-r10`，播放列表自 1.0.0-r9 起）：在「单播转换 → 播放列表获取」填写本机机顶盒 UserID / SN / MAC 并启用（UserID 必须填写真实业务账号，伪造会 ottauth 返回 2001；SN/MAC 必须非空，实测可填随机非空/合法值，建议真实），插件内置拉取器走完整 `4kLogAuth → ottauth → EPG` 认证链生成 M3U；页面提供「一键填入上海电信预设」（仅填 `playlist_auth_host=222.68.208.73:7001`、`playlist_interval=900`，占位示例 `12345678@etv1`、`12345678901234567890`、`AA:BB:CC:DD:EE:FF`）与「立即刷新播放列表」。仅内置上海电信 EPG（无数据源选择/自定义 URL 字段）；认证不要求/不发送机顶盒 B 面 IP，页面与 UCI 不含 `playlist_stb_ip`/`playlist_source`/`playlist_url`（旧键在 `apply-msd` 自动清理）。M3U 入口为 `http://<光猫主LAN IP>:4022/playlist.m3u`（别名 `/iptv.m3u`），根路径 `/` 显示状态、M3U 链接与频道按钮（加载完成后清空“正在加载频道列表...”占位，仅 playlist 不存在/失败时提示；频道按钮打开 `/player?url=...&name=...`），网页播放器 `/player` 使用本机自托管 `/mpegts.min.js`（mpegts.js 1.8.0）＋MSE 播放，含 `<video controls>`、返回列表、频道名/URL、错误提示、PotPlayer/VLC 直链与 M3U 链接；H.264 通常可播，4K HEVC 可能不支持，需用 PotPlayer/VLC。当前默认未设置 `zte_msd.main.token`，4022 列表/播放入口无鉴权、对局域网开放。实测生成 217 个频道、PotPlayer 正常播放；失败保留上一份有效 M3U；`playlist_interval=0` 为仅手动刷新。认证必要性实测：无 Cookie/仅 4kLogAuth/缺 UserID/SN/MAC 分别在 EPG 重定向、`pre4kLogAuth 2023`、`r4kLogAuth 2901`、`ottauth 2006` 失败，伪造 UserID 为 `ottauth 2001`，完整授权链才能拉取频道表。默认配置与仓库不含真实 UserID/SN/MAC。UserID / SN / MAC 抓包获取方法见 [docs/iptv-shanghai.md 第 10 节](iptv-shanghai.md#10-通过抓包获取-iptv-userid--sn--mac)。
- 详细步骤、验证命令、实测状态与排障：[上海电信 A+B 双平面 IPTV 配置](iptv-shanghai.md)。
- 注意：该补丁仅作用于构建时的 ZWRT 源码树，不会修改本仓库里其它插件；若升级 ZWRT 上游 ref，需同步确认补丁可干净应用（`scripts/prepare.sh` 会先 `git apply --check`）。

## iStore 额外安装的依赖（apk）

`curl`、`tar`、`luci-compat`、`luci-lua-runtime`、`luci-lib-jsonc`、`luci-lib-nixio`、`lua`、`libuci-lua`、`liblua5.1.5`、`liblucihttp-lua`、`libubus-lua`、`ucode-mod-lua`、`luci-lib-base`、`luci-lib-ip`、`mount-utils`、`script-utils`、`libmount1`、`libuuid1`、`libblkid1`、`libsmartcols1`、`coreutils`、`coreutils-stty`、`libcurl4`、`libnghttp2-14`、`libbz2-1.0`、`bzip2`、`libattr`、`libacl`、`libzstd`、`liblzma`、`xz-utils`、`xz`、`librt`
