# YouTube (Music) Enhance — 审计本地版

YouTube / YouTube Music 去广告模块（Surge 格式，Shadowrocket 可用），基于 [Maasea/sgmodule](https://github.com/Maasea/sgmodule) 的 YouTube.Enhance，脚本固定在 commit `65075cdb388fc5e3094afd7e7314c67b243f3525`（2026-07-19），经安全审计后发布。

## 与原版的差别（为什么做这个版本）

原版有两条 `youtube.request.js` 规则，其中 `initplayback` 会把播放初始化请求**重定向到作者的 Cloudflare Worker**（`init-stream.maasea.workers.dev`）处理，观看记录会经过作者服务器。本版：

- 删除两条 request 规则（initplayback 重定向、log_event 改写），只保留响应去广告 `youtube.response.js`。
- MITM 范围从 `youtubei.googleapis.com` + `*.googlevideo.com` 缩小为仅 `youtubei.googleapis.com`。
- 脚本固定审计版本，不跟上游 master 实时更新；更新时先审计再发布，版本号和哈希同步更新。
- 参数可调（同原版 arguments）：屏蔽上传按钮、屏蔽选段按钮默认开启，Shorts 按钮默认保留，字幕翻译默认关闭，在模块参数里改。默认值与脚本内置默认一致，客户端不支持模块参数时脚本自动用默认值，不会失效。
- 模块带一条规则阻断 youtubei.googleapis.com 的 UDP，逼 YouTube App 的 QUIC 回落到可解密的 HTTPS；不加这条，App 走 QUIC 时脚本看不到流量，去广告不生效（2026-12-17 实测补上）。

代价：去掉 initplayback 处理后，部分贴片广告形式可能去不干净。

## 审计结论（2026-12-17）

- `youtube.response.js` 全文外部主机仅 github.com（protobuf 库注释链接），无 webhook、遥测、上报出口，无作者 Worker 地址。
- 无 eval、动态加载等运行时下载新代码行为（静态检查；打包压缩代码未逐行反编译）。
- SHA-256：`f98483d5f5017514f82502253c0db5ce2d4ffb7839887aa2cadc22666f5a7f12`（Scripts/youtube.response.js），与固定 commit 下载文件逐字节一致。

## 安装（二选一）

### 一键版（方便）

Shadowrocket 导入模块链接并启用，开启 MITM 并信任证书：

```
https://raw.githubusercontent.com/zziayindu/shadowrocket-cnip-custom/main/modules/youtube-enhance/YouTube.Enhance.sgmodule
```

脚本从本仓库拉取审计过的固定版本。

### 本地版（最安全）

1. 下载 `Scripts/youtube.response.js`，放进 iPhone「文件」App 的 **我的 iPhone > Shadowrocket > Scripts/** 目录。
2. 导入 `YouTube.Enhance.local.sgmodule` 并启用，开启 MITM 并信任证书。

本地版不联网拉脚本，更新需手动替换脚本文件。

## 更新

上游出新版时，先下载新脚本审计（外部主机、动态加载、Worker 重定向），通过后更新本目录脚本、SHA-256 和模块版本号。YouTube 改接口导致失效时同理，不要直接换回上游远程版。

## 许可证与出处

原项目 [Maasea/sgmodule](https://github.com/Maasea/sgmodule)，Apache License 2.0，许可证全文见同目录 `LICENSE`。本目录为修改版：删除 request 规则、缩小 MITM 范围、固定脚本版本，改动如上所述。
