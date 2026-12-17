<!-- 变更记录（最新在上）
2026-12-17 逐行安全审计：通读 youtube.response.js 与 youtube.request.js 美化版全文（共 10,101 行），结论与保留项见正文。
-->

# YouTube 去广告模块脚本逐行安全审计报告

审计日期：2026-12-17
审计对象（仓库 `modules/youtube-enhance/Scripts/` 下两个脚本，与审计副本哈希一致）：

| 文件 | 大小 | SHA-256 | 来源 |
|---|---|---|---|
| youtube.response.js | 132,973 字节 | `f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12` | 上游 Maasea/sgmodule 固定 commit `65075cd`，未改动 |
| youtube.request.js | 44,515 字节 | `4bbc8e371797405952235e0509a8c6730646aa9d748c3e30bbfca1042e04d5ce` | 上游 master 改版：initplayback 重定向分支禁用、Worker 地址常量清空 |

方法：两脚本经 prettier 美化（response 7,535 行、request 2,566 行，合计 10,101 行），逐行通读全文；关键词扫描仅作交叉复核与行号定位。下文行号均为美化文件行号（`response.pretty.js` / `request.pretty.js`，与本报告同目录）。

## 结论

**未发现恶意或外泄逻辑，两个脚本在当前版本下可以安全使用，但有保留项（见文末清单）。**

核心事实：

- 两个脚本**实际执行的对外出口**只有三类：本地持久化存储读写、一次固定文案通知（仅 response）、`$done` 把改过的 body/headers 回交宿主。**没有任何实际发出的网络请求。**
- 字符串字面量中**没有任何可达的第三方域名、URL 或 IP**。仅有的 URL 是 protobuf-ts 错误信息里的 GitHub 文档链接（从不请求），以及 request 脚本文件头注释里提到的原 Worker 域名（注释文本，不执行）。
- 无 `eval`、Function 构造器、动态 `import`、`require`、`atob/btoa`、定时器、WebSocket、XHR、剪贴板访问；无 base64/hex 编码载荷长串。
- 解密后的响应 body 只在本地解码—修改—回填；请求头中脚本只读 URL 与 User-Agent（response）或删除两个指定头后原样回交原目的地（request）。Cookie/Authorization 从未被读取、存储或外发。
- request 脚本两处改动确实使作者 Worker 重定向不可达，且无旁路（证据链见第 6 节）。

## 1. 代码构成

两脚本均为 esbuild 打包产物，结构相同：打包辅助 + TextEncoder/TextDecoder polyfill + protobuf-ts 运行时 + 生成的 protobuf 消息类型 + 应用逻辑。应用逻辑只占尾部一小段，其余是库与生成代码。

### youtube.response.js（7,535 行）

| 行号 | 构成 | 判断依据 |
|---|---|---|
| 1–37 | 构建时间注释、IIFE、esbuild 辅助函数 | 标准打包外壳 |
| 38–225 | TextEncoder/TextDecoder polyfill（fast-text-encoding 形态） | 仿原生错误信息、逐字节 UTF-8 状态机；仅环境缺原生实现时装到全局（217 行），是全文件唯一改全局的代码 |
| 226–2085 | protobuf-ts 运行时：base64 编解码（241–308）、未知字段保留（309–342）、varint/64 位整数（343–599）、BinaryReader/Writer（600–849）、反射 JSON/二进制读写与校验（850–2001）、MessageType 基类（2002–2085） | 462 行错误信息含 `https://github.com/timostamm/protobuf-ts/blob/v1.0.8/MANUAL.md#bigint-support`，为库身份铁证；`Symbol.for("protobuf-ts/unknown")` 等标志性代码 |
| 2086–6932 | 生成消息类型：component、browse（22 个）、next、search、shorts、guide、player（17 个）、setting、watch、config、ump.encrypted 等 | 每类同一模板：字段表 + create + internalBinaryRead/Write，未知字段 skip 并保留回写。逐个核对，**无任何类夹带模板外语句** |
| 6933–7218 | 应用逻辑：各接口处理函数、路由表（7189–7200）、分发（7201–7218） | 见第 2 节 |
| 7219–7449 | 平台适配层（Surge/Loon/QuanX） | 见第 2 节 |
| 7450–7535 | 主流程：存储、参数、入口 `Ki()` 与 try/catch | 见第 2 节 |

### youtube.request.js（2,566 行）

| 行号 | 构成 |
|---|---|
| 1–7 | 文件头变更记录注释 |
| 8–231 | esbuild 辅助 + TextEncoder/TextDecoder polyfill |
| 232–2092 | protobuf-ts 运行时（同上） |
| 2093–2212 | 生成类型 OnesieRequest / EncryptedInnertubeRequest |
| 2213–2265 | 核心判定：log_event 处理、initplayback 处理、URL 分发 |
| 2266–2496 | 平台适配层（与 response 同一通用库） |
| 2497–2566 | 入口、缓存、主函数，第 2565 行立即执行 |

库代码与应用代码边界清晰：库段所有字符串均为错误信息、类型名、字段名、枚举名、base64 字母表；未发现与 protobuf 无关的异常字符串、异常调用或塞入逻辑。模块边界处反复出现的 `var xx = g(h())` 是 esbuild 展开各源文件对同一依赖 import 的产物，有缓存、无副作用。

## 2. 应用逻辑逐段说明

### 平台适配层（response 7219–7449 / request 2266–2496，同一通用库）

- 平台检测：默认 Surge；`$loon` 已定义 → Loon；`$task` 已定义 → QuanX（response 7235–7243）。Shadowrocket 无两者，按 Surge 处理。
- Surge/Loon：`$request/$response` 包 Proxy，`bodyBytes` 映射到 `body`（response 7358）；存储 `$persistentStore.read/write`（7314/7317）；通知 `$notification.post`（7322，可带 open-url）；`fetch` 封装 `$httpClient[method]`（7324–7342）；`done` 把 bodyBytes 转 body 后 `$done`（7343–7347）。
- QuanX：bodyBytes 在 ArrayBuffer/Uint8Array 间转换；存储 `$prefs.valueForKey/setValueForKey`（7394/7397）；通知 `$notify`（7400）；`fetch` 封装 `$task.fetch`（7402–7425）。
- 参数解析：Surge 版 `$argument` 为字符串且不含 `{{{` 时 JSON.parse 后全量合并（7348–7355）；Loon 版逐键覆盖已知 key；QuanX 未重写，参数被忽略永远用默认值。
- `debug/log` 走 console.log，受 `isDebug` 门控；入口 `getInstance("YouTube")` 未传 debug（response 7453 / request 2501），实际恒为关，模块 argument 里的 `debug` 字段也改变不了它（构造时已定）。

### response 各接口处理（路由表 7189–7200，分发 7201–7218）

分发按 `url.includes(path)` 子串匹配（无域名校验，触发范围靠模块 MITM/规则圈定）；bodyBytes 为 null 直接放行；解码→handler→有改动才回填。无匹配返回 null，主流程弹固定通知并放行。

| 接口 | 处理函数 | 改了什么 |
|---|---|---|
| browse / next / search | Tr→Ir（7072–7086） | 遍历 `richItemContents` 逐项判广告并删除。判据：未知字段首项字段号查黑/白名单缓存；扫描未知字段字节是否含 ASCII `pagead`（字节 [112,97,103,101,97,100]，长度 ≥1000 才扫，7016–7037）；`renderInfo.layoutRender.eml` 前段查黑名单或匹配 `/shorts(?!_pivot_item)/`（顺带删 Shorts 条目）。判定结果写回缓存 |
| player | Ai→Br=Ni+Si+Pi（6933–7015） | Ni：清空 `adPlacements`、`adSlots`，删 `playbackTracking.pageadViewthroughconversion`（其余 tracking 保留）。Si：覆写画中画/后台播放能力为 active（解锁 PiP/后台）。Pi：captionLang 非 off 时标记字幕轨可翻译、按目标语言选源轨或合成 `baseUrl + "&tlang=…"` 翻译轨、设默认字幕轨、替换 translationLanguages 为写死 11 种语言表 |
| reel_watch_sequence | Di（7090–7097） | 删 `entries` 中 `adClientParams.isAd` 为真的条目 |
| guide | $i（7098–7115） | 按 browseId 删导航项：恒删 `SPunlimited`，blockUpload 删 `FEuploads`，blockImmersive 删 `FEmusic_immersive`，blockShorts 删 `FEshorts` |
| get_setting | ji（7116–7157） | 在 categoryId 10135 分类追加一个布尔设置项（clientSettingEnum item 151）；追加 backgroundPlayBackSettingRenderer（后台/下载全开） |
| get_watch | Vi（7158–7166） | contents 内 player 走 Br、next 走 Ir |
| config / log_event | ri（7167–7188） | 不改 body；从 onesieHotConfig 取 clientKey/encryptKey 字节，base64 编码（Q 函数，290–308，标准实现）后存入 state.config 供落盘；key 缺失时 console.log 一句异常提示 |

主流程 Ki（7507–7529）：读缓存与 config→分发→状态变化才落盘→有新 body 回填否则原样放行。顶层 try/catch（7530–7534）：异常打印错误字符串后放行原响应，不影响观看。

### request 处理（2213–2265，入口 2526–2565）

- 分发 He（2259–2265）：URL 含 `log_event` → kt；含 `initplayback` → xt；否则原样放行。
- log_event（kt，2223–2231）：只改请求头不碰 body。浅拷贝全部头后无条件删 `content-encoding`；`x-youtube-hot-hash-data` 仅当缓存无 clientKey 时删。经 `$done({headers})` 回交，请求仍发往原 YouTube 目的地；其余头原样透传，不落盘不打印。
- initplayback（xt，2238–2258）：现为无条件空响应回退——删 config 中当前平台条目，返回 action "empty"；主函数以本地合成的 200 空响应终结请求（2553–2559），原请求不转发任何服务器，body 不再被解析。App 随后自行退回 v1/player（该行为不在脚本内）。
- 平台判定：User-Agent 含小写 `music` → youtubeMusic 槽位，否则 youtube（2502–2509）。
- 参数（2511–2518）与 response 同默认值；现在只被死代码消费，实际无作用。

## 3. 对外出口穷举

| 出口 | response | request | 是否实际调用 |
|---|---|---|---|
| 网络请求 `$httpClient[...]` | 7329 | 2376 | **否**，两文件均无 `.fetch(` 调用点，适配层死代码；无写死地址 |
| 网络请求 `$task.fetch` | 7412 | 2459 | **否**，同上 |
| XHR / WebSocket / sendBeacon / 全局 fetch | 不存在 | 不存在 | — |
| 通知 `$notification.post` / `$notify` | 7322 / 7400 | 2369 / 2447 | response 是：无路由匹配时弹一次固定文案「YouTube Enhance / 脚本需要更新 / 外部资源 -> 全部更新」（7517–7521），**未传 open-url**。request 否，无 `.msg(` 调用点 |
| 打开 URL | 仅通知 open-url 字段拼接（7321/7400） | 同左；另 `$done({url})` 在 2547 | 均否；2547 在不可达分支（第 6 节） |
| 剪贴板 | 不存在 | 不存在 | — |
| 持久化读 | 7314 / 7394，经 getJSON | 2361 / 2441 | 是，见第 4 节 |
| 持久化写 | 7317 / 7397，经 setJSON | 2364 / 2444 | 是，见第 4 节 |
| console.log | 7176（onesie key 缺失提示）、7533（捕获错误）、7264/7267（debug/log 方法） | 2311/2314（debug/log 方法） | 前两处实际可达，内容为固定提示/错误字符串，不含 body/headers。debug 恒关（见下）；log 方法从未调用 |
| `$done` 回交宿主 | 7346 回填 body、7280 放行、7283 reject（从未调用） | 2541 headers、2553 空响应、2327 放行、2330 reject（从未调用）、2547 redirect（不可达） | 是，唯一实际出口 |
| 定时器 | timeStart/timeEnd 用 Date.now（7269–7278），从未调用；无 setTimeout/setInterval | 同左 | 否 |

debug 日志特别说明：两文件保存 config 时都有 `debug("saveKeyConfig: " + JSON.stringify(config))`（response 7505 / request 2524），内容含 onesie 密钥。但 `isDebug` 在构造时由 options 决定，入口未传、恒为 false，模块 argument 也改不了，**实际永不打印**。这是死代码式的隐患而非现行泄漏。

## 4. 持久化存储清单

只有两个 key（response 7451 / request 2498 定义）：

| Key | 内容 | 谁写 | 谁读 |
|---|---|---|---|
| `YouTubeConfig` | `{youtube:{clientKey,encryptKey}, youtubeMusic:{clientKey,encryptKey}}`，值为 config/log_event 响应中 onesie 密钥的 base64 编码 | response（7505，仅状态变化时）；request 只删当前平台条目后回写（2524），从不写入新 key | 两脚本均读（response 7502 / request 2521） |
| `YouTubeAdvertiseInfo` | `{version:"1.0", whiteNo:[字段号], blackNo:[字段号], whiteEml:[布局名], blackEml:[布局名]}`，广告判定特征缓存，默认黑名单含 `inline_injection_entrypoint_layout.eml` | response（7498） | response（7483，版本不符重置）；request 仅定义常量从未读写 |

onesie 密钥落盘是跨脚本共享设计：response 从 config 响应提取密钥存下，原设计供 request 脚本比对/解密 UMP 加密响应。改版后 request 只读 clientKey 存在性（决定 hot-hash 头去留）并在 initplayback 时清除，encryptKey 仅死分支引用。密钥以可逆 base64 存在平台持久化存储中——这是保留项之一。

广告判定缓存只增不减、无过期（仅靠 version 手动重置），长期使用存储缓慢膨胀；功能问题非安全问题。

## 5. 域名 / URL / IP 与动态执行检查

- 域名/URL：两文件字符串中仅两处。① protobuf-ts 错误信息中的 GitHub 文档链接（response 462 / request 468），仅异常消息文本，从不请求。② request 文件头注释（第 3 行）提到的原 Worker 域名 `init-stream.maasea.workers.dev`，注释文本不执行——严格说注释里「文件内无第三方服务器地址」的表述应理解为无可执行地址。无任何 IP 地址。`youtube.component.*`、`google.protobuf.*` 等为 protobuf 类型名不是域名。
- 唯一 URL 拼接：response 字幕轨 `baseUrl + "&tlang=${captionLang}"`（约 6990），拼在响应自带字幕地址上随 body 回给 App，脚本自身不请求；captionLang 来自模块参数未转义，只影响本机字幕请求参数。
- 动态执行：`eval`、Function 构造器、动态 `import()`、`require()`、`atob/btoa`、字符串拼代码、定时器藏逻辑——全部不存在。base64 为手写编解码（response 241–308），仅用于 bytes 字段与密钥编码。无 base64/hex 长串载荷；>80 字符字符串均为错误信息、debug 文案、类型名。`String.fromCharCode/charCodeAt` 仅服务 UTF-8/base64 编解码。写入器两处动态方法分发（response 1817/1825）方法名来自内部固定表，非外部输入。
- 敏感词扫描：cookie、authorization、bearer、password、secret、token、clipboard、location、imei、idfa 等全部零命中（通读结论一致）。

## 6. Worker 重定向不可达的证据链（request 脚本）

1. 改动一：第 2242 行 `if (false) {` 包住整个命中判定与 redirect 返回（2243–2251）。protobuf 解析、encryptKey 比对、拼重定向 URL 的 `Ot(...)` 调用全在块内，永不执行。initplayback 的 body 因此连解析都不发生。
2. 改动二：第 2500 行 `Qe = "";`，经 2534 行 `workerUrl: Qe` 传入。即使将来误改回条件，`Ot("", ...)` 也只拼出 `?ck=...&target=...` 相对串，文件内已无 Worker 地址可达。
3. 唯一性：全文件 `action:"redirect"` 仅出现于 2247 行（死块内）；分发其他分支只产出 headers/empty/exit。主函数 `case "redirect"`（2543–2548，含 `$done({url: n.redirectUrl})`）永不进入。
4. 无旁路：网络出口只有未被调用的适配层 fetch；无通知/打开 URL/剪贴板实际调用；请求头只回原目的地；initplayback 被本地空响应终结；存储只写删减后的 config，不含请求数据。**不存在把 initplayback、观看数据、Cookie/Authorization 送第三方或落盘的其他路径。**

## 7. 数据流总览

- response：`$response.bodyBytes` → fromBinary 解码 → handler 就地修改 → toBinary → `$done({bodyBytes})` 回填；未改动/无 body/异常时 `$done({})` 原样放行。响应 status/headers 不读不改。请求侧只读 URL（路由匹配）与 User-Agent（分 youtube/youtubeMusic 槽位）。其余请求头从未读取。
- request：log_event 只删两个指定头后回交原目的地；initplayback 本地空响应终结，body 不解析不存储不发送。
- 未知 protobuf 字段经 protobuf-ts 机制原样保留回写（response 309–342）——未建模字段内容不被审查或清除，这是无损改写的前提，只在内存搬运字节，不构成出口。
- response 中 UMP 加密响应类型（6812–6932）只有定义从未使用；request 中生成类型只在死分支引用。

## 8. 保留项与瑕疵（不淡化，逐条）

1. **死代码通道保留完整**：两文件的适配层 `fetch`（含 `$httpClient/$task.fetch`）、通知 open-url、request 的 `Ot` 拼 URL 函数（会把 `ck=<clientKey>`、`target=<原URL>`、模块参数拼进查询串）与 redirect 分支都还在。当前版本全部不可达/未调用，但上游后续版本若启用、或有人把 `if(false)` 改回真值并填回 Worker 地址，外泄路径立即恢复。建议后续版本直接删除死代码而非仅禁用；每次升级必须重新审计。
2. **onesie 密钥明文落盘**：clientKey/encryptKey 以 base64 存在 `YouTubeConfig`。改版后 encryptKey 已无实际用途（仅死分支引用），但 response 仍在提取保存。其他能读平台持久化存储的脚本理论上可读该 key。属原设计功能必需，现可考虑停存 encryptKey。
3. **debug 日志含完整 config**：保存时 debug 打印整份 config 含密钥（response 7505 / request 2524）。当前 isDebug 硬编码为假、无外部开关，实际不打印；若将来开启 debug，密钥进日志。
4. **路由子串匹配无域名校验**：两脚本都靠 URL 子串分发，触发范围完全依赖模块 MITM/规则配置。若规则配宽，含 `player/config/initplayback` 等子串的他域请求会被误处理（response 弹「脚本需要更新」通知刷屏；request 空响应拦截并清缓存）。功能风险，非外泄。
5. **作者署名注入**：translationLanguages 中 `und` 语言名写死 `@VirgilClyne`（response 6968），字幕轨名 `@Enhance (...)`。无害，但属上游植入内容，如实记录。
6. **可用性瑕疵**：User-Agent 两键都缺失时 `.includes` 抛错（response 被 catch 放行；request 无 try/catch，脚本在 `$done` 前死亡，宿主通常放行原请求）；config JSON 损坏时 JSON.parse 抛错；player 的 playabilityStatus 不存在时 Si 抛错被 catch 放行。均为功能问题。
7. **广告判定局限**：只看未知字段首项、eml 空串可能被缓存误判、缓存只增不减——漏删/误判风险，非安全风险。
8. **脚本固有权限**：这类 MITM 脚本在设计上能看到解密后的 YouTube 流量。本次审计确认当前版本没有把这些数据送出去，但权限本身存在，信任建立在「脚本固定版本 + 每次升级先审计」之上，不要换回上游远程实时更新版。
9. **审计极限**：审计对象是打包压缩代码的美化版，变量名已被压缩混淆，逐行通读确认的是行为与数据流，无法与上游源码逐字对照；protobuf 生成类按模板逐个核对无夹带，但字段语义（如 `eml`）只能按行为判断。结论对当前哈希版本成立，文件任何改动后需重新审计。

## 9. 审计范围声明

response 美化版 7,535 行、request 美化版 2,566 行已全部逐行通读（分段读完，扫描仅作复核）。审计未改动仓库任何文件；美化文件与本报告同目录，可按行号复核每条结论。
