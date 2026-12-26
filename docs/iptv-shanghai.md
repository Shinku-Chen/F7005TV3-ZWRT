# F7005TV3 上海电信 A+B 双平面 IPTV 配置

本文说明如何在本仓库构建的 ZWRT 固件上用 `luci-app-zte-iptv` 插件接入上海电信 A/B 双平面机顶盒（单根网线，A 面主 LAN + B 面 VLAN 85 专网）。

## 当前补丁状态

- 本仓库在 `scripts/prepare.sh` 中，对 `build.yml` 固定的 ZWRT 提交（`d8a351989e376e74d902a79430b51c3d828ba9c9`）应用 `patches/zte-iptv-a-b-hybrid.patch`，为 `luci-app-zte-iptv` 增加 `ipoe_bridge_hybrid`（A+B 混合口桥接）模式。
- 上游 PR：[fxfall/ZWRT#618](https://github.com/fxfall/ZWRT/pull/618)（尚未合并；合并后可移除该 patch）。
- 补丁包含：A+B 混合口拓扑、A 面 DHCP Option 125 自动注入/回滚、NPU L2 桥接卸载所需的组播口非学习标记、hotplug/init 自动恢复、LuCI 预设与状态显示。

## 适用拓扑

| 平面 | 承载 | 地址/认证 | LAN 口封装 |
| :--- | :--- | :--- | :--- |
| A 面（主 LAN） | `br-lan` 的 VLAN 1 | 主 LAN DHCP（`192.168.1.x`）+ DHCP Option 125 | 未标记（untagged） |
| B 面（专网） | `pon.85` 单播 + `pon.51` 组播 → `br-lan` 的 VLAN 85 域 | 运营商 B 面 DHCP（如 `30.150.x.x`） | VLAN 85 tagged |

选中的物理 LAN 口（上海电信预设为 `lan2`）**保留在 `br-lan`**；`pon.51` 标记为非学习（`learning off flood off`），使 ZX279133 NPU L2 桥接卸载接受同 VLAN 的双 PON 口（`slot mode=pon ... pon=pon.85 mcast=pon.51`），避免 `reject multi_pon_ports` 退回 CPU 软桥。

## 页面配置步骤

1. 打开 LuCI：**网络 → IPTV 专网 → 专网桥连**。
2. 「专网接入拓扑模式」选择 **A+B 混合口桥接**（`ipoe_bridge_hybrid`）。
3. 点击「**一键填入上海电信 A+B 预设**」，或手工确认：

   | 配置项 | UCI 键（`zte_iptv.main`） | 预设值 |
   | :--- | :--- | :--- |
   | 模式 | `mode` | `ipoe_bridge_hybrid` |
   | 上游父接口 | `wan_dev` | `pon` |
   | IPTV 业务 VLAN ID | `vlan_id` | `85` |
   | 独立组播 VLAN ID | `mcast_vlan` | `51` |
   | 绑定物理 LAN 口 | `lan_ports` | `lan2` |
   | 专网认证方式 | `auth_type` | `none` |
   | 二层桥接 IGMP Snooping | `bridge_igmp_snooping` | `0`（混合口固定关闭 br-lan Snooping/Querier） |
   | A 面认证 DHCP Option 125 | `hybrid_opt125` | `125,00:00:00:00:0c:02:06:48:47:57:2d:43:54:0b:02:00:55` |

4. 点击「**应用专网桥连**」。

页面与 `zte-iptv-ctl apply` 会自动：

- 运行时创建 `pon.85` / `pon.51` 并加入 `br-lan`，开启 `vlan_filtering=1`，配置 VLAN 1 untagged 与 VLAN 85 tagged，不写入 UCI `network`。
- 关闭 `multicast_snooping` / `multicast_querier`；把 `pon.51` 设为非学习 `learning off flood off` / `unicast_flood=0`；加载 nft 表 `zte_iptv_hybrid_iso` 隔离 `pon.51` ↔ `pon.85`。
- 把 `hybrid_opt125` 写入 `dhcp.lan.dhcp_option_force`（保留其它条目、去重），保存原列表快照并重载 dnsmasq；禁用/切换模式时恢复快照。
- 通过 `/etc/hotplug.d/iface/96-zte-iptv`、`/etc/hotplug.d/net/96-zte-iptv` 与 `/etc/init.d/zte-iptv`（启动后延迟 5 秒同步）在 reload / 重启 / PON VLAN 设备事件后恢复运行时状态（包括把 `40-zte-mcast` 重开的 `multicast_snooping` 关回 0）。

## 迁移注意

- 不要再部署旧的自定义脚本：`/usr/sbin/iptv-hybrid-setup`、`/etc/hotplug.d/iface/99-iptv-hybrid`、`/etc/iptv-hybrid-iso.nft`、`firewall.iptv_hybrid_iso` include 与旧 nft 表 `iptv_hybrid_iso`。
- 不要手工把 `vlan_filtering=1` 或 `bridge-vlan` 写进 `/etc/config/network`（会带来管理口失联风险）；插件只做运行时配置。
- 不要与旧的 `ipoe_bridge` 纯 B 面模式混用：`ipoe_bridge` 会把 LAN 口抽到 `br-iptv`，A 面必断。

## 验证要点

```sh
# 1. 桥与 VLAN
bridge link show
bridge vlan show
# lan2: VLAN 1 PVID untagged + VLAN 85 tagged
# pon.85 / pon.51: VLAN 85 PVID untagged
cat /sys/class/net/br-lan/bridge/vlan_filtering     # 1
cat /sys/class/net/br-lan/bridge/multicast_snooping # 0
cat /sys/class/net/br-lan/bridge/multicast_querier  # 0
nft list table bridge zte_iptv_hybrid_iso

# 2. NPU L2 桥接卸载（关键）
cat /sys/kernel/debug/zx279133-l2br
# 正常：active_count=2 pon_active_count=1
# slot[0] mode=pon l3=0 br=br-lan pon=pon.85 mcast=pon.51 ports=lan2:t(85) vf=1 br_vid=85 uni=85 wire=85 mc_vid=51 lan_vid=85
# 异常：reject ... reason=multi_pon_ports（说明 pon.51 未 learning off/flood off，VLAN85 退回 CPU 软桥）

# 3. A 面 Option 125 与租约
uci show dhcp.lan | grep dhcp_option_force
grep -n '125,' /var/etc/dnsmasq.conf.* | head
cat /tmp/dhcp.leases       # 机顶盒获得 192.168.1.x

# 4. B 面 VLAN85 / IGMP 抓包（示例）
tcpdump -i lan2 -nn -e -c 3 vlan 85
tcpdump -i pon.51 -nn -e igmp
bridge fdb show | grep <机顶盒MAC>   # 同 MAC 同时出现在 lan2 的 vlan 1 与 vlan 85

# 5. 插件状态
/usr/sbin/zte-iptv-ctl status
ubus call luci.zte-iptv status
```

预期业务侧结果：

- A 面：机顶盒获得 `192.168.1.x` 地址（如 `192.168.1.210`），dnsmasq 配置含 `dhcp-option-force=lan,125,...`。
- B 面：机顶盒获得 `30.150.x.x` 地址；`lan2` 抓到 VLAN 85 tagged 的组播（`233.18.x.x`）与单播（`30.150.x.x`）；IGMP v2 查询/上报在 `pon.51` / `pon.85` / `lan2` 路径正常。

## 实测状态与排障

已在 **ZTE F7005TV3（HW V3.1，上海电信 EPON + 上海电信 A+B 双平面机顶盒）** 上按本补丁移除旧自定义脚本后实测（插件 `mode=ipoe_bridge_hybrid`）：

- **已实测**：插件配置应用、`br-lan` / `pon.85` / `pon.51` / VLAN 表、nft 隔离、A 面租约（`192.168.1.210`）与 Option 125 生效/回滚、B 面 VLAN 85 tagged 单播/组播抓包、IGMP 查询→上报、NPU L2 卸载槽位（`slot mode=pon ... pon=pon.85 mcast=pon.51`，`active_count=2 / pon_active_count=1`）、禁用/重新启用、`ubus call network reload` 与模拟 hotplug/init 顺序后的自动恢复。
- **问题记录与修复**：初版混合口 runtime 未把 `pon.51` 标记非学习，NPU 以 `reject multi_pon_ports` 拒绝 VLAN 85，退化为 CPU 软桥，出现点播/回看失败与直播一段时间后停止；补丁已加入 `learning off flood off` / `unicast_flood=0` 并验证 L2BR PON 槽位激活。
- **真机播放确认（2026-12-26，用户复测）**：修复 NPU L2 卸载后，机顶盒**点播、回看与连续直播均正常**；测试环境为 F7005TV3 HW V3.1 + 上海电信 A+B 双平面机顶盒，插件 `mode=ipoe_bridge_hybrid`、Option 125 生效、NPU L2 卸载槽位 active。
- **未验证项**：其它 OLT/地区参数、多机顶盒共享同一混合口等场景尚未验证。

| 现象 | 处理 |
| :--- | :--- |
| A 平面认证 DHCP 不成功 | 确认模式是 `ipoe_bridge_hybrid`（不是 `ipoe_bridge`）；`lan2` 仍在 `br-lan`；`dhcp.lan.dhcp_option_force` 含 125 且 dnsmasq 已重载 |
| 点播/回看不稳定或直播一段时间停止 | 查看 `/sys/kernel/debug/zx279133-l2br`，若为 `reject ... br_vid=85 ... multi_pon_ports`，重新 `zte-iptv-ctl apply`（或 `hybrid-sync`）让 `pon.51` 恢复 `learning off flood off`；检查 `multicast_snooping=0`。该根因已修复，修复后点播、回看与连续直播实测正常 |
| 组播卡顿/重复 | 确认 `multicast_snooping=0`、`multicast_querier=0`；`40-zte-mcast` 会重开 snooping，插件 hotplug/init 延迟同步会关回；`logread` 可查 |
| 管理口失联 | 确认未把 `vlan_filtering=1`/bridge-vlan 持久化进 UCI `network`；插件仅运行时配置 |

> 请勿在公开 Issue/PR 中提交 LOID、PPPoE 账号密码、SN、MAC 或设备备份。

