# ZTE ZXHN F7005TV3 不拆机刷机记录（修改版固件）

本文记录 2026-12-09 在 `ZXHN F7005TV3`（电信版 `vid=4`、HW V3.1）上实际走过的 telnet + 修改版固件刷机流程，作为 `docs/flashing.md` 中 TTL 拆机方案的替代路线。

> [!CAUTION]
> **本文使用的三个固件都不是 ZWRT 官方产物。** 它们是针对 F7005TV3 当前引导方式在原版固件上修改得到的辅助镜像，只在单台测试机上验证过，且操作会改写 `kernel`、`ubi` 和 U-Boot 环境变量。开始前必须完成整片闪存与 `env0.bin` 备份，并具备随时改走 TTL 救砖的条件。
>
> 严禁刷写 `mtd0`（`u-boot` 本体）；错误的 U-Boot、分区偏移或环境变量都会导致设备需要拆机恢复。

## 文件说明

| 文件 | 来源 / 改动 | 用途 |
| --- | --- | --- |
| `initramfs2_16m.bin` | 由官方 `initramfs.itb` 用 `fw_tool.py init` 生成。修改 `fdt-1` 中的只读标记：移除 `u-boot`、`others`、`parameter tags`、`wlan`、`usercfg`、`dbus` 的 `read-only`，保留 `bbt_reserved` 只读；补齐到 16 MiB。 | 写入原厂空闲的 `kernel2`（偏移 `0x4700000`）作为临时内存系统，之后在内存系统中完成正式刷写。 |
| `kernel_patched.fit` | 从官方 `sysupgrade.bin` 内取出 `kernel`，将内核内置 cmdline `earlycon console=ttyAMA0,115200n8 rootfstype=squashfs ro rootwait` 替换为 `console=ttyAMA0,115200 root=/dev/ubiblock0_0 ubi.block=0,rootfs`，重算 FIT 校验值。 | 作为 `sysupgrade_patched.bin` 中使用的持久化内核。 |
| `sysupgrade_patched.bin` | 官方 `sysupgrade.bin` 重新打包，只替换其中的 `sysupgrade-zte_f7005tv3/kernel`，`root` 与 `CONTROL` 保持原样。 | 在内存系统中执行 `sysupgrade -n`，写入新的 `kernel` 与 UBI 根文件系统。 |

校验值：

| 文件 | 大小 | SHA-256 | MD5（与刷机过程日志对照） |
| --- | ---: | --- | --- |
| `initramfs2_16m.bin` | 16,777,216 | `1af827a24fdb0b868455bcd82d4f1ac84f0f76c1d15eec7b2590a56e40bbf7ae` | `8a9790f209935364f65d6d3413f44d46` |
| `kernel_patched.fit` | 7,484,996 | `6181b97ba25c7278d93414e8c78cd012193d0dcbdaaf866300c2bc15f87ebb45` | `3b2c34f51e62f9d8c17f87a4554bad80` |
| `sysupgrade_patched.bin` | 15,984,640 | `39a926375039a343b5d86efae3949f5251ec57cf8f258835ae53df585dd5dfc7` | `009b3561f615ed95cae6b084342224ba` |

官方原版固件仍从 `firmware-zwrt-20261209` Release 获取；上述三个修改版文件位于单独的预发布 `firmware-patched-20261209`，不要混用。

### 不在仓库中的文件

- 原厂整片闪存备份 `mtd0.bin` / `mtd0_b.bin`：含 SN、MAC、LOID、光校准等唯一信息，由机主自行本地保存。
- `env0.bin`、`env_stage1.bin`、`env_stage2.bin`：U-Boot 环境含本机 MAC，**不要套用别人的 env 二进制**。请从自己的 `env0.bin` 用下方命令重新生成。
- `zteOnu.exe`：第三方工具，仓库不重新分发；可使用仓库内 `scripts/zte_telnet.py` 连接原厂 telnet。

## 一、生成修改版固件与启动环境

在电脑上准备好官方原版 `initramfs.itb`、`sysupgrade.bin` 和本机备份出的 `env0.bin`，进入 `scripts/` 目录执行（命令中的路径按实际文件名调整）：

```bash
python fw_tool.py init immortalwrt-zte-zx279133-zte_f7005tv3-initramfs.itb initramfs2_16m.bin
python fw_tool.py kernel immortalwrt-zte-zx279133-zte_f7005tv3-squashfs-sysupgrade.bin kernel_patched.fit
python fw_tool.py repack immortalwrt-zte-zx279133-zte_f7005tv3-squashfs-sysupgrade.bin kernel_patched.fit sysupgrade_patched.bin

python fw_tool.py env env0.bin "nand read 0x88000000 0x4700000 0x1000000; bootm 0x88000000#config-1; zxboot" env_stage1.bin
python fw_tool.py env env0.bin "nand read 0x88000000 0x1700000 0x1000000; bootm 0x88000000#config-1; zxboot" env_stage2.bin
```

`env_stage1.bin` 让 U-Boot 临时从原厂 `kernel2`（`0x4700000`）启动 16 MiB 内存版；`env_stage2.bin` 在正式刷写后让 U-Boot 从新的 16 MiB `kernel`（`0x1700000`）启动。两者都保留了原 `env0.bin` 中除 `bootcmd` 外的内容，并重新计算了 CRC。

生成后核对：

- `initramfs2_16m.bin`、`kernel_patched.fit`、`sysupgrade_patched.bin` 的 SHA-256 应与上表一致。
- `env_stage1.bin` / `env_stage2.bin` 的 MD5 会随自己机器的 `ethaddr` 等字段变化；必须确认文件大小均为 131,072 字节、CRC 正确，且与自己备份的 `env0.bin` 一一对应。

> [!WARNING]
> 本仓库 Actions 构建出的原始 `sysupgrade.bin` 仍使用原版内核 cmdline。在这台机器按本文改写引导方式后，后续刷入原始 `sysupgrade.bin` 前也需要先执行 `fw_tool.py kernel` 与 `repack`；除非上游构建已经包含同等改动并重新验证。

## 二、原厂系统准备与备份

1. 电脑有线网口设为 `192.168.1.100/24`，光猫其余网口不要接上游路由。Windows 下可运行：
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\flash-prep.ps1
   ```
2. 在放有固件和 `env0.bin` 的目录启动 HTTP 服务（端口 `9009`，同时支持下载和光猫 `curl -T` 上传）：
   ```bash
   python scripts/fw_tool.py serve 9009 .
   ```
3. 在原厂 telnet 中核对分区表（原厂系统与内存系统的 MTD 编号不同）：
   ```bash
   cat /proc/mtd
   ```
   原厂布局应包含：`mtd0` 为 `whole flash`（256 MiB），`mtd1` 为 `u-boot`（3 MiB），`mtd3` 为 `parameter tags`（4 MiB），`mtd9` 为 `kernel1`（48 MiB），`mtd10` 为 `kernel2`（48 MiB）。
4. 备份整片闪存和 U-Boot 环境（示例）：
   ```bash
   curl -T /dev/mtd0 http://192.168.1.100:9009/mtd0.bin
   nand kread /dev/mtd1 0x280000 0x20000 /upgtempfile/env0.bin
   curl -T /upgtempfile/env0.bin http://192.168.1.100:9009/env0.bin
   md5sum /upgtempfile/env0.bin
   ```
   在电脑端核对备份大小与哈希后再继续。下面的命令可通过 `zte_telnet.py` 发送，也可手动在 telnet 中输入：
   ```bash
   python scripts/zte_telnet.py --timeout=180 "nand kread /dev/mtd1 0x280000 0x20000 /upgtempfile/env0.bin"
   ```

## 三、第一阶段：临时内存系统

以下 MTD 编号对应**原厂系统**。每一步都核对回读哈希；任何一步不匹配都停止，不要重启。

1. 打开原厂 NAND 调试写入开关，并把 16 MiB 内存版下载到 `/upgtempfile/`：
   ```bash
   touch /userconfig/nanddebug
   echo 2 > /proc/zteinfo/factory/factorymode
   cat /proc/zteinfo/factory/factorymode
   curl -o /upgtempfile/initramfs2_16m.bin http://192.168.1.100:9009/initramfs2_16m.bin
   md5sum /upgtempfile/initramfs2_16m.bin
   ```
   期望 MD5：`8a9790f209935364f65d6d3413f44d46`。
2. 擦写原厂 `mtd10`（`kernel2`，48 MiB 分区）的前 16 MiB，并回读核对：
   ```bash
   nand kerase /dev/mtd10 0x0 0x1000000
   nand kwrite /dev/mtd10 0x0 0x1000000 /upgtempfile/initramfs2_16m.bin
   nand kread /dev/mtd10 0x0 0x1000000 /tmp/chk.bin
   md5sum /tmp/chk.bin
   ```
3. 上传自己生成的 `env_stage1.bin`，写入原厂 `mtd1`（`u-boot`）内偏移 `0x280000` 的环境变量区，并回读核对（哈希应与自己的文件一致）：
   ```bash
   curl -o /upgtempfile/env_stage1.bin http://192.168.1.100:9009/env_stage1.bin
   md5sum /upgtempfile/env_stage1.bin
   nand kerase /dev/mtd1 0x280000 0x20000
   nand kwrite /dev/mtd1 0x280000 0x20000 /upgtempfile/env_stage1.bin
   nand kread /dev/mtd1 0x280000 0x20000 /tmp/envchk.bin
   md5sum /tmp/envchk.bin
   sync
   reboot
   ```
4. 重启后应进入修改版 initramfs（默认 `192.168.1.1`，SSH `root` 无密码）。核对新分区表：
   ```bash
   cat /proc/mtd
   ```
   此时应看到 `mtd0` 为 `u-boot`（3 MiB）、`mtd2` 为 `parameter tags`（4 MiB）、`mtd6` 为 `kernel`（16 MiB）、`mtd7` 为 `ubi`（216 MiB）、`mtd8` 为 `bbt_reserved`（1 MiB）。

## 四、第二阶段：写入持久化固件

以下命令在**修改版 initramfs** 中执行。此时 U-Boot 已变为 `/dev/mtd0`，不要把编号和原厂系统混用。

1. 写入自己生成的 `env_stage2.bin`，把启动目标改为 `0x1700000`：
   ```bash
   wget -O /tmp/env_stage2.bin http://192.168.1.100:9009/env_stage2.bin
   md5sum /tmp/env_stage2.bin
   flash_erase /dev/mtd0 0x280000 1
   dd if=/tmp/env_stage2.bin of=/dev/mtd0 bs=131072 seek=20 conv=notrunc
   dd if=/dev/mtd0 bs=131072 skip=20 count=1 2>/dev/null | md5sum
   ```
   回读 MD5 必须与 `/tmp/env_stage2.bin` 相同（`seek=20` 即偏移 `20 × 128 KiB = 0x280000`）。
2. 格式化新的 UBI 分区并下载修改版 sysupgrade：
   ```bash
   ubidetach -m 7 2>/dev/null || true
   ubiformat /dev/mtd7 -y
   wget -O /tmp/sysupgrade_patched.bin http://192.168.1.100:9009/sysupgrade_patched.bin
   md5sum /tmp/sysupgrade_patched.bin
   ```
   期望 MD5：`009b3561f615ed95cae6b084342224ba`。
3. 执行刷写：
   ```bash
   sysupgrade -n /tmp/sysupgrade_patched.bin
   ```
   SSH 连接会中断。刷写日志末尾出现 `ubus call system sysupgrade ... Connection failed` 是正常现象，是因为设备已开始重启。
4. 等待约 30–60 秒，设备从 `0x1700000` 启动新内核并挂载 UBI 根文件系统。重新访问 `http://192.168.1.1` 或 SSH `root@192.168.1.1`；在 LuCI / PON 页面手动核对 LOID 账号和密码，并按需切到 `10gepon_asym` / `CTC`。

## 五、回退

`mtd0~5` 原厂身份、校准和配置区全程未改。需要回退时，按 `docs/flashing.md` 的 TTL 流程恢复原厂 `kernel1`（`0x01700000` 起 48 MiB，由刷后 `mtd6` 的 16 MiB 加 `mtd7` 开始的 32 MiB 拼回）并把 U-Boot 的 `bootcmd` 改回 `zxboot`。在恢复 `env0.bin` 前先确认它确实是自己设备的原厂环境备份。
