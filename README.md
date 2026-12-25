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
- `builds/20261209/` — 2026-12-09 固件构建的 manifest、原版与修改版校验和
- `.github/workflows/build.yml` — ZWRT F7005TV3 自动构建（`workflow_dispatch`）

## Releases

- `firmware-zwrt-20261209` — 2026-12-09 构建的 initramfs / sysupgrade 固件与校验和
- `firmware-patched-20261209` — 历史实测修改版，Release 已撤下，仅保留标签和校验记录

下载固件：

```bash
gh release download -R Shinku-Chen/F7005TV3-ZWRT firmware-zwrt-20261209
```

> 修改版固件改动说明、完整不拆机流程与注意事项见 `docs/no-ttl-flashing.md`。
> 原厂闪存备份与原厂环境变量（`env0.bin` 等）含设备唯一身份信息，未上传到 GitHub，请本地妥善保存；请勿套用他人的 env 文件，按指南从自己的备份生成。

## 自动构建 Standard / Full

在 [GitHub Actions](https://github.com/Shinku-Chen/F7005TV3-ZWRT/actions/workflows/build.yml) 选择 **Build ZWRT F7005TV3 firmware** → Run workflow。选择 `edition`，可用 `check_only` 单独验证包配置，用 `extra_packages` 追加空格分隔的包名。

| 选项 | 产物 |
| --- | --- |
| `standard`（默认） | MaoFan（默认）、Argon、UPnP（默认关闭）、ethtool-full、指定网关、iStore、IPTV、PON、SQM、流量统计、网页终端和文件管理器 |
| `full` | Standard 全部组件，另含 OpenClash 与 ARM64 Mihomo、Tailscale 管理页、UDPXY、XUPnPD、夸克 WebDAV、tcpdump、iperf3 和 mtr |
| `both` | 两个独立的构建任务，分别上传产物 |

两个版本均使用 ZWRT 上游 265 补丁自动选择根设备，保留原始内核命令行。产物仅用于已有兼容布局的 LuCI 升级，保留 30 天。首次使用前请阅读[构建与升级说明](docs/standard.md)，旧版修改启动参数的流程不适用于这两个版本。

## 相关链接

- ZWRT: https://github.com/fxfall/ZWRT
- MaoFan 主题: https://github.com/huladabang/luci-theme-maofan
- zteOnu（原厂开启 telnet 工具）: https://github.com/Septrum101/zteOnu
