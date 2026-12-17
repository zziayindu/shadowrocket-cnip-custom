#!/usr/bin/env python3
"""Build optimized Shadowrocket config from upstream sr_cnip_ad.conf.
Source: Johnshall/Shadowrocket-ADBlock-Rules-Forever, release branch,
build time UTC 2026-12-09 23:03:17.
Optimizations (2026-12-10):
 1. CUSTOM-DIRECT at top of [Rule], before upstream manual Proxy list:
    - amazon.cn / amazonaws.com.cn direct (China services)
    - clearly China-named Apple CDN direct
 2. Remove DOMAIN-KEYWORD amazon/aws (too broad, made ~150 Amazon
    suffix lines redundant and wrongly proxied China Amazon/AWS).
 3. Remove broad WhatsApp IP ranges 18.194.0.0/15, 34.224.0.0/12
    (huge AWS ranges); WhatsApp now covered by domain rules.
 4. CUSTOM-PROXY just before GEOIP,CN,DIRECT (i.e. AFTER the ad
    Reject list, so ad/tracking subdomains like ads.youtube.com,
    r.openai.com, beacon.netflix.com stay Reject, while the main
    service domains still beat GEOIP/FINAL).
 5. Deduplicate identical rules (first occurrence wins in
    Shadowrocket, later duplicates are dead).
 6. update-url points to this repo's raw file.
 7. 2026-12-17: youtubei UDP reject at top of [Rule] so QUIC falls
    back to decryptable HTTPS for the YouTube adblock module.
"""
import re
from pathlib import Path

SRC = Path("/home/hatch/workspace/shadowrocket-rules-upstream/sr_cnip_ad.conf")
OUT = Path("/home/hatch/workspace/shadowrocket-cnip-custom/sr_cnip_ad_custom.conf")
REPO_RAW = "https://raw.githubusercontent.com/zziayindu/shadowrocket-cnip-custom/main/sr_cnip_ad_custom.conf"

CUSTOM_DIRECT = """# ===== 自定义优化 (2026-12-10, Ming) =====
# 放在最前面: Shadowrocket 按顺序匹配, 先命中先生效。
# 下面这些中国服务 / 中国 CDN 必须先于上游的 PROXY 规则命中,
# 否则会被 DOMAIN-KEYWORD amazon/aws 和苹果 CDN 的 PROXY 规则抢走。
# --- YouTube 去广告 (2026-12-17) ---
# 阻断 youtubei 的 UDP，逼 QUIC 回落到可解密的 HTTPS；必须放在最前面，
# 否则 googleapis.com 的 PROXY 规则先命中，QUIC 直接走节点，模块脚本看不到流量。
AND,((DOMAIN,youtubei.googleapis.com),(PROTOCOL,UDP)),REJECT-NO-DROP
# --- 中国区服务直连 ---
DOMAIN-SUFFIX,amazon.cn,DIRECT
DOMAIN-SUFFIX,amazonaws.com.cn,DIRECT
# --- 明确是中国节点的苹果 CDN 直连 (其余苹果 CDN 保持上游 PROXY, 不动) ---
DOMAIN-SUFFIX,mesu-china.apple.com.akadns.net,DIRECT
DOMAIN-SUFFIX,gs-loc-cn.apple.com,DIRECT
DOMAIN-SUFFIX,gspe19-cn.ls-apple.com.akadns.net,DIRECT
DOMAIN-SUFFIX,support-china.apple-support.akadns.net,DIRECT
# ===== 自定义优化结束 =====
"""

CUSTOM_PROXY = """# ===== 自定义优化 (2026-12-10, Ming) =====
# 放在广告 Reject 列表之后、GEOIP 之前:
# 1. 广告/追踪子域名 (如 ads.youtube.com、r.openai.com) 仍先被 Reject;
# 2. 主站仍先于 GEOIP,CN 命中 PROXY, 避免国外服务解析到国内 CDN IP
#    后被误判 DIRECT。
# --- Google / YouTube ---
DOMAIN-SUFFIX,google.com,PROXY
DOMAIN-SUFFIX,gmail.com,PROXY
DOMAIN-SUFFIX,googleapis.com,PROXY
DOMAIN-SUFFIX,gstatic.com,PROXY
DOMAIN-SUFFIX,youtube.com,PROXY
DOMAIN-SUFFIX,youtu.be,PROXY
DOMAIN-SUFFIX,googlevideo.com,PROXY
DOMAIN-SUFFIX,googleusercontent.com,PROXY
DOMAIN-SUFFIX,googledrive.com,PROXY
# --- AI ---
DOMAIN-SUFFIX,openai.com,PROXY
DOMAIN-SUFFIX,chatgpt.com,PROXY
DOMAIN-SUFFIX,claude.ai,PROXY
DOMAIN-SUFFIX,anthropic.com,PROXY
DOMAIN-SUFFIX,x.ai,PROXY
DOMAIN-SUFFIX,perplexity.ai,PROXY
DOMAIN-SUFFIX,poe.com,PROXY
DOMAIN-SUFFIX,grok.com,PROXY
# --- 社交 / 通讯 ---
DOMAIN-SUFFIX,x.com,PROXY
DOMAIN-SUFFIX,twitter.com,PROXY
DOMAIN-SUFFIX,facebook.com,PROXY
DOMAIN-SUFFIX,instagram.com,PROXY
DOMAIN-SUFFIX,threads.net,PROXY
DOMAIN-SUFFIX,reddit.com,PROXY
DOMAIN-SUFFIX,discord.com,PROXY
DOMAIN-SUFFIX,whatsapp.com,PROXY
DOMAIN-SUFFIX,whatsapp.net,PROXY
DOMAIN-SUFFIX,signal.org,PROXY
DOMAIN-SUFFIX,tiktok.com,PROXY
# --- 流媒体 / 音乐 ---
DOMAIN-SUFFIX,netflix.com,PROXY
DOMAIN-SUFFIX,spotify.com,PROXY
DOMAIN-SUFFIX,twitch.tv,PROXY
# --- 开发 ---
DOMAIN-SUFFIX,github.com,PROXY
DOMAIN-SUFFIX,gitlab.com,PROXY
DOMAIN-SUFFIX,stackoverflow.com,PROXY
DOMAIN-SUFFIX,npmjs.com,PROXY
DOMAIN-SUFFIX,pypi.org,PROXY
DOMAIN-SUFFIX,huggingface.co,PROXY
DOMAIN-SUFFIX,docker.com,PROXY
# --- 其他 ---
DOMAIN-SUFFIX,wikipedia.org,PROXY
# ===== 自定义优化结束 =====
"""

CUSTOM_DIRECT_PATTERNS = {
    "mesu-china.apple.com.akadns.net",
    "gs-loc-cn.apple.com",
    "gspe19-cn.ls-apple.com.akadns.net",
    "support-china.apple-support.akadns.net",
}

lines = open(SRC, encoding="utf-8", errors="ignore").read().splitlines()

# --- header: replace first 3 comment lines with custom header ---
header = [
    "# Shadowrocket CNIP + 去广告 优化版",
    "# 上游: Johnshall/Shadowrocket-ADBlock-Rules-Forever sr_cnip_ad.conf",
    "# 上游构建时间: UTC 2026-12-09 23:03:17",
    "# 本优化版: 2026-12-10, 仓库 https://github.com/zziayindu/shadowrocket-cnip-custom",
    "# 优化说明见 README.md; 自己加规则请改 GitHub 上这份文件, 不要在手机里直接改,",
    "# 否则下次在手机上点“更新配置”会被覆盖。",
    "",
]

out = []
seen_rule = set()
removed_keyword = 0
removed_whatsapp_ip = 0
removed_dup = 0
inserted_direct = False
inserted_proxy = False

i = 0
while i < len(lines):
    line = lines[i]
    # skip upstream header comments (first 3 lines)
    if i < 3 and line.startswith("#"):
        i += 1
        continue
    # update-url: upstream file has none; Shadowrocket-added one is not in
    # the raw file, so add it in [General] after dns-server line
    if line.startswith("dns-server ="):
        out.append(line)
        out.append(f"update-url = {REPO_RAW}")
        i += 1
        continue
    # insert CUSTOM-DIRECT right after the [Rule] header block:
    # anchor = first rule line ampproject.org
    if not inserted_direct and line.startswith("DOMAIN-SUFFIX,ampproject.org"):
        out.append(CUSTOM_DIRECT.rstrip("\n"))
        out.append("")
        inserted_direct = True
    # insert CUSTOM-PROXY just before GEOIP,CN,DIRECT
    if not inserted_proxy and line.startswith("GEOIP,CN,DIRECT"):
        out.append(CUSTOM_PROXY.rstrip("\n"))
        out.append("")
        inserted_proxy = True
    # remove broad keywords
    if line.startswith("DOMAIN-KEYWORD,amazon,") or line.startswith("DOMAIN-KEYWORD,aws,"):
        removed_keyword += 1
        i += 1
        continue
    # remove broad WhatsApp IP ranges
    if line.startswith("IP-CIDR,18.194.0.0/15,") or line.startswith("IP-CIDR,34.224.0.0/12,"):
        removed_whatsapp_ip += 1
        i += 1
        continue
    # drop upstream PROXY copies of domains now DIRECT at the top
    # (first match wins, so the later PROXY copy would be dead anyway)
    if line.startswith("DOMAIN-SUFFIX,"):
        _pat = line.split("#")[0].strip().split(",")[1].lower()
        if _pat in CUSTOM_DIRECT_PATTERNS:
            removed_dup += 1
            i += 1
            continue
    # dedup rules: key = type + pattern lowercased (policy case-insensitive too)
    if line.startswith(("DOMAIN-SUFFIX,", "DOMAIN-KEYWORD,", "IP-CIDR,", "IP-CIDR6,")):
        parts = line.split("#")[0].strip().split(",")
        if len(parts) >= 3:
            key = (parts[0].upper(), parts[1].lower())
            if key in seen_rule:
                removed_dup += 1
                i += 1
                continue
            seen_rule.add(key)
    out.append(line)
    i += 1

assert inserted_direct, "CUSTOM-DIRECT not inserted"
assert inserted_proxy, "CUSTOM-PROXY not inserted"
assert removed_keyword == 2, f"keyword removed={removed_keyword}"
assert removed_whatsapp_ip == 2, f"whatsapp ip removed={removed_whatsapp_ip}"

final = header + out
OUT.write_text("\n".join(final) + "\n", encoding="utf-8")
print(f"upstream lines: {len(lines)}")
print(f"output lines: {len(final)}")
print(f"removed keyword: {removed_keyword}, whatsapp IP: {removed_whatsapp_ip}, dups: {removed_dup}")
print(f"size: {OUT.stat().st_size/1024/1024:.2f} MB")
