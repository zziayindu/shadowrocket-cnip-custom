// 变更记录（最新在上）
// 2026-12-17 22:10 诊断 v6：格式改按 URL 路径硬编码（argument 疑似未正确传入），通知报告 $argument 原始内容。
// 2026-12-17 22:05 诊断 v5 一次性版：四个接口各测一种 $done 回填格式，通知汇总环境信息。测完删模块。
// 2026-12-17 22:00 诊断 v4：改用 response 包裹格式回填空 body，验证小火箭应用哪种 $done 格式。
// 2026-12-17 21:55 诊断 v3：browse 响应替换为空 body，验证 $done 回填是否被小火箭应用（信息流应加载失败）；同时测 $persistentStore 读写与 $argument 解析。测完删模块恢复。
// 2026-12-17 21:50 诊断 v2：报告 body 具体类型（Uint8Array/ArrayBuffer/长度/构造名）与 $persistentStore/$argument 是否存在。只读不改响应。
// 2026-12-17 21:45 诊断脚本：youtubei browse 响应经过时弹通知，报告 bodyBytes 是否存在及长度，验证小火箭脚本执行与 binary-body-mode。只读不改响应。
var path = ($request.url || "").split("?")[0];
var fmt = path.endsWith("/search") ? "response-body"
  : path.endsWith("/guide") ? "bodyBytes"
  : path.endsWith("/next") ? "response-bodyBytes" : "body";
var b = typeof $response !== "undefined" ? $response.body : undefined;
var info = [];
info.push("fmt:" + fmt);
info.push("url:" + ($request.url || "").split("?")[0].split("/").slice(-2).join("/"));
info.push("status:" + $response.status);
info.push("body:" + (b == null ? "null" : b.constructor.name + "/" + b.length));
info.push("bodyBytes:" + ($response.bodyBytes == null ? "无" : $response.bodyBytes.length));
var h = $response.headers || {};
info.push("ctype:" + (h["Content-Type"] || h["content-type"] || "-"));
info.push("cenc:" + (h["Content-Encoding"] || h["content-encoding"] || "-"));
try {
  $persistentStore.write("ok", "YTTestKey");
  info.push("storeRW:" + $persistentStore.read("YTTestKey"));
} catch (e) { info.push("storeErr:" + e.message); }
info.push("httpClient:" + typeof $httpClient);
info.push("argType:" + typeof $argument);
info.push("argRaw:" + String($argument).slice(0, 60));
info.push("firstBytes:" + (b && b.length >= 4 ? [b[0], b[1], b[2], b[3]].join(",") : "-"));
$notification.post("YT 诊断 v5 [" + fmt + "]", "空 body 回填测试", info.join(" / "));
var empty = new Uint8Array(0);
if (fmt === "response-body") $done({ response: { body: empty } });
else if (fmt === "bodyBytes") $done({ bodyBytes: empty });
else if (fmt === "response-bodyBytes") $done({ response: { bodyBytes: empty } });
else $done({ body: empty });
