# F7005TV3 上海电信 A+B 双平面 IPTV 配置

本文说明如何在本仓库构建的 ZWRT 固件上用 `luci-app-zte-iptv` 插件接入上海电信 A/B 双平面机顶盒（单根网线，A 面主 LAN + B 面 VLAN 85 专网）。

## 当前补丁状态

- 本仓库在 `scripts/prepare.sh` 中，对 `build.yml` 固定的 ZWRT 提交（`d8a351989e376e74d902a79430b51c3d828ba9c9`）应用 `patches/zte-iptv-a-b-hybrid.patch`，为 `luci-app-zte-iptv` 增加 `ipoe_bridge_hybrid`（A+B 混合口桥接）模式，并把上海电信 EPG 播放列表与 4022 网页播放器拆分为可选扩展包 `zte-iptv-epg-shanghai`（Apache-2.0）；核心包 `zte-iptv-msd` 保持 GPL-2.0-only。Standard 与 Full 的 `configs/plugins-zte_f7005tv3.conf` 均已选中该扩展包。
- 上游状态：A+B 混合口 + 仅直播 MSD 已通过 [fxfall/ZWRT#618](https://github.com/fxfall/ZWRT/pull/618) 合入上游 `next`（提交 `ee027bb`）；上海电信 EPG 播放列表/网页播放器见 [fxfall/ZWRT#621](https://github.com/fxfall/ZWRT/pull/621)（已按评审意见完成拆包、运行时依赖、token 鉴权、动态父桥与清理等整改并 rebase，尚未合并）。由于本仓库构建仍固定 `d8a3519`，`patches/zte-iptv-a-b-hybrid.patch` 继续携带全部修改；升级固定 ref 后可逐步移除已合入部分。
- 补丁包含：A+B 混合口拓扑、A 面 DHCP Option 125 自动注入/回滚、NPU L2 桥接卸载所需的组播口非学习标记、hotplug/init 自动恢复、仅直播 MSD（`br-lan.85` 自动创建）、上海电信 EPG 播放列表拉取与 4022 M3U 入口/网页播放器、LuCI 预设与状态显示、扩展包拆包与 4022 token 透传。版本：`luci-app-zte-iptv` 2.0.0-r24、`zte-iptv-msd` 1.0.0-r11、`zte-iptv-epg-shanghai` 1.0.0-r1。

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
- 仅当 `zte_msd.main.enabled=1` 时，为电脑观看直播自动添加 `bridge vlan add dev br-lan vid <vlan_id> tagged self` 并创建 `br-lan.<vlan_id>`（默认 `10.254.254.2/30`）；禁用 MSD / IPTV / 切换模式时自动清理。

## 迁移注意

- 不要再部署旧的自定义脚本：`/usr/sbin/iptv-hybrid-setup`、`/etc/hotplug.d/iface/99-iptv-hybrid`、`/etc/iptv-hybrid-iso.nft`、`firewall.iptv_hybrid_iso` include 与旧 nft 表 `iptv_hybrid_iso`。
- 不要手工把 `vlan_filtering=1` 或 `bridge-vlan` 写进 `/etc/config/network`（会带来管理口失联风险）；插件只做运行时配置。
- 不要与旧的 `ipoe_bridge` 纯 B 面模式混用：`ipoe_bridge` 会把 LAN 口抽到 `br-iptv`，A 面必断。

## 在电脑上看直播：仅直播单播转换（MSD）

A+B 混合口启用后，可由 `zte-iptv-msd` 加入直播组播并通过 HTTP 给电脑播放（仅直播；FCC 秒切台与 RTSP 回看不启用）。

### 页面配置（一键仅直播预设）

进入 **IPTV 专网 → 单播转换**，点击「**一键填入仅直播预设**」，或手工设置并点击「启用并应用单播转换」：

| 配置项 | UCI 键（`zte_msd.main`） | 值 |
| :--- | :--- | :--- |
| 启用 | `enabled` | `1` |
| 端口 | `port` | `4022` |
| 监听范围 | `bind_scope` | `all` |
| 组播入站接口 | `mcast_iface` | `auto`（A+B 混合口下自动解析为 `br-lan.85`） |
| IGMP 上行接口 | `igmp_iface` | `auto`（跟随 `br-lan.85`） |
| IGMP 版本 | `igmp_version` | `2` |
| 单播接口 | `ucast_iface` | `auto` |
| 缓冲预设 | `profile` | `4k_stable` |
| FCC 快速切台 | `enable_fcc` | `0`（关闭） |
| RTSP 回看代理 | `enable_rtsp` | `0`（关闭） |

插件会自动执行 `bridge vlan add dev br-lan vid 85 tagged self`、创建 `br-lan.85`（`10.254.254.2/30`）、重启 MSD；`mcast_iface=auto` 由本仓库补丁中的 `zte-iptv-msd` init 解析为 `br-lan.85`（1.0.0-r11）。无需手工建 VLAN 接口。

### 播放 URL 与验证

- 直播 URL 规则：`http://<光猫主LAN IP>:<端口>/rtp/<组播IP>:<端口>`，例如 `http://192.168.1.1:4022/rtp/233.18.204.79:5140`；组播 IP:端口从 `lan2` 抓包或频道列表获得，不要写死到代码。
- M3U：可在「IPTV 专网 → 单播转换 → 播放列表获取」中启用上海电信 EPG 自动获取（见下节），直接打开 `http://192.168.1.1:4022/playlist.m3u`；或在「M3U 转换」中手工粘贴频道列表生成 `/rtp/...` 播放列表。
- 验证命令：

```sh
ip -4 -o addr show dev br-lan.85        # inet 10.254.254.2/30
bridge vlan show dev br-lan             # 85 tagged(self)
cat /var/run/zte-iptv-msd/status.json   # mcast_iface/igmp_iface = br-lan.85
curl -o /tmp/live.ts --max-time 6 http://192.168.1.1:4022/rtp/<组播IP>:<端口>
```

实测：6 秒 `curl` 约 6.7–7.2 MB，38530 个 188 字节 TS 包全部以 `0x47` 同步；PotPlayer 打开同一 URL 正常播放，MSD status 客户端 bytes 持续增长。停止单播转换会删除 `br-lan.85` 与 `br-lan` VLAN 85 self 条目而不影响 A+B 桥接；再次启用、`ubus call network reload` 或 lan hotplug 后自动恢复。仅直播模式未启用/验证 FCC 与 RTSP 回看。

## 上海电信 EPG 自动获取播放列表与 4022 M3U 入口

上海电信 EPG 播放列表拉取器与 4022 网页播放器由可选扩展包 `zte-iptv-epg-shanghai`（Apache-2.0，本仓库补丁版 `1.0.0-r1`）提供，核心包 `zte-iptv-msd`（`1.0.0-r11`，GPL-2.0-only）只保留轻量挂载入口并在检测到扩展文件时暴露相关路由；`luci-app-zte-iptv` 为 `2.0.0-r24`。在插件页面填写本机机顶盒认证参数并启用后，后台定时走完 `4kLogAuth → ottauth → EPG` 认证链，解析频道名与组播地址并生成 M3U；全部配置归属 `zte_msd.main` 与 LuCI 页面，无需 Python 或手工脚本。**仓库、预设与文档不包含真实 UserID / SN / MAC**。

### 页面配置预设

前置：已安装可选扩展包 `zte-iptv-epg-shanghai`（本仓库 Standard/Full 固件默认包含；手动安装用 `apk add zte-iptv-epg-shanghai` 或旧包管理器 `opkg install zte-iptv-epg-shanghai`），已启用 A+B 混合口与仅直播 MSD。未安装扩展包时核心包不暴露 `/playlist.m3u`、`/iptv.m3u`、`/player`、`/mpegts.min.js`，LuCI 也不显示「播放列表获取」页签。进入 **IPTV 专网 → 单播转换 → 播放列表获取**，点击「**一键填入上海电信预设**」或手工设置：

| 配置项 | UCI 键（`zte_msd.main`） | 预设 / 说明 |
| :--- | :--- | :--- |
| 启用播放列表自动获取 | `playlist_enabled` | `1`（默认 `0`） |
| Auth Host | `playlist_auth_host` | `222.68.208.73:7001` |
| 自动刷新间隔（秒） | `playlist_interval` | `900`；`0` 表示仅手动刷新（小于 60 秒按 60 秒处理） |
| 机顶盒 UserID | `playlist_userid` | **必须填写真实 IPTV 业务账号**，不能伪造，否则 ottauth 返回 `2001` 用户不存在；占位示例 `12345678@etv1` |
| 机顶盒序列号 (SN) | `playlist_sn` | **必须非空**；实测只要求非空，可填真实 SN/STBID，也可填随机非空值（建议真实）；占位示例 `12345678901234567890` |
| 机顶盒 MAC | `playlist_mac` | **必须非空且符合 MAC 格式**；实测可填随机合法 MAC，建议真实背标 MAC；占位示例 `AA:BB:CC:DD:EE:FF` |

页面「一键填入上海电信预设」仅填入 Auth Host 与刷新间隔（占位值 `222.68.208.73:7001`、`900`），不含真实凭证。仅内置上海电信 EPG（无数据源选择或自定义 URL 字段）；`ottauth` 认证不要求也不发送机顶盒 B 面 IP，页面与 UCI 中不展示、不保存该字段（旧版遗留键会在 `apply-msd` 时清理）。填写机顶盒真实 UserID（必填）、SN 与 MAC（建议真实，非空即可）后点击「**启用并应用单播转换**」保存并启动后台刷新；「**立即刷新播放列表**」会先保存当前 MSD 表单并立即拉取一次。状态卡片显示最近成功时间、频道数、错误信息、M3U 地址与刷新/下载按钮。

> 不知道 UserID / SN / MAC 如何获取？见第 10 节「通过抓包获取 IPTV UserID / SN / MAC」。

**为什么必须认证（2026-12-26 实测，临时 B 面接口 bp85t）**：无 Cookie 直接请求 EPG `portal.jsp` / `AuthByAjax.jsp` / `epg7getChannelByAjax.jsp` 均返回 `302` 到 `rebuildsessionrequest.jsp`（页面要求机顶盒端 `Authentication.CTCGetConfig("UserToken")` 重建会话，带随机 `JSESSIONID` 同样被拒）；仅完成 `4kLogAuth`（到 `r4kLogAuth` 取得 `encrytoken`）不 `ottauth` 时 Cookie Jar 为空，EPG 仍 `302`；缺 UserID 在 `pre4kLogAuth` 返回故障 `2023`，缺 SN 在 `r4kLogAuth` 返回 `2901`（无 `encrytoken`），缺 MAC 时 `ottauth` 返回 `2006`，伪造 UserID 在 `ottauth` 返回 `2001`。因此必须保留 `4kLogAuth → ottauth` 授权链：UserID 必须真实，SN/MAC 必须非空（实测可随机但建议真实），无法跳过认证直接拉取频道表。

### HTTP 入口与生成机制

- `http://<光猫主 LAN IP>:4022/`（`/index.html`、`/status` 同页）：状态页，显示 M3U 链接与频道按钮；加载成功后清空“正在加载频道列表...”占位文字，仅当 `playlist.m3u` 不存在/加载失败时显示提示；点击频道按钮打开 `/player?url=<流路径>&name=<频道名>`；
- `http://<光猫主 LAN IP>:4022/player`（`/player.html` 同页，由扩展包 `zte-iptv-epg-shanghai 1.0.0-r1` / 核心 `zte-iptv-msd 1.0.0-r11` 提供）：HTML5 网页播放器，使用本机自托管 `/mpegts.min.js`（mpegts.js 1.8.0，Apache-2.0，位于 `/usr/share/zte-iptv-msd/`）＋ MSE 播放 `/rtp/<组播IP>:<端口>` 直播流；包含 `<video controls>`、返回频道列表、频道名/流地址、加载/错误提示、重新连接按钮以及 PotPlayer/VLC 直链与 M3U 链接。仅允许同源 `/rtp/...` 或 `/udp/...`，不依赖公网 CDN；`mpegts.LICENSE` 随扩展包安装；传给 mpegts.js 的 url 为绝对地址（`window.location.origin + streamUrl`，避免 Worker 内 fetch 相对路径报 NetworkError），错误事件以 `JSON.stringify(info)` 显示详情而非 `[object Object]`。开启 token 时，页面动态加载 `/mpegts.min.js?token=...`，并把 token 透传到 M3U/iptv.m3u/状态页链接、直链与播放地址；
- `http://<光猫主 LAN IP>:4022/mpegts.min.js`：自托管 mpegts.js 静态资源（`application/javascript; charset=utf-8`，缓存 1 天），仅扩展包安装时提供；
- `http://<光猫主 LAN IP>:4022/playlist.m3u`（别名 `/iptv.m3u`）：实时读取最新 M3U，返回 `Content-Type: audio/x-mpegurl; charset=utf-8`，可在 PotPlayer / VLC 中直接「打开 URL」或下载；设置 `zte_msd.main.token` 时，响应会为每条 `/rtp/`、`/udp/`、`/fcc/` URL 动态追加当前 `?token=...`，磁盘上的 M3U 不保存 token；
- 每次拉取根据 `network.lan.device`、UCI bridge section（与上游 #634 相同的父桥回退逻辑，如 `br-lan.1` → `br-lan`）与 `zte_iptv.main.vlan_id` 动态解析 `<bridge>.<vlan_id>`，不再硬编码 `br-lan.85`；在解析出的接口（VLAN 85 时为 `br-lan.85`）上临时创建 `bp<vlan_id>`（VLAN 85 时为 `bp85`）macvlan，一次性 DHCP 获取 B 面地址并只加运营商认证/EPG 网段路由（不装默认路由），结束后或 EXIT/INT/TERM 时由 trap 删除；不影响主 WAN、`br-lan.85` 与机顶盒；
- 频道名来自 EPG JSON，与 `ottauth` channelArray 按 PID 零填充匹配（含 4K 名称映射；EPG 未收录频道显示 `频道 <编号>`）；
- 输出 `/var/run/zte-iptv-msd/playlist.m3u` 与 `playlist.status.json`；失败时保留上一份有效 M3U 并记录错误，约 60 秒后重试；`playlist_interval=0` 时 MSD 重启保留旧 M3U 且不自动请求认证。
- 默认未设置 `zte_msd.main.token` 时 4022 对局域网匿名开放；一旦设置 token，所有 4022 路径（`/`、`/status`、`/playlist.m3u`、`/iptv.m3u`、`/player`、`/mpegts.min.js`、`/rtp/...` 等）都必须携带 `?token=<TOKEN>`（或 `r2h-token=`），否则返回 `403`。从 `http://<光猫主 LAN IP>:4022/?token=<TOKEN>` 打开后，状态页/播放器/M3U 自动透传 token；修改 token 后重新下载 M3U，PotPlayer/VLC 直链需附带 `?token=<TOKEN>`。
- 认证 `authenticator` 明文 JSON 直接通过 stdin 管道交给 `openssl enc`，不再写入 `/var/run/zte-iptv-msd/.playlist.aes.in`；wrapper 使用 `umask 077`，正常/异常退出都会清理 `.playlist.http.body`、`.playlist.cookies` 等临时文件，M3U/状态文件权限为 0600。
- 网页播放器/占位修复实测：`GET /` 返回 200，无头 Edge 执行页面 JS 后 DOM 不再含“正在加载频道列表...”占位文字、频道按钮指向 `/player?url=...&name=...`；`/player?...` 返回 200、`/mpegts.min.js` 返回 200（273,227 字节）；`/playlist.m3u` 仍为 200/217 条，`/rtp/...` 拉流正常。修复 mpegts.js Worker 对相对地址的 NetworkError 后，浏览器复测 CCTV-13HD 页面状态显示“正在播放：CCTV-13HD”，无 NetworkError；错误详情以 JSON 显示。浏览器实际解码取决于编码：H.264 通常可播，4K HEVC 可能黑屏/报错，页面会提示改用 PotPlayer/VLC 或 M3U。

### 实测结果（2026-12-26）

- 仅通过插件页面/UCI 配置，`zte-iptv-ctl playlist-refresh` 返回 `{"ok":true}`，生成 **217 个频道**（约 36 KB M3U）；
- IP 字段实测（2026-12-26）：`ottauth` authenticator 的 IP 字段分别使用 省略、空串、`0.0.0.0`、`000.000.000.000`、bp85 临时 DHCP 地址（原样/补零）、机顶盒真实 IP（补零/原样）与任意错误 IP，均成功返回完整 217 频道列表；确认认证服务器不校验该字段，因此认证请求不发送 IP，`playlist_stb_ip`/`playlist_source`/`playlist_url` 已从 UI、UCI、默认配置和代码移除；
- `curl -D - http://192.168.1.1:4022/playlist.m3u` 返回 `200 OK` 与 `audio/x-mpegurl; charset=utf-8`，条目均为 `http://192.168.1.1:4022/rtp/...`；`/` 返回 200；
- 使用 M3U 中 CCTV-13HD（`233.18.204.79:5140`）：电脑 `curl --max-time 6` 收到 6.7 MB / 35,847 个 188B TS 包（0 同步错误）；PotPlayer 打开同一 URL 实际播放，MSD status 显示 `active_channels=1`、客户端 `192.168.1.100`、约 9 Mbps、bytes 3 秒由 16.9 MB 增至 20.3 MB；
- 失败回退：将 Auth Host 改为不可达地址，刷新失败但 M3U MD5 不变，旧 `last_success` 与 217 频道计数保留；恢复后成功；
- `playlist_interval=0` 重启 MSD 保留旧 M3U 且无自动请求；恢复 `900` 并重启后自动重新拉取；
- `apply-msd`、停止后重新启用、模拟 `lan` hotplug 后均自动重建 `br-lan.85`、重启 MSD 并重新拉取；A 面租约 `192.168.1.210`、A+B 桥接与 NPU L2 slot 保持正常。

### 2026-12-27 评审整改复测（拆包 / token / 清理）

- **拆包暴露**：临时移走扩展文件模拟未安装时，`/playlist.m3u`、`/iptv.m3u`、`/player`、`/mpegts.min.js` 均返回 `404`，`/` 状态页 HTML 不含 `playlist`/`m3u`/`chlist` 且状态表正常；恢复后全部 `200`，`ubus call luci.zte-iptv status` 显示 `playlist.installed=true`。
- **token 开/关**：设置含 `+`、`/` 的临时测试 token（验证后已清除，最终 token 为空）时，无 token 访问 4022 的 `/`、`/status`、`/playlist.m3u`、`/iptv.m3u`、`/player`、`/mpegts.min.js`、`/status.json`、`/rtp/...` 全部 `403`；带 URL 编码 `?token=...` 全部 `200`；`/playlist.m3u` 的 217/217 条流地址均动态带 `?token=...`，磁盘 M3U 不含 token；无头 Edge 验证状态页占位文字清空且频道按钮带 token、播放器页动态加载 `/mpegts.min.js?token=...` 且流地址带 token；带 token 拉取 `/rtp/233.18.204.79:5140` 5 秒得到 5,560,100 字节、188B 对齐、TS 首字节 `0x47`。清除 token 后匿名 `/` 恢复 `200`。
- **刷新与清理**：`zte-iptv-ctl playlist-refresh` 约 6 秒生成 217 频道；刷新期间只出现 0600 权限的 `.playlist.cookies` 等临时文件，**没有 `.playlist.aes.in`**；结束后临时文件全部清理、`bp85` 已删除；向刷新进程发送 SIGTERM 后 `bp85` 也被 trap 清理，daemon 不受影响。`l2br active_count=1`、`br-lan` VLAN/pon.*、`br-lan.85`、A 面租约与 Option 125 保持正常。
- **验证边界**：以上为在运行中的 F7005TV3 上部署对应插件文件后的真机复测；新补丁已在固定的 `d8a3519` 上通过 `git apply --check` 与脚本/C/ucode 语法检查，但尚未用该补丁重新完整编译并刷写整包固件。

**限制**：仅内置上海电信 EPG 自动认证（无数据源选择或自定义 URL 源）；仅直播列表；FCC/RTSP 回看未启用；EPG 未收录频道使用 `频道 <编号>`；其它地区/运营商未验证；浏览器网页播放器依赖 mpegts.js + MSE/H.264，4K HEVC 等不支持的编码请改用 PotPlayer/VLC（无公网 CDN fallback）；4022 默认对局域网开放，设置 token 后需使用带 token 的 URL/M3U。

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
- **电脑观看直播（仅直播 MSD）**：启用 MSD 后自动出现 `br-lan.85`（`10.254.254.2/30`）与 `br-lan` VLAN 85 self tagged，MSD 自动绑定 `br-lan.85`；`curl /rtp/...` 持续输出 188B MPEG-TS、PotPlayer 实际播放正常。关闭 MSD 会清理 `br-lan.85` 与 self VLAN 且不影响机顶盒；重新开启 / hotplug / reload 可自动恢复。
- **上海电信 EPG 播放列表**：仅通过插件配置生成 217 频道 M3U（`/playlist.m3u`、`/iptv.m3u`、`/` 正常），PotPlayer 实播正常；认证失败保留旧 M3U；服务重启/热插拔后自动恢复；`playlist_interval=0` 手动模式与外网不可达失败回退均已验证。

| 现象 | 处理 |
| :--- | :--- |
| A 平面认证 DHCP 不成功 | 确认模式是 `ipoe_bridge_hybrid`（不是 `ipoe_bridge`）；`lan2` 仍在 `br-lan`；`dhcp.lan.dhcp_option_force` 含 125 且 dnsmasq 已重载 |
| 点播/回看不稳定或直播一段时间停止 | 查看 `/sys/kernel/debug/zx279133-l2br`，若为 `reject ... br_vid=85 ... multi_pon_ports`，重新 `zte-iptv-ctl apply`（或 `hybrid-sync`）让 `pon.51` 恢复 `learning off flood off`；检查 `multicast_snooping=0`。该根因已修复，修复后点播、回看与连续直播实测正常 |
| 电脑 `/rtp/...` 无流 / MSD 没有解析到 br-lan.85 | 确认 MSD 已启用且模式为 `ipoe_bridge_hybrid`；确认 `/sys/class/net/br-lan.85` 存在且 `bridge vlan show dev br-lan` 含 `85`（self tagged）。可执行 `zte-iptv-ctl apply-msd` 恢复；`status.json` 应显示 `mcast_iface: br-lan.85` |
| 播放列表拉取失败 / `playlist.m3u` 404 | 确认已安装 `zte-iptv-epg-shanghai` 扩展包（本仓库固件默认包含；未安装时 `/playlist.m3u`、`/iptv.m3u`、`/player`、`/mpegts.min.js` 按设计返回 404）；确认「播放列表获取」已启用并填写正确 UserID/SN/MAC 与 Auth Host；确认仅直播 MSD 已启用且 `br-lan.85` 存在；先点「立即刷新播放列表」，再查看状态卡片的 `last_error` 或 `ubus call luci.zte-iptv status` 的 `playlist.status` |
| 4022 所有路径返回 403 | 已在插件中设置 `zte_msd.main.token`；使用 `http://<光猫IP>:4022/?token=<TOKEN>` 打开页面/M3U/播放器，或清空 token 后重新应用 MSD |
| 换了机顶盒后无法认证 | 更新页面中的机顶盒 UserID / SN / MAC 后重新刷新；不要在公开渠道贴出真实参数 |
| 组播卡顿/重复 | 确认 `multicast_snooping=0`、`multicast_querier=0`；`40-zte-mcast` 会重开 snooping，插件 hotplug/init 延迟同步会关回；`logread` 可查 |
| 管理口失联 | 确认未把 `vlan_filtering=1`/bridge-vlan 持久化进 UCI `network`；插件仅运行时配置 |

> 请勿在公开 Issue/PR 中提交 LOID、PPPoE 账号密码、SN、MAC 或设备备份。

## 10. 通过抓包获取 IPTV UserID / SN / MAC

前提：机顶盒接 `lan2`、A+B 混合口（`ipoe_bridge_hybrid`）运行正常、光猫可 root SSH（按实际接口调整 `lan2` / `br-lan.85`）。注意：机顶盒「终端管理/自检页」只显示宽带号，**不是 IPTV UserID**，专家入口通常需要密码；UserID 形如 `12345678@etv1`，**必须填写真实 IPTV 业务账号**（伪造/不存在会在 `ottauth` 返回 `2001` 用户不存在）；SN 必须非空（实测可随机，建议真实）；MAC 必须非空且合法（实测可随机合法 MAC，建议真实背标 MAC）；缺失 SN 会在 `r4kLogAuth` 返回 `2901`，缺失 MAC 会在 `ottauth` 返回 `2006`。抓包文件含认证凭证，取证后立即删除，切勿提交到公开仓库/Issue/PR。

### 10.1 常规方法（B 面单播未走 NPU offload 时）

```sh
# 在路由器抓 B 面（按实际接口调整；若 lan2 抓不到 tagged 单播，可用 br-lan.85 或加 vlan 85 and）
tcpdump -i lan2 -A -nn -s0 'tcp port 7001 or tcp port 80'
tcpdump -i br-lan.85 -A -nn -s0 'tcp port 7001 or tcp port 80'
```

1. 保持 tcpdump 运行，给机顶盒断电重启（或重启一次），等待其启动进入正常画面；
2. 找到 `GET /iptv3a/4kLogAuth.do?Action=Login&UserID=<USERID>&SN=<SN>&Type=iptv4k&Mode=MENU.SMG-4K&FCCSupport=1`；
3. URL 解码 `UserID` 与 `SN`（如 `%40` → `@`），得到形如 `12345678@etv1` 的 UserID 与 SN；
4. MAC 可看机顶盒背面标签、系统信息或抓包 HTTP 请求参数；停止抓包并删除临时文件。

### 10.2 ZWRT A+B 混合口（NPU L2 offload 激活，单播抓包看不到时）

`zte-ponctl l2br --json` 显示 PON slot active 时，VLAN 85 单播由 NPU 硬件直通；临时让 `pon.51` 变为 learning/flood 口，触发 NPU `multi_pon_ports` reject，使 VLAN 85 退回 CPU 软桥后抓包：

1. 先记录状态并确认机顶盒业务正常：`zte-ponctl l2br --json`（应看到 `active_count>=1`，slot 含 `pon=pon.85 mcast=pon.51`）。
2. 临时关闭 `pon.51` 的非学习标记：

   ```sh
   bridge link set dev pon.51 learning on flood on
   [ -w /sys/class/net/br-lan/brif/pon.51/learning ] && echo 1 > /sys/class/net/br-lan/brif/pon.51/learning
   [ -w /sys/class/net/br-lan/brif/pon.51/unicast_flood ] && echo 1 > /sys/class/net/br-lan/brif/pon.51/unicast_flood
   zte-ponctl l2br --json   # 应不再显示 active 的 PON slot（或 active_count=0）
   ```

3. 抓 B 面单播：

   ```sh
   tcpdump -i br-lan.85 -n -s0 -U -w /tmp/stb-auth.pcap 'ip and not multicast'
   # 可选同时抓 lan2：tcpdump -i lan2 -n -s0 -U -w /tmp/stb-auth-lan2.pcap 'vlan 85 and ip and not multicast'
   ```

4. 断电/重启机顶盒一次，等其启动后 `Ctrl+C` 停止 tcpdump；
5. **立即恢复硬件加速**：执行 `/usr/sbin/zte-iptv-ctl hybrid-sync`，再用 `zte-ponctl l2br --json` 确认 PON slot 重新 active（`active_count>=1`、slot 含 `pon=pon.85 mcast=pon.51`），并确认机顶盒直播/点播/回看正常。若未恢复，可手工执行：

   ```sh
   bridge link set dev pon.51 learning off flood off
   [ -w /sys/class/net/br-lan/brif/pon.51/learning ] && echo 0 > /sys/class/net/br-lan/brif/pon.51/learning
   [ -w /sys/class/net/br-lan/brif/pon.51/unicast_flood ] && echo 0 > /sys/class/net/br-lan/brif/pon.51/unicast_flood
   /usr/sbin/zte-iptv-ctl hybrid-sync
   zte-ponctl l2br --json
   ```

   另确认 `cat /sys/class/net/br-lan/bridge/multicast_snooping` 为 `0`。

6. 解析抓包：

   ```sh
   tcpdump -A -nn -s0 -r /tmp/stb-auth.pcap 'tcp port 7001' | grep -E '4kLogAuth|UserID=|SN='
   ```

   取 `UserID` 与 `SN` 并 URL 解码；MAC 看背标/系统信息/抓包请求参数（缺失 MAC→`ottauth 2006`，缺失 SN→`r4kLogAuth 2901`，伪造 UserID→`ottauth 2001`）。
7. 抓包期间可能短暂影响机顶盒直播/点播/回看，完成后必须核对 offload 恢复；最后删除临时 pcap：

   ```sh
   rm -f /tmp/stb-auth.pcap /tmp/stb-auth-lan2.pcap
   ```

> 如只需确认参数，可只保留含 `4kLogAuth.do` 的最小输出；不要将完整 pcap、UserID、SN、MAC 上传到公开仓库、Issue 或 PR。

