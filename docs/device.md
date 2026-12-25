# 设备档案与分区表

## 实测设备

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

## 原厂 → 刷后分区布局

| MTD | 分区名 | 起始偏移 | 大小 | 刷机处理与作用 |
| --- | --- | --- | --- | --- |
| `mtd0` | `u-boot` | `0x00000000` | `3 MiB` | **只读，严禁擦写**（含 `133s` 加密 SPL / U-Boot、`0x280000` 环境变量区） |
| `mtd1` | `others` | `0x00300000` | `2 MiB` | **只读，严禁擦写** |
| `mtd2` | `parameter tags` | `0x00500000` | `4 MiB` | **只读，严禁擦写**（出厂 MAC / SN / LOID 与 BOSA 光校准） |
| `mtd3` | `wlan` | `0x00900000` | `4 MiB` | **只读，严禁擦写** |
| `mtd4` | `usercfg` | `0x00d00000` | `8 MiB` | **只读，严禁擦写**（备份校准及原厂用户配置） |
| `mtd5` | `dbus` | `0x01500000` | `2 MiB` | **只读，严禁擦写** |
| `mtd6` | `kernel` | `0x01700000` | `16 MiB` | 可写，裸 FIT 内核（`config-1`） |
| `mtd7` | `ubi` | `0x02700000` | `216 MiB` | 可写，合并原厂 kernel1 尾部 + kernel2 + framework + framework1 + plugin_data |
| `mtd8` | `bbt_reserved` | `0x0ff00000` | `1 MiB` | **只读，严禁擦写**（SPI-NAND 坏块表保留区） |

> 切勿套用 F7005MV3 的 `0x00700000` 分区偏移；F7005TV3 的 `parameter tags` 是 4 MiB。严禁刷写 `mtd0`（`u-boot`，133s 安全启动会验签）。

## 刷后 U-Boot 环境变量（实测）

```text
mtdparts=mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),4m@0x500000(parameter tags),4m@0x900000(wlan),8m@0xd00000(usercfg),2m@0x1500000(dbus),16m@0x1700000(kernel),216m@0x2700000(ubi),1m@0xff00000(bbt_reserved)
bootcmd=mtd read kernel 0x88000000; bootm 0x88000000#config-1
```

## 当前系统状态（2026-12-25 核对）

- 系统：ImmortalWrt `25.12-SNAPSHOT`，`r0-9aaf1b6`，target `zte/zx279133`，arch `aarch64_cortex-a53`
- 内核：`Linux 7.3.7 #0 SMP PREEMPT Tue Dec 8 13:53:41 2026 aarch64`
- 启动参数：`console=ttyAMA0,115200 root=/dev/ubiblock0_0 ubi.block=0,rootfs`
- 包管理：apk-tools 3.0.5
- 挂载：`/dev/root` 为只读 squashfs，`/dev/ubi0_1` 为可写 ubifs；`/overlay` 179 MiB，首次刷完可用约 174.2 MiB
- 管理地址：`http://192.168.1.1/`（root 空密码）
- 内核组播路由：`CONFIG_IP_MROUTE`、`CONFIG_IPV6_MROUTE`、`CONFIG_BRIDGE_IGMP_SNOOPING` 均已开启
- 扩展插件：见 `docs/plugins.md`
