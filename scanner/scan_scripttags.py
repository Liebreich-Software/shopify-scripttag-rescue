#!/usr/bin/env python3
"""Zero-dependency Shopify ScriptTag 2027 Rescue Scanner (Apache-2.0).

Checks public Shopify storefronts (read-only HTTPS GET) or local HTML snapshots
for legacy `asyncLoad` ScriptTags, external ad/analytics tags, and inline pixel
snippets affected by Shopify's Oct 1, 2026 `scriptTagCreate` freeze and March 1,
2027 ScriptTag runtime shutdown.
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

CUTOFF_DATE = dt.date(2027, 3, 1)
MAX_BYTES = 1_500_000
TIMEOUT_S = 8.0
USER_AGENT = "LiebreichScriptTagRescueOSS/1.0 (+https://github.com/Liebreich-Software/shopify-scripttag-rescue)"

_ASYNCLOAD_URLS_RE = re.compile(r"var\s+urls\s*=\s*\[(.*?)\]\s*;", re.DOTALL | re.IGNORECASE)
_QUOTED_URL_RE = re.compile(
    r'"((?:https?:)?\\?/\\?/[^"]+)"|\'((?:https?:)?\\?/\\?/[^\']+)\'',
    re.IGNORECASE,
)
_SCRIPT_SRC_RE = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*(['"])([^'"]+)\1[^>]*>""", re.IGNORECASE)
_INLINE_SCRIPT_RE = re.compile(r"""<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>""", re.DOTALL | re.IGNORECASE)
_SHOPIFY_SHOP_RE = re.compile(r"""Shopify\.shop\s*=\s*['"]([a-zA-Z0-9.-]+\.myshopify\.com)['"]""", re.IGNORECASE)

_META_ID_RE = re.compile(r"""fbq\(\s*['"]init['"]\s*,\s*['"](\d{8,20})['"]""", re.IGNORECASE)
_GA4_ID_RE = re.compile(r"""(?:['"?&=:])(G-[A-Z0-9]{6,14})(?=['"&/\s<>)\\]|$)""")
_GADS_ID_RE = re.compile(r"""(?:['"?&=:])(AW-\d{6,14})(?=['"&/\s<>)\\]|$)""")
_GTM_ID_RE = re.compile(r"""(?:['"?&=:])(GTM-[A-Z0-9]{4,12})(?=['"&/\s<>)\\]|$)""")
_TIKTOK_ID_RE = re.compile(r"""ttq\.load\(\s*['"]([A-Z0-9]{10,30})['"]""", re.IGNORECASE)
_KLAVIYO_ID_RE = re.compile(r"""company_id=([A-Za-z0-9]{5,12})""", re.IGNORECASE)

VENDOR_CATALOG: tuple[dict[str, Any], ...] = (
    {"key": "meta_pixel", "label": "Meta / Facebook Pixel", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("connect.facebook.net", "fbevents.js", "facebook-pixel", "fbq("),
     "replacement": "Customer Events Web Pixel (analytics.subscribe + Meta CAPI orderId dedup)"},
    {"key": "ga4_gads", "label": "Google Ads / GA4 / GTM", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("googletagmanager.com", "gtag(", "google-analytics.com", "googleadservices.com"),
     "replacement": "Consent-gated Customer Events Web Pixel (Consent Mode v2) or Google & YouTube App"},
    {"key": "tiktok_pixel", "label": "TikTok Pixel", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("analytics.tiktok.com", "ttq.load(", "ttq.track("),
     "replacement": "TikTok Sales Channel or Customer Events Web Pixel (CompletePayment)"},
    {"key": "pinterest_tag", "label": "Pinterest Tag", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("s.pinimg.com/ct/", "pintrk("),
     "replacement": "Pinterest App or Customer Events Web Pixel (checkout_completed)"},
    {"key": "snap_pixel", "label": "Snapchat Pixel", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("sc-static.net/scevent", "intg.snapchat.com", "snaptr("),
     "replacement": "Snapchat Ads App or Customer Events Web Pixel (PURCHASE)"},
    {"key": "bing_uet", "label": "Microsoft Advertising UET", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("bat.bing.com", "uetq"),
     "replacement": "Customer Events Web Pixel (purchase event)"},
    {"key": "linkedin_insight", "label": "LinkedIn Insight Tag", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("snap.licdn.com", "_linkedin_partner_id"),
     "replacement": "Customer Events Web Pixel (conversion tracking)"},
    {"key": "reddit_pixel", "label": "Reddit Pixel", "kind": "tracking_pixel", "risk": "CRITICAL",
     "patterns": ("redditstatic.com/ads/pixel", "rdt('init'"),
     "replacement": "Customer Events Web Pixel (Purchase event)"},
    {"key": "klaviyo", "label": "Klaviyo Onsite / Tracking", "kind": "hybrid_tracking", "risk": "HIGH",
     "patterns": ("static.klaviyo.com", "klaviyo.js", "_learnq"),
     "replacement": "Klaviyo Theme App Embed (forms) + Klaviyo Customer Events Web Pixel"},
    {"key": "omnisend", "label": "Omnisend Tracking / Forms", "kind": "hybrid_tracking", "risk": "HIGH",
     "patterns": ("omnisrc.com", "omnisend"),
     "replacement": "Omnisend Theme App Embed + Customer Events Web Pixel"},
    {"key": "attentive", "label": "Attentive SMS & Tag", "kind": "hybrid_tracking", "risk": "HIGH",
     "patterns": ("cdn.attn.tv", "attn.tv"),
     "replacement": "Attentive Theme App Embed + Customer Events Web Pixel"},
    {"key": "refersion", "label": "Refersion Affiliate Tracking", "kind": "tracking_pixel", "risk": "HIGH",
     "patterns": ("cdn.refersion.com", "refersion"),
     "replacement": "Refersion Customer Events Web Pixel + App Embed"},
    {"key": "signifyd", "label": "Signifyd Fraud Protection", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("cdn-scripts.signifyd.com", "signifyd"),
     "replacement": "Signifyd App Embed / Checkout Integration (update before Mar 1, 2027)"},
    {"key": "hotjar", "label": "Hotjar Session / Heatmap", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("static.hotjar.com", "hj("),
     "replacement": "Hotjar Theme App Embed (requires DOM; do not paste into Web Pixel worker)"},
    {"key": "clarity", "label": "Microsoft Clarity", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("clarity.ms/tag", "clarity("),
     "replacement": "Clarity Theme App Embed (requires DOM outside Web Pixel worker)"},
    {"key": "gorgias", "label": "Gorgias Chat Widget", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("config.gorgias.chat", "gorgias-chat"),
     "replacement": "Gorgias Theme App Embed (requires DOM; do not paste into Customer Events)"},
    {"key": "zendesk", "label": "Zendesk Chat Widget", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("static.zdassets.com", "ekr.zdassets.com"),
     "replacement": "Zendesk Theme App Embed"},
    {"key": "tidio", "label": "Tidio Chat Widget", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("code.tidio.co", "tidio"),
     "replacement": "Tidio Theme App Embed"},
    {"key": "intercom", "label": "Intercom Messenger", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("widget.intercom.io", "intercom"),
     "replacement": "Intercom Theme App Embed"},
    {"key": "judgeme", "label": "Judge.me Product Reviews", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("cdn.judge.me", "judge.me"),
     "replacement": "Judge.me Theme App Embed"},
    {"key": "yotpo", "label": "Yotpo Reviews / Loyalty", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("staticw2.yotpo.com", "yotpo"),
     "replacement": "Yotpo Theme App Embed"},
    {"key": "loox", "label": "Loox Photo Reviews", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("loox.io/widget", "loox.io"),
     "replacement": "Loox Theme App Embed"},
    {"key": "stamped", "label": "Stamped.io Reviews", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("cdn1.stamped.io", "stamped.io"),
     "replacement": "Stamped Theme App Embed"},
    {"key": "klevu", "label": "Klevu Search & Merchandising", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("js.klevu.com", "klevu"),
     "replacement": "Klevu Theme App Embed"},
    {"key": "yottaa", "label": "Yottaa Performance Script", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("rapid-cdn.yottaa.com", "yottaa"),
     "replacement": "Yottaa Theme App Embed / Rapid+ integration"},
    {"key": "glosku", "label": "Glosku Merchandising Widget", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("a.glosku.com", "glosku"),
     "replacement": "Glosku Theme App Embed"},
    {"key": "privy", "label": "Privy Popups", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("widget.privy.com", "privy"),
     "replacement": "Privy Theme App Embed"},
    {"key": "smile", "label": "Smile.io Loyalty", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("js.smile.io", "smile.io"),
     "replacement": "Smile.io Theme App Embed"},
    {"key": "lucky_orange", "label": "Lucky Orange Heatmaps", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("tools.luckyorange.com", "luckyorange"),
     "replacement": "Lucky Orange Theme App Embed"},
    {"key": "global_e", "label": "Global-e Cross-Border", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("crossborder-integration.global-e.com", "web.global-e.com"),
     "replacement": "Global-e Shopify Markets / Checkout Extension integration"},
    {"key": "govx", "label": "GovX ID Verification", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("id-shop.govx.com",),
     "replacement": "GovX ID Theme App Embed / Checkout UI Extension"},
    {"key": "nofraud", "label": "NoFraud Screening", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("services.nofraud.com",),
     "replacement": "NoFraud Web Pixel / App Embed"},
    {"key": "rakuten", "label": "Rakuten Advertising", "kind": "tracking_pixel", "risk": "HIGH",
     "patterns": ("tag.rmp.rakuten.com", "shopify.rakutenadvertising.io"),
     "replacement": "Rakuten Customer Events Web Pixel"},
    {"key": "rise_ai", "label": "Rise.ai Gift Cards & Loyalty", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("str.rise-ai.com", "strn.rise-ai.com"),
     "replacement": "Rise.ai Theme App Embed / App Proxy"},
    {"key": "useamp_backinstock", "label": "AMP Back in Stock", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("backinstock.useamp.com",),
     "replacement": "AMP Back in Stock Theme App Embed"},
    {"key": "riskified", "label": "Riskified Fraud Beacon", "kind": "ui_or_analytics", "risk": "HIGH",
     "patterns": ("beacon.riskified.com",),
     "replacement": "Riskified Customer Events Web Pixel / Checkout integration"},
    {"key": "pepperjam", "label": "Pepperjam / Ascend Affiliate", "kind": "tracking_pixel", "risk": "HIGH",
     "patterns": ("container.pepperjam.com",),
     "replacement": "Pepperjam / Ascend Customer Events Web Pixel"},
    {"key": "automizely", "label": "Automizely / AfterShip Widgets", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("widgets.automizely.com",),
     "replacement": "AfterShip / Automizely Theme App Embed"},
    {"key": "social_snowball", "label": "Social Snowball Affiliate", "kind": "tracking_pixel", "risk": "HIGH",
     "patterns": ("api.socialsnowball.io",),
     "replacement": "Social Snowball Customer Events Web Pixel"},
    {"key": "trustpilot", "label": "Trustpilot Widget", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("ecommplugins-scripts.trustpilot.com", "ecommplugins-trustboxsettings.trustpilot.com"),
     "replacement": "Trustpilot Theme App Embed / TrustBox block"},
    {"key": "shareasale", "label": "ShareASale Affiliate", "kind": "tracking_pixel", "risk": "HIGH",
     "patterns": ("static.shareasale.com",),
     "replacement": "ShareASale / Awin Customer Events Web Pixel"},
    {"key": "route", "label": "Route Package Protection", "kind": "ui_widget", "risk": "HIGH",
     "patterns": ("shopify-widget.route.com",),
     "replacement": "Route Theme App Embed / Checkout UI Extension"},
)


class SSRFError(ValueError):
    """Raised when a URL fails public HTTPS safety validation."""


def _is_public_ip(addr: str) -> bool:
    ip = ipaddress.ip_address(addr)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_https_url(raw: str) -> str:
    candidate = (raw or "").strip()
    if not candidate:
        raise SSRFError("URL is empty")
    if "://" not in candidate:
        candidate = f"https://{candidate}"
    parsed = urllib.parse.urlsplit(candidate)
    if parsed.scheme.lower() != "https":
        raise SSRFError(f"Only https:// URLs are allowed (got {parsed.scheme!r})")
    if parsed.username or parsed.password:
        raise SSRFError("Embedded credentials in URL are blocked")
    if parsed.port not in (None, 443):
        raise SSRFError(f"Non-443 port blocked ({parsed.port})")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or "." not in host or host in ("localhost",):
        raise SSRFError(f"Invalid public hostname: {host!r}")
    try:
        ipaddress.ip_address(host)
        if not _is_public_ip(host):
            raise SSRFError(f"Non-public IP blocked: {host}")
    except ValueError:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        if not infos:
            raise SSRFError(f"DNS resolution failed for {host}")
        for info in infos:
            sockaddr = info[4][0]
            if not _is_public_ip(sockaddr):
                raise SSRFError(f"Hostname resolves to non-public IP: {sockaddr}")
    return urllib.parse.urlunsplit(("https", host, parsed.path or "/", parsed.query, ""))


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        target = urllib.parse.urljoin(req.full_url, newurl)
        safe = validate_public_https_url(target)
        return super().redirect_request(req, fp, code, msg, headers, safe)


def fetch_public_html(raw_url: str) -> tuple[str, str]:
    safe_url = validate_public_https_url(raw_url)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(safe_url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with opener.open(req, timeout=TIMEOUT_S) as resp:
        final_url = validate_public_https_url(resp.geturl())
        body = resp.read(MAX_BYTES)
    return final_url, body.decode("utf-8", errors="replace")


def _unescape_js_url(val: str) -> str:
    url = val.replace(r"\/", "/").strip()
    if url.startswith("//"):
        return f"https:{url}"
    return url


def _classify(target: str) -> dict[str, Any]:
    low = target.lower()
    for vendor in VENDOR_CATALOG:
        if any(p in low for p in vendor["patterns"]):
            return vendor
    return {
        "key": "unknown_scripttag",
        "label": "Third-Party Shopify App ScriptTag",
        "kind": "ui_widget",
        "risk": "HIGH",
        "replacement": "Check vendor docs: migrate tracking to Web Pixel or UI widget to Theme App Embed",
    }


def analyze_html(html_text: str, final_url: str, *, today: dt.date | None = None) -> dict[str, Any]:
    today = today or dt.date.today()
    low = html_text.lower()
    domain = (urllib.parse.urlsplit(final_url).hostname or "").lower()
    shop_match = _SHOPIFY_SHOP_RE.search(html_text)
    myshopify = shop_match.group(1) if shop_match else None
    signals = sum(
        1
        for flag in (
            "cdn.shopify.com" in low,
            "shopify.theme" in low or "window.shopify" in low,
            "shopify-section" in low,
            "asyncload" in low,
            bool(myshopify),
        )
        if flag
    )
    is_shopify = signals >= 2 or bool(myshopify)

    findings: list[dict[str, str]] = []
    seen: set[str] = set()
    asyncload_count = 0

    for block in _ASYNCLOAD_URLS_RE.finditer(html_text):
        for qm in _QUOTED_URL_RE.finditer(block.group(1)):
            url = _unescape_js_url(qm.group(1) or qm.group(2))
            if not url or url in seen:
                continue
            seen.add(url)
            asyncload_count += 1
            v = _classify(url)
            findings.append({
                "source": "asyncload_scripttag",
                "vendorKey": v["key"],
                "vendor": v["label"],
                "kind": v["kind"],
                "risk": v["risk"],
                "target": url,
                "replacement": v["replacement"],
            })

    for sm in _SCRIPT_SRC_RE.finditer(html_text):
        src = _unescape_js_url(sm.group(2))
        if not src or src in seen or "cdn.shopify.com" in src.lower():
            continue
        if domain and urllib.parse.urlsplit(src).hostname == domain:
            continue
        v = _classify(src)
        if v["key"] == "unknown_scripttag":
            continue
        seen.add(src)
        findings.append({
            "source": "script_src",
            "vendorKey": v["key"],
            "vendor": v["label"],
            "kind": v["kind"],
            "risk": "CRITICAL" if v["kind"] == "tracking_pixel" else "MODERATE",
            "target": src,
            "replacement": v["replacement"],
        })

    inline_blob = "\n".join(m.group(1) for m in _INLINE_SCRIPT_RE.finditer(html_text)).lower()
    present_keys = {f["vendorKey"] for f in findings}
    for vendor in VENDOR_CATALOG:
        if vendor["key"] in present_keys or vendor["kind"] not in ("tracking_pixel", "hybrid_tracking"):
            continue
        if any(p in inline_blob for p in vendor["patterns"]):
            findings.append({
                "source": "inline_legacy",
                "vendorKey": vendor["key"],
                "vendor": vendor["label"],
                "kind": vendor["kind"],
                "risk": "CRITICAL" if vendor["kind"] == "tracking_pixel" else "MODERATE",
                "target": f"Inline theme snippet ({vendor['patterns'][0]})",
                "replacement": vendor["replacement"],
            })

    pixel_ids: dict[str, str] = {}
    for key, pat in (
        ("meta_pixel", _META_ID_RE),
        ("ga4", _GA4_ID_RE),
        ("gads", _GADS_ID_RE),
        ("gtm", _GTM_ID_RE),
        ("tiktok_pixel", _TIKTOK_ID_RE),
        ("klaviyo", _KLAVIYO_ID_RE),
    ):
        m = pat.search(html_text)
        if m:
            pixel_ids[key] = m.group(1)

    critical = sum(1 for f in findings if f["risk"] == "CRITICAL")
    high = sum(1 for f in findings if f["risk"] == "HIGH")
    moderate = sum(1 for f in findings if f["risk"] == "MODERATE")
    tracking = sum(1 for f in findings if f["kind"] in ("tracking_pixel", "hybrid_tracking"))
    ui_widgets = sum(1 for f in findings if f["kind"] in ("ui_widget", "ui_or_analytics"))
    score = max(0, min(100, 100 - (critical * 24 + high * 12 + moderate * 6)))

    if not is_shopify:
        grade, status = "N/A", "NON_SHOPIFY"
    elif critical > 0 or asyncload_count >= 3:
        grade, status = ("F" if score < 40 else "D"), "RED"
    elif high > 0 or moderate > 0:
        grade, status = ("C" if score < 80 else "B"), "AMBER"
    else:
        grade, status = "A", "GREEN"

    return {
        "domain": domain,
        "finalUrl": final_url,
        "myshopifyDomain": myshopify,
        "isShopifyStore": is_shopify,
        "cutoffDate": CUTOFF_DATE.isoformat(),
        "daysRemaining": max(0, (CUTOFF_DATE - today).days),
        "score": score,
        "grade": grade,
        "status": status,
        "counts": {
            "total": len(findings),
            "asyncLoadScriptTags": asyncload_count,
            "critical": critical,
            "high": high,
            "moderate": moderate,
            "trackingPixels": tracking,
            "uiWidgets": ui_widgets,
        },
        "detectedPixelIds": pixel_ids,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan Shopify storefront for legacy ScriptTags (Mar 1, 2027 cutoff).")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="Public HTTPS Shopify storefront URL or domain")
    src.add_argument("--html-file", help="Offline HTML file to scan (zero network egress)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 when legacy findings exist")
    args = parser.parse_args(argv)

    if args.html_file:
        with open(args.html_file, "r", encoding="utf-8", errors="replace") as fh:
            html_text = fh.read(MAX_BYTES)
        result = analyze_html(html_text, f"https://local-snapshot.invalid/{args.html_file}")
    else:
        final_url, html_text = fetch_public_html(args.url)
        result = analyze_html(html_text, final_url)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        c = result["counts"]
        print(f"Store: {result['domain']} | Shopify: {result['isShopifyStore']} | Grade: {result['grade']} ({result['status']})")
        print(f"Days until 2027-03-01 cutoff: {result['daysRemaining']} | asyncLoad ScriptTags: {c['asyncLoadScriptTags']} | Tracking: {c['trackingPixels']} | UI Widgets: {c['uiWidgets']}")
        if result["detectedPixelIds"]:
            print(f"Detected Pixel IDs: {result['detectedPixelIds']}")
        for f in result["findings"]:
            print(f"  [{f['risk']}] {f['vendor']} ({f['source']}): {f['target']}")
            print(f"         -> {f['replacement']}")

    if args.fail_on_findings and result["counts"]["total"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SSRFError as exc:
        print(f"SSRF_BLOCKED: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except urllib.error.URLError as exc:
        print(f"FETCH_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(3)
