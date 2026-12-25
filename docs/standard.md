# F7005TV3 标准版

适用于已运行 ZWRT、使用 16 MiB kernel 和 216 MiB 共享 UBI 的电信版 F7005TV3。仅生成原生 SquashFS sysupgrade 包，保留固件元数据。首次从原厂迁移和救援需要单独的内存版镜像，不能把本升级包写入原厂 B 槽。

## 构建

在 GitHub Actions 中手动运行 Build ZWRT F7005TV3 firmware。默认锁定已核对的 ZWRT 提交，升级上游时可指定其他提交、标签或分支。先用 `check_only` 验证依赖选择，取消勾选后执行完整编译。两种模式都会记录源码版本、插件清单和配置差异。只有完整编译通过检查才会上传升级包、manifest、metadata.json 和 SHA256SUMS.txt。不会自动发布 Release。

- `configs/base.config` 选择机型、APK、SquashFS 和简体中文。
- `configs/plugins.conf` 选择通用软件，`configs/plugins-zte_f7005tv3.conf` 保留光猫驱动、PON、IPTV、SQM 和审计。每行一个必选包名。临时增选可用 `extra_packages`。
- `configs/packages.extra.conf` 按仓库、提交、包目录锁定第三方源码。更新前检查包版本、许可证及依赖。构建脚本将其复制到 ZWRT 的 `package/shinku/`，避免生成无效的 iStore 系统软件源。
- 在干净的 ZWRT 源码根目录运行 `bash /path/to/F7005TV3-ZWRT/scripts/prepare.sh` 可以复现配置阶段。脚本会修改该源码树，仅用于一次性构建目录。

首次使用标准版会切换到 MaoFan，保留 Bootstrap 备用。后续保留配置升级会沿用 LuCI 中记录的主题选择。不会写入个人网络、PON 认证、桥接、DHCP 或网关规则。指定网关通过本机 dnsmasq 分发 DHCPv4 选项，纯桥接时应在实际的 DHCP 服务器上配置。iStore 随镜像安装，在线目录和软件下载仍要求光猫本机能联网。

## 升级前检查

构建保留 ZWRT 的启动参数并为正式内核显式追加已知布局的 UBI 根设备参数。上游内核配置或分区变化时需重新审核。脚本检查固件内的 FIT、设备树、启动参数、SquashFS、机型元数据及必选包。通过这些检查不代表已通过真机启动和业务测试。

1. 单独备份 LuCI 配置及应用数据，检查 `sysupgrade -l` 中的 PON、网络、IPTV、网关和主题配置。备份留在本地。
2. 核对下载包校验和、机型和分区。只将 `*-zte_f7005tv3-squashfs-sysupgrade.bin` 用于 LuCI 升级，检查不通过时停止，不强刷。不要再用旧版二进制修补脚本重打包。
3. 同布局且兼容时勾选保留配置。首次验证要准备 TTL 恢复条件。升级后确认 /rom、/overlay、PON、桥接、IPTV 和 LuCI 插件。后来单独安装的应用需另行恢复，避免跨版本覆盖整个旧可写层。

## 来源

- [ZWRT](https://github.com/fxfall/ZWRT) 提供板级配置、内核和 ZTE 插件。
- [ZWRT-AutoBuild](https://github.com/XL89757/ZWRT-AutoBuild) 提供清单与构建校验思路，[MaoWrt](https://github.com/huladabang/MaoWrt) 提供应用组合和主题设置参考。
- [MaoFan](https://github.com/huladabang/luci-theme-maofan)、[指定网关](https://github.com/huladabang/luci-app-device-gateway)、[iStore](https://github.com/istoreos/istore) 按各自上游源码构建。
