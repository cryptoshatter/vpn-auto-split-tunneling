# VPN 自动分流 · vpn-auto-split-tunneling

这是一个给 macOS 上的 Codex 使用的技能。它配合 Anycast 的「仅代理」模式，让抖音、微信等国内服务尽量直连，让 ChatGPT、X、GitHub 等海外服务通过 Anycast 访问。日常直接打开原版应用即可，无需额外启动器，也不会修改程序坞。

**分流依据是请求的目标地址。** 例如，在同一个 Chrome 窗口中打开抖音和 GitHub，两个网站可以分别走直连和代理。新安装的应用只要遵循 macOS 系统自动代理规则（PAC），也能使用这套配置。

## 安装

准备一台装有 Codex 和 Anycast 的 Mac。需要 Git、Clang 和可用的 `/usr/bin/python3`，部署时可能需要管理员授权来修改网络设置。缺少命令行工具时，先在终端运行 `xcode-select --install`，按提示完成安装。

在终端运行以下命令，将技能安装到当前用户的 Codex 技能目录。

```sh
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
git clone https://github.com/cryptoshatter/vpn-auto-split-tunneling.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/vpn-auto-split-tunneling"
```

如果 GitHub 无法直连，且已确认 Anycast 的 HTTP 代理监听在 `127.0.0.1:8080`，可以将上面的 `git clone` 换成 `git -c http.proxy=http://127.0.0.1:8080 clone`。该参数仅用于这次下载。

重启 Codex，在新对话中输入 `$vpn-auto-split-tunneling` 选择技能。**安装只会下载技能文件，部署后分流才会生效。**

## 第一次使用

1. 打开 Anycast，连接节点，手动选择「仅代理」。TUN 可能接管本应直连的请求。记下本地 **HTTP** 代理端口，默认示例为 `8080`。
2. 在 Codex 中发送下面这条消息，确认代理可用、端口正确，并检查已有设置。

   > $vpn-auto-split-tunneling 只检查当前网络、Anycast 的 HTTP 端口和系统代理，先不要修改任何设置。

3. 确认要配置的网络后，发送部署请求。使用有线网络时，把 Wi-Fi 改成对应的网络服务名。

   > $vpn-auto-split-tunneling 先备份原设置，再为 Wi-Fi 配置国内直连、海外走 Anycast。检查当前 Codex 是否支持跟随系统代理，支持就启用。部署后验证抖音、微信、ChatGPT 和 GitHub 的分流结果。

技能会引导 Codex 下载规则、生成并测试 PAC，再为指定网络启用自动代理。默认在 `~/Library/Application Support/AnycastPAC` 保存服务文件，由登录任务 `local.anycast.domestic-pac` 在登录后提供规则。规则地址为 `http://127.0.0.1:18763/proxy.pac`。这里的 `18763` 用于读取规则，实际代理流量交给 Anycast 的 HTTP 端口。

## 如何判断是否生效

| 请求目标 | 预期结果 |
| --- | --- |
| 本机、常见局域网地址、`.cn` 和国内域名列表中的地址 | `DIRECT`，直连 |
| ChatGPT、X、Google、GitHub 等明确指定的海外域名 | `PROXY`，走 Anycast |
| 直接访问的国内 IPv4 地址 | `DIRECT`，直连 |
| 未匹配的域名、其他公网 IPv4 和公网 IPv6 地址 | `PROXY`，走 Anycast |

域名按后缀匹配。只有直接访问数字形式的 IPv4 地址时才会查 IP 列表。规则来源为 [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 和 [china_ip_list](https://github.com/17mon/china_ip_list)。

可以在终端运行 `scutil --proxy`，确认当前网络的 `ProxyAutoConfigEnable` 为 `1`，且 `ProxyAutoConfigURLString` 指向本地 PAC 地址。要核对实际流量，请在播放视频或加载图片时让 Codex 检查连接。

> $vpn-auto-split-tunneling 我正在快进抖音视频。请只读检查抖音进程的连接，区分 PAC 返回的结果和实际连接出口，标出无法确认的请求。

应用可能使用独立的网络设置。游戏 UDP 流量、部分小程序和忽略系统代理的应用无法保证按 PAC 分流。规则测试通过也不能保证播放速度。Anycast 断开时，需要代理的请求可能失败，因为规则没有设置失败后自动直连。

## 更新与撤销

**更新分流规则**需要手动发起。可在 Codex 中发送以下消息。

> $vpn-auto-split-tunneling 更新国内域名和 IPv4 列表，测试通过后替换现有规则，失败时保留旧版。

**更新技能代码**可在终端执行以下命令。更新代码后重启 Codex，已部署的规则不会自动变化。

```sh
git -C "${CODEX_HOME:-$HOME/.codex}/skills/vpn-auto-split-tunneling" pull --ff-only
```

**撤销配置**时先恢复网络设置，再移除技能文件。仅删除技能目录会留下正在运行的本地服务和系统代理配置。

> $vpn-auto-split-tunneling 根据首次部署前的备份恢复网络和 Codex 设置，保留我后来做的修改。确认没有网络服务依赖本地 PAC 后，卸载登录任务并归档相关文件。

如果暂时无法连接 Codex，可打开「系统设置 → 网络 → 当前网络服务 → 详细信息 → 代理」，确认自动代理配置指向本技能的本地地址后，临时关闭该选项。这样会暂停分流，原有代理设置仍需按备份恢复。
