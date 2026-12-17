# YouTube (Music) Enhance — 审计本地版

YouTube / YouTube Music 去广告模块（Surge 格式，Shadowrocket 可用），基于 [Maasea/sgmodule](https://github.com/Maasea/sgmodule) 的 YouTube.Enhance，脚本固定在 commit `65075cdb388fc5e3094afd7e7314c67b243f3525`（2026-07-19），经安全审计后发布。

## 与原版的差别（为什么做这个版本）

原版有两条 `youtube.request.js` 规则，其中 `initplayback` 会把播放初始化请求**重定向到作者的 Cloudflare Worker**（`init-stream.maasea.workers.dev`）处理，观看记录会经过作者服务器。本版：

- 保留两条 request 规则，但 `youtube.request.js` 已本地化改版：禁用 initplayback 重定向到作者 Worker，改为永远走脚本自带的空响应回退，App 自动退回 `youtubei/v1/player`，再由响应脚本清理广告。播放请求不过第三方服务器。log_event 改写保留。
- MITM 范围 `youtubei.googleapis.com` + `*.googlevideo.com`（initplayback 在 googlevideo 域名上，必须解密才能拦截）。
- 脚本固定审计版本，不跟上游 master 实时更新；更新时先审计再发布，版本号和哈希同步更新。
- 参数写死（小火箭不支持原版 arguments 模板，2026-12-17 实测后改回）：屏蔽上传按钮、屏蔽选段按钮开启，Shorts 按钮保留，字幕翻译关闭。改参数直接编辑模块文件 argument 里的 JSON。
- 模块带一条规则阻断 youtubei.googleapis.com 的 UDP，逼 YouTube App 的 QUIC 回落到可解密的 HTTPS；不加这条，App 走 QUIC 时脚本看不到流量，去广告不生效（2026-12-17 实测补上）。主配置 sr_cnip_ad_custom.conf 的 [Rule] 最前面也放了同一条，防止模块规则排在主配置规则后面被 PROXY 先命中。

变更记录写在各文件头注释里，最新在上。

## 审计结论（2026-12-17）

逐行审计报告见同目录 `AUDIT.md`（两脚本美化后共 10,101 行通读，结论：未发现恶意或外泄逻辑，当前版本可安全使用，保留项逐条列在报告第 8 节）。

- `youtube.response.js` 全文外部主机仅 github.com（protobuf 库注释链接），无 webhook、遥测、上报出口，无作者 Worker 地址。
- 无 eval、动态加载等运行时下载新代码行为（静态检查；打包压缩代码未逐行反编译）。
- SHA-256：`f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`（Scripts/youtube.response.js），与固定 commit 下载文件逐字节一致。
- `youtube.request.js` 基于上游 master（SHA-256 `3ecca15e06e76a31720092c581180f648ef2c45e494644941ba985c878efbb26`）改版：重定向分支禁用、Worker 地址常量清空，改后外部主机仅 github.com，无 eval、动态加载；语法检查通过。改动写在文件头注释。

## 安装（二选一）

### 一键版（方便）

Shadowrocket 导入模块链接并启用，开启 MITM 并信任证书：

```
https://raw.githubusercontent.com/zziayindu/shadowrocket-cnip-custom/main/modules/youtube-enhance/YouTube.Enhance.sgmodule
```

脚本从本仓库拉取审计过的固定版本。

### 本地版（最安全）

1. 下载 `Scripts/youtube.response.js` 和 `Scripts/youtube.request.js` 两个文件，放进 iPhone「文件」App 的 **我的 iPhone > Shadowrocket > Scripts/** 目录。
2. 导入 `YouTube.Enhance.local.sgmodule` 并启用，开启 MITM 并信任证书。

本地版不联网拉脚本，更新需手动替换脚本文件。

## 更新

上游出新版时，先下载新脚本审计（外部主机、动态加载、Worker 重定向），通过后更新本目录脚本、SHA-256 和模块版本号。YouTube 改接口导致失效时同理，不要直接换回上游远程版。

## 许可证与出处

原项目 [Maasea/sgmodule](https://github.com/Maasea/sgmodule)，Apache License 2.0，许可证全文见同目录 `LICENSE`。本目录为修改版：禁用 request 脚本的 Worker 重定向、固定脚本版本、参数写死，改动如上所述。
