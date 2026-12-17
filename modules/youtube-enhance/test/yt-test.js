// 变更记录（最新在上）
// 2026-12-17 21:50 诊断 v2：报告 body 具体类型（Uint8Array/ArrayBuffer/长度/构造名）与 $persistentStore/$argument 是否存在。只读不改响应。
// 2026-12-17 21:45 诊断脚本：youtubei browse 响应经过时弹通知，报告 bodyBytes 是否存在及长度，验证小火箭脚本执行与 binary-body-mode。只读不改响应。
var b = typeof $response !== "undefined" ? $response.body : undefined;
var info = [];
info.push("body:" + typeof b);
if (b != null) {
  info.push("ctor:" + (b.constructor ? b.constructor.name : "?"));
  info.push("U8:" + (b instanceof Uint8Array));
  info.push("AB:" + (b instanceof ArrayBuffer));
  info.push("len:" + (b.length != null ? b.length : "-"));
  info.push("byteLen:" + (b.byteLength != null ? b.byteLength : "-"));
}
info.push("store:" + typeof $persistentStore);
info.push("arg:" + typeof $argument);
$notification.post("YT 脚本诊断 v2", "browse 响应已到达脚本", info.join(" / "));
$done({});
