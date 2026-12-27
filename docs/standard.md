# F7005TV3 标准版与增强版

适用于已运行 ZWRT、使用 16 MiB kernel 和 216 MiB 共享 UBI 的电信版 F7005TV3。仅生成原生 SquashFS sysupgrade 包，保留固件元数据。首次从原厂迁移和救援需要单独的内存版镜像，不能把本升级包写入原厂 B 槽。

## 版本选择

- `standard` 默认选择 41 个必选包（含可选扩展包 `zte-iptv-epg-shanghai`，为上海电信 EPG 播放列表与 4022 网页播放器提供支持；核心 `zte-iptv-msd` 保持 GPL-2.0-only，扩展包声明 Apache-2.0 与 ucode/curl/openssl-util/ip-full/ip-bridge/kmod-macvlan 等运行时依赖）。完整依赖由 ZWRT 解析。
- `full` 在此基础上增加 `configs/plugins-full.conf` 中的 4 个包（OpenClash 与网络诊断工具，使用上游 feeds）。Full 不再打包 XUPnPD / `luci-app-xupnpd` 与 UDPXY / `luci-app-udpxy`；组播转 HTTP 使用 Standard 已预装的 `zte-iptv-msd`（单播转换）。Full 关闭 Ruby YJIT，避免额外 Rust 构建依赖。夸克 WebDAV 不再预装，可在设备上的 iStore 按需安装。
- `both` 并行构建两版。按 artifact 名称中的版本区分，解压到不同目录，内部固件文件名相同。名称中含 `config` 的产物不含固件。

`scripts/mihomo.sh` 固定 OpenClash 的 core 提交与 ARM64 压缩包 SHA-256，检查 ELF 架构后内置到 `/etc/openclash/core/clash_meta`。完整构建还会从成品 SquashFS 中提取该文件复核哈希。升级内核文件时同步核对上游版本和摘要。未预置订阅或账户凭证，网络服务需按实际拓扑配置。纯桥接下部分功能需要额外的管理网络出口。

## 构建

在 GitHub Actions 中手动运行 Build ZWRT F7005TV3 firmware（仅支持 `workflow_dispatch`，不会随 push 或定时自动构建；等上游 ZWRT 更新后再手动触发）。默认锁定已核对的 ZWRT 提交，升级上游时可指定其他提交、标签或分支。先用 `check_only` 验证依赖选择，取消勾选后执行完整编译。两种模式都会记录源码版本、插件清单和配置差异。只有完整编译通过检查才会上传升级包、manifest、metadata.json 和 SHA256SUMS.txt。不会自动发布 Release。

- `configs/base.config` 选择机型、APK、SquashFS 和简体中文。
- `configs/plugins.conf` 选择通用软件，`configs/plugins-zte_f7005tv3.conf` 保留光猫驱动、PON、IPTV（含 `luci-app-zte-iptv`、`zte-iptv-msd`、`zte-iptv-epg-shanghai`、`zte-iptv-omcproxy`）、SQM 和审计。每行一个必选包名。临时增选可用 `extra_packages`。IPTV 播放列表/网页播放器全部在插件页面配置；设置 `zte_msd.main.token` 后 4022 所有路径统一需要 `?token=...`，默认 token 为空。
- `configs/packages.extra.conf` 按仓库、引用、包目录引入第三方源码；默认 `HEAD` 跟随各仓库默认分支最新提交，也可填入 40 位 commit 固定版本。更新前检查包版本、许可证及依赖。构建脚本将其复制到 ZWRT 的 `package/shinku/`，避免生成无效的 iStore 系统软件源。
- 在干净的 ZWRT 源码根目录运行 `bash /path/to/F7005TV3-ZWRT/scripts/prepare.sh` 可以复现标准版配置阶段，增强版在该命令前加 `EDITION=full`。脚本会修改该源码树，仅用于一次性构建目录。

两版首次初始化默认使用 MaoFan，也可切换至 Argon、Design 或 Bootstrap。Argon 仅注册主题并迁移自身配置。后续保留配置升级时，若已保留 luci.main.shinku_initialized 标记，会沿用原来的主题选择。

Full 固件首次初始化时，若存在 `/etc/config/openclash`，会通过 UCI 将 `openclash.config.log_level` 设为 `warning`（OpenClash 中 `0` 表示沿用 YAML 配置，因此不写 `0`）；Standard 未安装 OpenClash 时自动跳过。保留配置升级且已带 `luci.main.shinku_initialized` 标记时，沿用用户已选择的 OpenClash 日志等级。

两版都内置 UPnP 管理页，默认关闭服务，保留已有配置时沿用原设置。网卡诊断使用与上游 ZWRT 一致的 `ethtool`，不预装 `ethtool-full`；不要在 `extra_packages` 中指定 `ethtool-full`。

固件不会写入个人网络、PON 认证、桥接、DHCP 或网关规则。指定网关通过本机 dnsmasq 分发 DHCPv4 选项，纯桥接时应在实际的 DHCP 服务器上配置。iStore 随镜像安装，在线目录和软件下载仍要求光猫本机能联网。

## 升级前检查

两版保留上游 `CONFIG_CMDLINE`，不注入 `root=` 或 `ubi.block=`。F7005TV3 设备树声明 `linux,ubi`，正式镜像无 initrd，[265 补丁](https://github.com/fxfall/ZWRT/blob/next/target/linux/zte/patches-7.3/265-mtd-ubi-auto-rootfs-ubiblock.patch) 会尝试为非 UBIFS 的 `rootfs` 卷创建 ubiblock，在尚未选择根设备时设置 ROOT_DEV。

配置阶段锁定补丁摘要并检查内建 UBI、UBI Block 和 SquashFS 支持。打包后核对 FIT 中的上游命令行和补丁特征。补丁变化会中止构建，不自动回退到手写参数。上游内核配置或分区变化时需重新审核。脚本检查固件内的 FIT、设备树、启动参数、SquashFS、机型元数据及必选包。通过这些检查不代表已通过真机启动和业务测试。

1. 单独备份 LuCI 配置及应用数据，检查 `sysupgrade -l` 中的 PON、网络、IPTV、网关和主题配置。备份留在本地。
2. 核对下载包校验和、机型和分区。只将 `*-zte_f7005tv3-squashfs-sysupgrade.bin` 用于 LuCI 升级，检查不通过时停止，不强刷。不要再用旧版二进制修补脚本重打包。
3. 同布局且兼容时勾选保留配置。首次验证要准备 TTL 恢复条件。升级后确认 /rom、/overlay、PON、桥接、IPTV 和 LuCI 插件。后来单独安装的应用需另行恢复，避免跨版本覆盖整个旧可写层。

## 来源

- [ZWRT](https://github.com/fxfall/ZWRT) 提供板级配置、内核和 ZTE 插件。
- [ZWRT-AutoBuild](https://github.com/XL89757/ZWRT-AutoBuild) 提供清单与构建校验思路，[MaoWrt](https://github.com/huladabang/MaoWrt) 提供应用组合和主题设置参考。
- [MaoFan](https://github.com/huladabang/luci-theme-maofan)、[指定网关](https://github.com/huladabang/luci-app-device-gateway)、[iStore](https://github.com/istoreos/istore) 按各自上游源码构建。
- Full 使用 [OpenClash ARM64 核心](https://github.com/vernesong/OpenClash/tree/cd9d3c8d8f310c05481ffcf52750390025418c5d/master/meta)。
