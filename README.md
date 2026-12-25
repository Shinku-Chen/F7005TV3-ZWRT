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
| **Full** | 需要代理、组播转发或网络诊断 | Standard 全部功能，另加 OpenClash（含 Mihomo）、UDPXY、XUPnPD、tcpdump、iperf3 和 mtr |

当前构建配置不预装 Tailscale 和夸克 WebDAV，可从 iStore 按需安装。[查看五版功能对比](#固件功能对比)

在 [GitHub Actions](https://github.com/Shinku-Chen/F7005TV3-ZWRT/actions/workflows/build.yml) 的成功构建中按版本下载名称含 `firmware` 的压缩包（保留 30 天）。工作流仅手动触发。两版解压后的文件同名，请分目录保存。

升级前先备份配置和应用数据，按[构建与升级说明](docs/standard.md)核对校验值和机型，再通过 LuCI 上传 `*-sysupgrade.bin`。无需套用首次刷机的内核修补步骤。

### Full 真机验证

在一台电信版 F7005TV3 HW V3.1 上，通过 SSH 执行 `sysupgrade` 升级到 [2026-12-25 Full](https://github.com/Shinku-Chen/F7005TV3-ZWRT/releases/tag/firmware-zwrt-20261225)（[构建 #7](https://github.com/Shinku-Chen/F7005TV3-ZWRT/actions/runs/51743633755)）。**设备保留了原有配置并成功重启**。Linux 从 7.3.7 升至 7.3.10。

- **启动**　上游 265 补丁自动选中 `ubiblock0_0`，无需手写 `root=`。SquashFS 根文件系统挂载成功，`/overlay` 可读写，升级后可用约 140 MiB。
- **管理与配置**　SSH 可登录，LuCI 显示 MaoFan 登录页。PON、IPTV、网络、DHCP 和指定网关配置与备份一致。防火墙新增 OpenClash 引用，规则检查通过。
- **软件包**　358 个包的名称和版本均与发布清单一致，Mihomo 核心校验通过。此版仍预装 Tailscale 和夸克 WebDAV。

测试时光口无信号，未验证 PON 注册、实际联网和 IPTV 播放。此次仅测试 Full，未测试 Standard 或 LuCI 网页升级。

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
| 网卡诊断 | ethtool | ethtool-full | ethtool-full | ethtool-full | — |
| 日常管理 | 软件包管理 | ✅ | ✅ | 软件包管理 | ✅ |
| OpenClash + Mihomo | — | — | ✅ | — | — |
| Tailscale | — | — | — | — | ✅ |
| UDPXY / XUPnPD | — | — | ✅ | — | — |
| 夸克 WebDAV | — | — | — | — | ✅ |
| 网络诊断 | — | — | tcpdump、iperf3、mtr | tcpdump、iperf3 | — |
| USB 轻 NAS | — | — | — | — | 仅 USB 机型 |

[插件明细与对比依据](docs/comparison.md) · [设备与分区](docs/device.md) · [插件与 IPTV 配置记录](docs/plugins.md) · [构建配置](configs/)

## 引用仓库

- **固件上游**　[ZWRT](https://github.com/fxfall/ZWRT) 提供 F7005TV3 板级支持、内核和中兴光猫插件。
- **构建与对比参考**　[ZWRT-AutoBuild](https://github.com/XL89757/ZWRT-AutoBuild)（构建与校验）、[MaoWrt](https://github.com/huladabang/MaoWrt)（插件组合与主题）、[PonWrt](https://github.com/pbs05/ponwrt)（功能对比）。
- **两版共用插件**　[MaoFan 主题](https://github.com/huladabang/luci-theme-maofan)、[iStore](https://github.com/istoreos/istore)、[指定网关](https://github.com/huladabang/luci-app-device-gateway)。
- **Full 扩展**　[OpenClash](https://github.com/vernesong/OpenClash)（含 Mihomo 内核）、[XUPnPD 管理页](https://github.com/Kuron88/luci-app-xupnpd)。
- **刷机工具**　[zteOnu](https://github.com/Septrum101/zteOnu) 用于免拆机流程中的原厂 Telnet 准备。
- **GitHub Actions**　[free-disk-space](https://github.com/lumbroso-commons/free-disk-space)、[actions/checkout](https://github.com/actions/checkout)、[actions/upload-artifact](https://github.com/actions/upload-artifact)。
