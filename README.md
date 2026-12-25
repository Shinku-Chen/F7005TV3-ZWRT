# F7005TV3-ZWRT

中兴 **ZXHN F7005TV3**（中国电信无 Wi-Fi 万兆光猫）的刷机指南、脚本与 ZWRT 固件自动构建仓库。

> 本仓库为公开仓库，只包含刷机指南、脚本、固件与自动构建配置。原厂分区备份（mtd0 / mtd0_b / env 等，含设备唯一的 SN / MAC / LOID / 光校准数据）不放入仓库，由本人本地保存。

## 设备档案

| 项目 | 值 |
| --- | --- |
| 型号 | 中兴 ZXHN F7005TV3（电信版 `vid=4`，HW V3.1） |
| SoC | ZX279133（133s，双核 Cortex-A53 1000 MHz） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB Winbond SPI-NAND（128 KiB 块） |
| 光口 | 10G-EPON / XG-PON BOSA（Semtech GN28L97） |
| 网口 | 1× 2.5G（RTL8221B-VB-CG）+ 3× 1G |
| 无线 / USB | 无 |
| 固件 | ImmortalWrt 25.12-SNAPSHOT（ZWRT `next`），Linux 7.3.7 |
| 分区布局（刷后） | 16 MiB FIT kernel @ 0x01700000 + 216 MiB UBI @ 0x02700000；mtd0~5 原厂分区只读保留 |

## 目录

- `docs/flashing.md` — TTL 刷机指南（原厂 → ZWRT）
- `docs/no-ttl-flashing.md` — 不拆机刷机记录（telnet + 修改版固件，实测流程）
- `docs/device.md` — 分区表、原厂 / 刷后布局与当前系统状态
- `docs/plugins.md` — 已装扩展插件记录（MaoFan 主题、iStore、指定网关、IPTV 专网）
- `scripts/` — 刷机与调试脚本（`fw_tool.py`、`flash-prep.ps1`、`tftp_server.py`、`zte_telnet.py`）
- `.github/workflows/build.yml` — ZWRT F7005TV3 自动构建（`workflow_dispatch`）

## Releases

- `firmware-zwrt-20261209` — 2026-12-09 构建的原版 initramfs / sysupgrade 固件与校验和，另含不拆机路线的修改版：`initramfs2_16m.bin`、`kernel_patched.fit`、`sysupgrade_patched.bin` 及 `patched.sha256`
- `firmware-patched-20261209` — 历史标签；修改版已并入 `firmware-zwrt-20261209`

下载固件：

```bash
gh release download -R Shinku-Chen/F7005TV3-ZWRT firmware-zwrt-20261209
```

> 修改版固件改动说明、完整不拆机流程与注意事项见 `docs/no-ttl-flashing.md`。
> 原厂闪存备份与原厂环境变量（`env0.bin` 等）含设备唯一身份信息，未上传到 GitHub，请本地妥善保存；请勿套用他人的 env 文件，按指南从自己的备份生成。

## 固件功能与版本区别

`standard` 与 `full` 使用同一份 ZWRT / ImmortalWrt 25.12-SNAPSHOT 固件（Linux 7.3.7），都保留 ZX279133 的 NPU 硬件加速、PON、IPTV 与中文 LuCI；区别在预装扩展。下表同时对照 [ZWRT](https://github.com/fxfall/ZWRT) 上游默认编译、[PonWrt](https://github.com/pbs05/ponwrt) 与 [MaoWrt](https://github.com/huladabang/MaoWrt) 的默认 / 发布配置（后两者为不同硬件平台，仅作功能参考，不能与 F7005TV3 互刷）。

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

- `standard`（默认）选择 40 个必选包，覆盖桥接 / 光猫的日常使用；`full` 在其上追加 `configs/plugins-full.conf` 中的 8 个包，并关闭 Ruby YJIT 以避免额外 Rust 构建依赖。
- Tailscale 与夸克 WebDAV 不再随 Full 预装，可在设备上的 iStore 中按需安装（在线目录需本机能联网）。
- 两版都不写入个人网络、PON 认证、桥接、DHCP 或网关规则；首次初始化默认使用 MaoFan 主题，之后可切换并随配置保留。两版均使用 ZWRT 上游 265 补丁自动选择根设备，保留原始内核命令行。
- ZWRT 列是上游 fxfall/ZWRT 对 `zte_f7005tv3` 的默认编译（`zx279133/target.mk` 默认包 + `pon-onus.mk` 的 `ZTE_ONU_COMMON_PACKAGES`，不额外加包）；其 IPTV、行为审计等插件只在仓库中提供，默认未选。PonWrt 取 `configs/an7581.config` + `configs/release.config`；MaoWrt 取 `configs/common.config` + `configs/usb-lite.config` + 平台配置。`✅` 表示默认包含，`—` 表示默认未包含。
- 平台不同，不能互刷：PonWrt 仅适配 Airoha AN7581 / AN7583 的烽火、Gemtek、Nokia 等光猫；MaoWrt 适配 MT7981 / MT7986 / MT7987 / MT7988 与 IPQ6000 / IPQ6010 / IPQ9570 等 Wi-Fi 6/7 路由器。
- 产物仅用于已有兼容布局的 LuCI 升级，保留 30 天。首次使用前请阅读[构建与升级说明](docs/standard.md)，旧版修改启动参数的流程不适用于这两个版本。

### 手动构建

在 [GitHub Actions](https://github.com/Shinku-Chen/F7005TV3-ZWRT/actions/workflows/build.yml) 选择 **Build ZWRT F7005TV3 firmware** → **Run workflow** 手动触发。工作流只有 `workflow_dispatch`，不会随 push 或定时自动构建；等上游 ZWRT 更新后再改 `ref`（默认锁定已核对的提交）并手动运行。

`edition` 可选 `standard`、`full` 或 `both`（并行构建两版）；可用 `check_only` 只验证包配置，用 `extra_packages` 追加空格分隔的包名。完整编译会通过 `tee` 实时输出构建日志，并每 60 秒打印一次 `build.log` 行数和最后一行进度。

## 相关链接

- ZWRT: https://github.com/fxfall/ZWRT
- PonWrt: https://github.com/pbs05/ponwrt
- MaoWrt: https://github.com/huladabang/MaoWrt
- MaoFan 主题: https://github.com/huladabang/luci-theme-maofan
- zteOnu（原厂开启 telnet 工具）: https://github.com/Septrum101/zteOnu
