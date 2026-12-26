# F7005TV3-ZWRT

中兴 **ZXHN F7005TV3 电信版**（HW V3.1，`vid=4`）的刷机指南与 [ZWRT](https://github.com/fxfall/ZWRT) 固件构建配置。

**原厂系统**请先完成[首次刷机](#首次刷机)。**已运行 ZWRT** 的设备可直接查看[升级到 Standard 或 Full](#升级到-standard-或-full)。

## 首次刷机

两条路线的固件都在 [2026-12-09 Release](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/tag/firmware-zwrt-20261209)。先阅读对应教程，再下载同一行的文件，按文件名核对 SHA-256。两条路线的镜像不能混用。

| 路线与教程 | 内存版 | 正式包 | 校验文件 |
| --- | --- | --- | --- |
| [免拆机 · Telnet](docs/no-ttl-flashing.md) | [initramfs2_16m.bin](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/initramfs2_16m.bin) | [sysupgrade_patched.bin](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/sysupgrade_patched.bin) | [patched.sha256](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/patched.sha256) |
| [拆机 · TTL + TFTP](docs/flashing.md) | [原版 initramfs.itb](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/immortalwrt-zte-zx279133-zte_f7005tv3-initramfs.itb) | [原版 sysupgrade.bin](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/immortalwrt-zte-zx279133-zte_f7005tv3-squashfs-sysupgrade.bin) | [sha256sums](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/download/firmware-zwrt-20261209/sha256sums) |

> [!WARNING]
> 免拆机路线仅在一台 HW V3.1 上验证过。写入前请核对[机型与分区](docs/device.md)，备份并校验本机整片闪存和 U-Boot 环境，准备好 TTL 救援。备份请保存在本地，切勿套用其他设备的 env 文件。

免拆机正式包已包含 `kernel_patched.fit`，无需单独刷入。生成本机引导环境所需的工具见[刷机脚本](scripts/)。

## 升级到 Standard 或 Full

仅适用于已运行 ZWRT 且分区为 **16 MiB kernel + 216 MiB UBI** 的设备。请勿将升级包上传到原厂管理页。

| 版本 | 适合场景 | 预装功能 |
| --- | --- | --- |
| **Standard**（默认） | 日常桥接、上网和 IPTV | PON 管理、NPU 加速、IPTV 组播、硬件 SQM、iStore、指定网关、UPnP、MaoFan 默认主题及可选 Argon |
| **Full** | 需要代理或网络诊断 | Standard 全部功能，另加 OpenClash（含 Mihomo）、tcpdump、iperf3 和 mtr |

当前构建配置不预装夸克 WebDAV，可从 iStore 按需安装。[查看五版功能对比](#固件功能对比)

当前构建会在固定 ZWRT 提交（`d8a3519`）上应用 `patches/zte-iptv-a-b-hybrid.patch`，为 `luci-app-zte-iptv` 增加上海电信 A+B 混合口桥接（`ipoe_bridge_hybrid`）、A 面 DHCP Option 125 预设、电脑看直播（仅直播 MSD，自动创建 `br-lan.85`）、上海电信 EPG 自动获取 M3U 播放列表（`http://<光猫IP>:4022/playlist.m3u`）与 4022 网页播放器（`/player`，自托管 mpegts.js + MSE；4K HEVC 请用 PotPlayer/VLC）。EPG 拉取器与网页播放器已拆分为可选扩展包 `zte-iptv-epg-shanghai`（Apache-2.0，Standard/Full 配置均已选中），核心 `zte-iptv-msd`（GPL-2.0-only）仅在检测到扩展文件时暴露相关路由；设置 `zte_msd.main.token` 时所有 4022 路径统一要求 `?token=...`，状态页/播放器/M3U 自动透传 token（默认 token 为空）。A+B 混合口 + 仅直播 MSD 已通过 [fxfall/ZWRT#618](https://github.com/fxfall/ZWRT/pull/618) 合入上游 `next`（`ee027bb`）；播放列表/网页播放器功能见上游 PR [fxfall/ZWRT#621](https://github.com/fxfall/ZWRT/pull/621)（未合并前由本仓库补丁携带）。配置步骤、实测状态及 UserID/SN/MAC 抓包获取方法见 [上海电信 A+B 双平面 IPTV 配置](docs/iptv-shanghai.md)（2026-12-26 实测：机顶盒点播、回看、连续直播正常；电脑 PotPlayer 直播正常；EPG 自动播放列表生成 217 个频道并正常播放；2026-12-27 复测拆包暴露、token 开/关、M3U/播放器 token 透传、trap 清理与 A+B 无回归均通过）。

在 [GitHub Actions](https://github.com/Shinku-Chen/F7005TV3-ZWRT/actions/workflows/build.yml) 的成功构建中按版本下载名称含 `firmware` 的压缩包（保留 30 天）。工作流仅手动触发。两版解压后的文件同名，请分目录保存。

Full 不再打包 XUPnPD / `luci-app-xupnpd` 与 UDPXY / `luci-app-udpxy`；组播转 HTTP 使用 Standard 已预装的 `zte-iptv-msd`（单播转换）。

升级前先备份配置和应用数据，按[构建与升级说明](docs/standard.md)核对校验值和机型，再通过 LuCI 上传 `*-sysupgrade.bin`。无需套用首次刷机的内核修补步骤。

## 固件功能对比

✅ 表示默认包含，— 表示默认未包含。PonWrt 和 MaoWrt 适配其他硬件，仅供功能参考，不能互刷。

| 功能 | ZWRT | Standard | Full | PonWrt | MaoWrt |
| --- | :---: | :---: | :---: | :---: | :---: |
| PON 管理 | ✅ | ✅ | ✅ | ✅ | — |
| 硬件加速 | ✅ | ✅ | ✅ | ✅ | ✅ |
| IPTV 组播 | — | ✅ | ✅ | — | — |
| 硬件 SQM | ✅ | ✅ | ✅ | CAKE | — |
| 行为审计 | — | ✅ | ✅ | — | — |
| CPU 调频 | ✅ | ✅ | ✅ | — | — |
| VPN / 加密加速 | ✅ | ✅ | ✅ | 仅 `kmod-wireguard` | — |
| 主题 | Bootstrap、Design | 默认 MaoFan | 默认 MaoFan | Argon、Bootstrap | MaoFan |
| 指定网关 | — | ✅ | ✅ | — | ✅ |
| iStore | — | ✅ | ✅ | — | ✅ |
| UPnP | — | ✅ | ✅ | ✅ | ✅ |
| 网卡诊断 | ethtool | ethtool | ethtool | ethtool-full | — |
| 日常管理 | 软件包管理 | ✅ | ✅ | 软件包管理 | ✅ |
| OpenClash + Mihomo | — | — | ✅ | — | — |
| 夸克 WebDAV | — | — | — | — | ✅ |
| 网络诊断 | — | — | tcpdump、iperf3、mtr | tcpdump、iperf3 | — |
| USB 轻 NAS | — | — | — | — | 仅 USB 机型 |

[插件明细与对比依据](docs/comparison.md) · [设备与分区](docs/device.md) · [插件与 IPTV 配置记录](docs/plugins.md) · [上海电信 A+B 双平面 IPTV](docs/iptv-shanghai.md) · [构建配置](configs/)

## 参考帖子

- [中兴 F7005TV3（电信 HW V3.1）不拆机刷 ImmortalWrt 教程](https://www.right.com.cn/forum/forum.php?mod=viewthread&tid=8501528&extra=page%3D1&page=1) — 免拆机刷机流程来源。
- [中兴 F7005TV3（电信 HW V3.1）原生编译 ZWRT 固件分享，含配套 initramfs 和 TTL 教程](https://www.right.com.cn/forum/forum.php?mod=viewthread&tid=8501156&highlight=7005TV3) — 原版固件与 TTL 教程来源。

## 引用仓库

- **固件上游**　[ZWRT](https://github.com/fxfall/ZWRT) 提供 F7005TV3 板级支持、内核和中兴光猫插件。
- **构建与对比参考**　[ZWRT-AutoBuild](https://github.com/XL89757/ZWRT-AutoBuild)（构建与校验）、[MaoWrt](https://github.com/huladabang/MaoWrt)（插件组合与主题）、[PonWrt](https://github.com/pbs05/ponwrt)（功能对比）。
- **两版共用插件**　[MaoFan 主题](https://github.com/huladabang/luci-theme-maofan)、[iStore](https://github.com/istoreos/istore)、[指定网关](https://github.com/huladabang/luci-app-device-gateway)。
- **Full 扩展**　[OpenClash](https://github.com/vernesong/OpenClash)（含 Mihomo 内核）。
- **IPTV 插件补丁**　[fxfall/ZWRT#618](https://github.com/fxfall/ZWRT/pull/618)（已合入上游 `next`）增加 A+B 混合口桥接与仅直播 MSD，[fxfall/ZWRT#621](https://github.com/fxfall/ZWRT/pull/621) 增加上海电信 EPG 播放列表与网页播放器（可选扩展包 `zte-iptv-epg-shanghai` 与 4022 token 透传）；本仓库以 `patches/zte-iptv-a-b-hybrid.patch` 形式在固定 `d8a3519` 上携带。
- **刷机工具**　[zteOnu](https://github.com/Septrum101/zteOnu) 用于免拆机流程中的原厂 Telnet 准备。
- **GitHub Actions**　[free-disk-space](https://github.com/lumbroso-commons/free-disk-space)、[actions/checkout](https://github.com/actions/checkout)、[actions/upload-artifact](https://github.com/actions/upload-artifact)。
