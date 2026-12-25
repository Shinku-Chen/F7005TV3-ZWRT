# 固件功能对比

[Standard 和 Full](standard.md) 面向电信版 F7005TV3。下表比较本仓库的预装配置与 [ZWRT](https://github.com/fxfall/ZWRT)、[PonWrt](https://github.com/pbs05/ponwrt)、[MaoWrt](https://github.com/huladabang/MaoWrt) 的默认或发布配置。PonWrt 和 MaoWrt 适配其他硬件，仅供参考，不能互刷。

旧构建的预装包可能不同，具体以下载包中的 `.manifest` 为准。

| 功能 | 说明 | ZWRT | standard | full | PonWrt | MaoWrt |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| PON 管理 | `luci-app-zte-pon`、`zte-pon-tools`（PonWrt 为 Airoha PON 工具） | ✅ | ✅ | ✅ | ✅ | — |
| 硬件加速 | ZX279133 NPU（PonWrt 为 Airoha NPU；MaoWrt 为平台 HNAT / WED / NSS / PPE） | ✅ | ✅ | ✅ | ✅ | ✅ |
| IPTV 组播 | `luci-app-zte-iptv`、`zte-iptv-omcproxy`、`zte-iptv-msd`：专网桥接 / IGMP 代理 / 组播转单播 | — | ✅ | ✅ | — | — |
| 硬件 SQM | `luci-app-zte-sqm`：NPU 硬件队列限速（PonWrt 仅有 CAKE 队列调度） | ✅ | ✅ | ✅ | CAKE | — |
| 行为审计 | `luci-app-zte-audit`：NPU 协同的 L7 行为审计 | — | ✅ | ✅ | — | — |
| CPU 调频 | `cpufreq` + `luci-app-cpufreq` | ✅ | ✅ | ✅ | — | — |
| VPN / 加密加速 | `wireguard-tools`、`luci-proto-wireguard`、IPsec/XFRM、`kmod-tls`、`kmod-npu-tun`、BTTL 硬件加密 | ✅ | ✅ | ✅ | 仅 `kmod-wireguard` | — |
| 主题 | MaoFan（默认）、Argon、Design、Bootstrap | Bootstrap、Design | ✅ | ✅ | Argon、Bootstrap | MaoFan |
| 指定网关 | `luci-app-device-gateway`：通过本机 dnsmasq 下发 DHCPv4 网关选项 | — | ✅ | ✅ | — | ✅ |
| iStore | `luci-app-store` 及 taskd 运行时（在线目录需本机能联网） | — | ✅ | ✅ | — | ✅ |
| UPnP | `luci-app-upnp` + miniupnpd，默认关闭 | — | ✅ | ✅ | ✅ | ✅ |
| 网卡诊断 | `ethtool-full`（命令仍为 `ethtool`） | ethtool | ✅ | ✅ | ✅ | — |
| 日常管理 | 文件管理器、ttyd 网页终端、nlbwmon 流量统计、软件包管理 | 软件包管理 | ✅ | ✅ | 软件包管理 | ✅ |
| 代理工具 | Full 内置 OpenClash + ARM64 Mihomo 核心；MaoWrt 的 CI 禁止代理插件 | — | — | ✅ | — | — |
| Tailscale | `tailscale` + 管理页（iStore 按需安装） | — | — | — | — | ✅ |
| UDPXY / XUPnPD | 组播转 HTTP / DLNA | — | — | ✅ | — | — |
| 夸克 WebDAV | `quark-webdav-lite`（iStore 按需安装） | — | — | — | — | ✅ |
| 网络诊断 | tcpdump、iperf3、mtr | — | — | ✅ | tcpdump、iperf3 | — |
| USB 轻 NAS | Samba4、USB 存储与 USB 共享上网 | — | — | — | — | 仅 USB 机型 |

## 对比依据

- ZWRT 列是上游 fxfall/ZWRT 对 `zte_f7005tv3` 的默认编译（`zx279133/target.mk` 默认包 + `pon-onus.mk` 的 `ZTE_ONU_COMMON_PACKAGES`，不额外加包）；其 IPTV、行为审计等插件只在仓库中提供，默认未选。PonWrt 取 `configs/an7581.config` + `configs/release.config`；MaoWrt 取 `configs/common.config` + `configs/usb-lite.config` + 平台配置。`✅` 表示默认包含，`—` 表示默认未包含。
- 平台不同，不能互刷：PonWrt 仅适配 Airoha AN7581 / AN7583 的烽火、Gemtek、Nokia 等光猫；MaoWrt 适配 MT7981 / MT7986 / MT7987 / MT7988 与 IPQ6000 / IPQ6010 / IPQ9570 等 Wi-Fi 6/7 路由器。
