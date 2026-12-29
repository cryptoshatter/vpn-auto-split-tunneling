---
name: vpn-auto-split-tunneling
description: 在 macOS 上配置、检查、更新或撤销 Anycast 仅代理模式下的系统 PAC 自动分流。适用于国内域名直连、海外服务通过本地 HTTP 代理，以及排查抖音、微信、ChatGPT、Codex、Chrome、X 的实际连接出口。
---

# VPN 自动分流

先判断用户要检查、部署、更新还是撤销。检查时只读。沿用用户的 Anycast 节点和模式切换安排。使用原版应用和系统代理，避免引入额外的应用启动器或修改程序坞。下面用 S 表示本技能目录，T 表示每次操作新建的临时目录，两个变量均用绝对路径。

## 检查现状

- 用 `networksetup -listnetworkserviceorder`、`route -n get default`、`scutil --proxy`、`scutil --nc list` 确认启用的网络和隧道。用 `netstat -anv -p tcp` 确认本机回环监听端口归属 Anycast。默认 HTTP 为 8080，SOCKS 为 1080。PAC 使用 HTTP 端口。
- 用 `curl --noproxy '' --proxy http://127.0.0.1:8080 --max-time 10 -sS -o /dev/null -w '%{http_connect} %{http_code}' https://chatgpt.com/` 验证。端口变化时同步调整构建和测试参数。若代理不可用，先解决监听或节点问题。仅代理模式适合这套方案，TUN 可能再次接管直连请求。
- 检查每个目标网络服务的 `-getautoproxyurl`、`-getproxyautodiscovery`、`-getwebproxy`、`-getsecurewebproxy`、`-getsocksfirewallproxy`。记录原 URL、开关、已有服务文件和 Codex 功能值，保存首次部署前的备份供撤销。已有组织策略、其他 PAC 或代理冲突时先确定覆盖范围。只改用户需要的网络服务，通常为 Wi-Fi 和 Ethernet。
- 本方案默认使用 `~/Library/Application Support/AnycastPAC`、登录服务 `local.anycast.domestic-pac` 和 `http://127.0.0.1:18763/proxy.pac`。若已有同名服务，核对其路径和文件内容，复用正常实例。检查旧安装时先做下方验证。其他服务占用端口时另选回环端口，同步更新 serve.py 的监听及 Host 校验和所有引用。

## 构建与验证

使用已验证的本地代理下载两个纯数据文件。检查下载结果，拒绝错误页面。只将规则数据作为输入。更新属于手动操作。

```sh
curl -fsSL --max-time 60 --proxy http://127.0.0.1:8080 https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/master/accelerated-domains.china.conf -o "$T/domains.conf"
curl -fsSL --max-time 60 --proxy http://127.0.0.1:8080 https://raw.githubusercontent.com/17mon/china_ip_list/master/china_ip_list.txt -o "$T/china.txt"
python3 "$S/scripts/build_pac.py" "$T" --port 8080
clang -fobjc-arc -framework Foundation -framework CFNetwork "$S/scripts/test.m" -o "$T/test"
clang -fobjc-arc -framework Foundation "$S/scripts/real.m" -o "$T/real"
"$T/test" "file://$T/proxy.pac" 8080
```

临时路径带特殊字符时用 Python 的 Path.as_uri() 生成 file URL。构建失败时保留当前版本。脚本用定长摘要和有序区间压缩列表，接近 1 MiB 时检查浏览器兼容性。分流按域名后缀和字面 IPv4 地址匹配，局域网及国内列表直连，未识别域名和公网 IPv6 字面地址默认交给代理。需要补充时根据实际业务域名调整源规则并复测，避免把共享 CDN 整段 IP 都加入直连。

## 部署与维护

1. 首次部署时创建上述用户目录，将 scripts/serve.py 和测试通过的 proxy.pac 复制进去。更新时在目标目录使用临时文件和原子替换，保留上一个可用版本。服务逐次读取 PAC，仅更新规则时无需重启进程。
2. 用 Python plistlib 写入 `~/Library/LaunchAgents/local.anycast.domestic-pac.plist`。Label 为上述服务名，ProgramArguments 为 `["/usr/bin/python3", "-I", "<serve.py 的绝对路径>"]`，RunAtLoad 和 KeepAlive 均为布尔真，ProcessType 为 Background。先确认解释器可用。用 `launchctl bootstrap "gui/$(id -u)" "$plist"` 加载新服务。只在服务脚本或启动配置变更时重载自己的任务。
3. 运行 `"$T/test" http://127.0.0.1:18763/proxy.pac 8080`。确认全部通过后逐项执行 `networksetup -setautoproxyurl "$service" http://127.0.0.1:18763/proxy.pac` 和 `networksetup -setautoproxystate "$service" on`，读回 URL 和状态。权限不足时说明具体失败步骤。中途失败恢复本次已改的项目。
4. 用户需要 Codex 时，查找当前安装的 codex 或 ChatGPT.app 内的 Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex。先用 `features list` 核对版本支持和原值，需要时执行 `features enable respect_system_proxy`。已有显式代理启动参数的进程会干扰验证，保留用户正在进行的会话。
5. 用 `scutil --proxy` 和 `"$T/real"` 验证系统请求。查看 DIRECT、PROXY、目的地址和 HTTP 状态。检查具体 App 时用 nettop 或 lsof 对照进程和 127.0.0.1 的代理端口。区分规则命中、网络连通、应用内实际播放和消息收发。报告实测范围和未验证部分。仅遵循系统 PAC 的流量能按此分流，独立网络栈或 UDP 游戏可能需要单独处理。

## 撤销

按备份恢复仍指向该 PAC 的网络服务和 Codex 功能原值。当原先没有 PAC 时用 `networksetup -setautoproxystate "$service" off`，检查实际禁用状态。确认没有其他服务依赖本地 URL 后，再用 `launchctl bootout "gui/$(id -u)/local.anycast.domestic-pac"` 卸载并归档本方案的启动文件和服务目录。保留用户后来做的修改。没有原始记录时明确说明可恢复的范围。
