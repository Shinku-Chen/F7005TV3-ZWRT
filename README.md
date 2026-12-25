# F7005TV3-ZWRT

中兴 **ZXHN F7005TV3**（中国电信无 Wi-Fi 万兆光猫）的刷机指南、设备备份与 ZWRT 固件自动构建仓库。

> 本仓库为私有仓库。原厂分区备份含设备唯一的 SN / MAC / LOID / 光校准数据，只作为私有 Release 附件保存，不进入 git 历史。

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
- `docs/device.md` — 分区表、原厂 / 刷后布局与当前系统状态
- `docs/plugins.md` — 已装扩展插件记录（MaoFan 主题、iStore、指定网关、IPTV 专网）
- `scripts/` — 刷机与调试脚本（`fw_tool.py`、`flash-prep.ps1`、`tftp_server.py`、`zte_telnet.py`）
- `builds/20261209/` — 2026-12-09 固件构建的 manifest 与校验和
- `.github/workflows/build.yml` — ZWRT F7005TV3 自动构建（`workflow_dispatch`）

## Releases（私有附件）

- `backup-stock-20261209` — 原厂整片闪存备份（mtd0 / mtd0_b）与 U-Boot 环境变量（env0 / env_stage1 / env_stage2）压缩包
- `firmware-zwrt-20261209` — 2026-12-09 构建的 initramfs / sysupgrade 固件与校验和

下载（需已登录并有本仓库权限）：

```bash
gh release download -R Shinku-Chen/F7005TV3-ZWRT backup-stock-20261209
gh release download -R Shinku-Chen/F7005TV3-ZWRT firmware-zwrt-20261209
```

## 自动构建

GitHub Actions → **Build ZWRT F7005TV3 firmware** → Run workflow：

- 可填 ZWRT 分支 / 标签（默认 `next`）与额外 `CONFIG_PACKAGE_<name>` 包名（空格分隔）
- 产物上传为 Actions artifact（保留 30 天）
- 私有仓库免费 Actions 额度为 2000 分钟 / 月，OpenWrt 全量编译较慢，注意额度

## 相关链接

- ZWRT: https://github.com/fxfall/ZWRT
- MaoFan 主题: https://github.com/huladabang/luci-theme-maofan