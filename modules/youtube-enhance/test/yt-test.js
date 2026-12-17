// 变更记录（最新在上）
// 2026-12-17 21:55 诊断 v3：browse 响应替换为空 body，验证 $done 回填是否被小火箭应用（信息流应加载失败）；同时测 $persistentStore 读写与 $argument 解析。测完删模块恢复。
// 2026-12-17 21:50 诊断 v2：报告 body 具体类型（Uint8Array/ArrayBuffer/长度/构造名）与 $persistentStore/$argument 是否存在。只读不改响应。
// 2026-12-17 21:45 诊断脚本：youtubei browse 响应经过时弹通知，报告 bodyBytes 是否存在及长度，验证小火箭脚本执行与 binary-body-mode。只读不改响应。
var info = [];
try {
  $persistentStore.write("ok", "YTTestKey");
  info.push("storeRW:" + $persistentStore.read("YTTestKey"));
} catch (e) { info.push("storeErr:" + e.message); }
try {
  info.push("argParse:" + (typeof $argument === "string" ? Object.keys(JSON.parse($argument)).length : typeof $argument));
} catch (e) { info.push("argErr:" + e.message); }
info.push("bodyLen:" + ($response.body ? $response.body.length : -1));
$notification.post("YT 脚本诊断 v3", "browse 响应将替换为空", info.join(" / "));
$done({ body: new Uint8Array(0) });
