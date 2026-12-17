# Shadowrocket CNIP + 去广告 优化版

基于 Johnshall 的 `sr_cnip_ad.conf`（CNIP 分流 + 广告过滤），做了几处针对性优化，方便自己长期维护和同步。

- 上游：https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever
- 上游构建时间：UTC 2026-12-09 23:03:17
- 本优化版：2026-12-10
- 主文件：`sr_cnip_ad_custom.conf`（58,251 行，约 2.19 MB，58,130 条规则，无重复规则）
- 精简版：`sr_cnip_custom.conf`（2026-12-17 新增，基于上游 `sr_cnip.conf`，不含广告过滤，约 430 条规则、19 KB；同样的自定义优化，YouTube 去广告靠 `modules/youtube-enhance` 模块）

## 怎么用

在 Shadowrocket 里：

1. 打开底部「配置」页，点右上角 `+`
2. 粘贴下面这个链接，点「下载」

```
https://raw.githubusercontent.com/zziayindu/shadowrocket-cnip-custom/main/sr_cnip_ad_custom.conf
```

精简版（不含广告过滤，配合 YouTube 去广告模块用）：

```
https://raw.githubusercontent.com/zziayindu/shadowrocket-cnip-custom/main/sr_cnip_custom.conf
```

3. 点这个配置文件，选择「使用配置」
4. 在「设置」里打开自动后台更新，间隔设 1 天；也可以在配置页长按文件，点「更新配置」手动更新

节点是另外加的订阅，不在这份文件里，更新配置不会删节点。

> 注意：这个仓库必须是公开的，Shadowrocket 才能直接用 raw 链接拉取。文件里不含任何节点、账号和密码，只有分流规则。

## 相对上游改了什么

上游的逻辑是：`GEOIP,CN,DIRECT`，其余 `FINAL,PROXY`。这份优化版保留了这个逻辑和全部广告过滤规则，只改了下面几处：

1. **自定义直连，放在 `[Rule]` 最前面**
   - `amazon.cn`、`amazonaws.com.cn` 直连
   - 明确是中国节点的苹果 CDN 直连：`mesu-china.apple.com.akadns.net`、`gs-loc-cn.apple.com`、`gspe19-cn.ls-apple.com.akadns.net`、`support-china.apple-support.akadns.net`
   - 其余苹果 CDN 保持上游的 PROXY，不动，避免影响系统更新和 App Store 下载

2. **删了 `DOMAIN-KEYWORD,amazon` 和 `DOMAIN-KEYWORD,aws`**
   - 这两个关键字太宽，会把 `amazon.cn`、`amazonaws-china.com` 等中国服务也走代理，还让后面 150 多条 Amazon 后缀基本变得多余。删掉后 Amazon 服务仍靠后缀列表走代理，中国区靠第 1 条直连。

3. **删了 WhatsApp 的两段大范围 IP**
   - `18.194.0.0/15`、`34.224.0.0/12` 是很大的 AWS 地址段，会误代理无关的 AWS 流量。WhatsApp 改用域名规则覆盖（见第 4 条），IP 直连时仍会落到 `FINAL,PROXY`，不影响使用。

4. **自定义代理，放在广告 Reject 列表之后、`GEOIP,CN` 之前**
   - 补了上游没有显式列出的主流服务：`google.com`、`gmail.com`、`youtube.com`、`googlevideo.com`、`openai.com`、`chatgpt.com`、`claude.ai`、`anthropic.com`、`x.com`、`twitter.com`、`facebook.com`、`instagram.com`、`github.com`、`gitlab.com`、`netflix.com`、`spotify.com`、`whatsapp.com`、`whatsapp.net`、`wikipedia.org` 等共 39 条
   - 放在这个位置有两个好处：广告和追踪子域名（如 `ads.youtube.com`、`r.openai.com`、`beacon.netflix.com`）仍先被 Reject；主站仍先于 GEOIP 命中 PROXY，避免国外服务解析到国内 CDN IP 后被误判成直连

5. **去重**
   - 删了 34 条重复的 Reject 规则和 4 条已被直连覆盖的苹果 CDN PROXY 规则。Shadowrocket 是顺序匹配，先命中先生效，重复的后一条本来就是无效的。

6. **`update-url` 改成这个仓库的 raw 链接**
   - 手机上更新配置时，会从这里拉取最新版。

其他保持上游原样：`ipv6 = false`（节点只有 IPv4 时保持关闭，避免泄漏）、DNS 仍是阿里 + 腾讯 DoH、`MITM` 仍是关闭、`skip-proxy` / `bypass-tun` 不动。

## 自己加规则，怎么加

不要在手机里直接改这份配置，改了下次更新会被覆盖。正确做法：

1. 在 GitHub 网页上直接编辑 `sr_cnip_ad_custom.conf`，或者在本地改完 push
2. 加规则时注意位置和顺序，Shadowrocket 是顺序匹配：
   - 想直连的域名，加到文件里第一个「自定义优化」段，也就是 `[Rule]` 最前面
   - 想走代理的主流服务，加到第二个「自定义优化」段，也就是 `GEOIP,CN,DIRECT` 前面
   - 想屏蔽的域名，加 `DOMAIN-SUFFIX,域名,REJECT`，放在广告列表附近即可
3. 手机上点「更新配置」，就同步下来了

也可以直接跑 `build_optimized.py` 从上游重新生成：它会重新下载的上游文件放在 `~/workspace/shadowrocket-rules-upstream/`（需先 clone 上游 release 分支），再按上面的规则重新生成。

## 体积说明

去广告版本身就很大：上游 `sr_cnip_ad.conf` 是 2.2 MB、58,222 行。这份优化版是 2.19 MB、58,251 行。首次下载和更新时会比无广告版慢一些，这是广告规则数量决定的，不是这份优化造成的。如果手机上觉得更新太慢，可以换回无广告版 `sr_cnip.conf`（约 17 KB），再按同样的思路加自定义段。

## 许可证

上游规则遵循原仓库的许可证。本仓库只做规则整理和少量修改，不提供任何代理节点。
