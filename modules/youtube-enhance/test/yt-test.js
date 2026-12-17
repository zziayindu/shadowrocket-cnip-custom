// 变更记录（最新在上）
// 2026-12-17 21:45 诊断脚本：youtubei browse 响应经过时弹通知，报告 bodyBytes 是否存在及长度，验证小火箭脚本执行与 binary-body-mode。只读不改响应。
var hasBytes = typeof $response !== "undefined" && $response.bodyBytes != null;
var len = hasBytes ? $response.bodyBytes.length : -1;
var bodyType = typeof $response !== "undefined" ? typeof $response.body : "no-response";
$notification.post("YT 脚本诊断", "browse 响应已到达脚本", "bodyBytes: " + (hasBytes ? "有, 长度 " + len : "无") + " / body 类型: " + bodyType);
$done({});
