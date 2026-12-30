#!/usr/bin/env python3
"""Reproducible anonymized runner for the Shopify ScriptTag Extinction Index (Apache-2.0).

Accepts a caller-supplied CSV (`domain,category,region`) via `--domains-file`.
No merchant domains or internal paths are embedded in this repository.
Strictly read-only public HTTPS GET via `scanner/scan_scripttags.py` (zero cookies,
zero CAPTCHA/anti-bot bypass, polite spacing between requests).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import sys
import time
import urllib.parse
from collections import Counter
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scanner"))

import scan_scripttags as sc  # noqa: E402


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4 * n)) / n)) / denom
    return (max(0.0, center - half) * 100.0, min(1.0, center + half) * 100.0)


def is_bot_challenge(body: str, status: int) -> bool:
    if status in (403, 429, 503):
        return True
    low = body[:12000].lower()
    markers = (
        "cf-browser-verification",
        "challenge-platform",
        "just a moment...",
        "verify you are human",
        "px-captcha",
        "attention required! | cloudflare",
        "ddos-guard",
        "enable javascript and cookies to continue",
    )
    return any(m in low for m in markers)


def load_domains(path: pathlib.Path) -> list[tuple[str, str, str]]:
    seen: set[str] = set()
    rows: list[tuple[str, str, str]] = []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            dom = (row.get("domain") or "").strip().lower().removeprefix("www.")
            if not dom or dom in seen:
                continue
            seen.add(dom)
            rows.append((dom, (row.get("category") or "Other").strip(), (row.get("region") or "GLOBAL").strip()))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Run an anonymized Shopify ScriptTag Extinction Index scan.")
    ap.add_argument("--domains-file", type=pathlib.Path, required=True, help="CSV with header: domain,category,region")
    ap.add_argument("--out-json", type=pathlib.Path, default=pathlib.Path("extinction_index_public.json"))
    ap.add_argument("--delay", type=float, default=0.6, help="Polite minimum seconds between requests (default: 0.6)")
    args = ap.parse_args()

    seeds = load_domains(args.domains_file)
    today = dt.date.today()
    outcomes: Counter[str] = Counter()
    async_vendors: Counter[str] = Counter()
    unknown_hosts: Counter[str] = Counter()
    records: list[dict[str, Any]] = []
    anon_idx = 0

    for domain, category, region in seeds:
        t0 = time.monotonic()
        url = f"https://{domain}/"
        try:
            html_text, final_url = sc.fetch_public_html(url)
            if is_bot_challenge(html_text, 200) or len(html_text) < 400:
                outcomes["blocked_challenge"] += 1
            else:
                res = sc.analyze_html(html_text, final_url, today=today)
                if not res["isShopifyStore"]:
                    outcomes["non_shopify_or_headless"] += 1
                else:
                    outcomes["shopify_ssr"] += 1
                    anon_idx += 1
                    async_items = [f for f in res["findings"] if f["source"] == "asyncload_scripttag"]
                    for vk in sorted({f["vendorKey"] for f in async_items}):
                        async_vendors[vk] += 1
                    for f in async_items:
                        if f["vendorKey"] == "unknown_scripttag" and f["target"].startswith("http"):
                            h = (urllib.parse.urlsplit(f["target"]).hostname or "").lower()
                            if h:
                                unknown_hosts[h] += 1
                    records.append({
                        "id": f"SHOP-{anon_idx:03d}",
                        "category": category,
                        "region": region,
                        "asyncLoadCount": int(res["counts"]["asyncLoadScriptTags"]),
                        "grade": res["grade"],
                    })
        except Exception as exc:
            msg = str(exc)
            if any(code in msg for code in ("403", "429", "503")):
                outcomes["blocked_challenge"] += 1
            else:
                outcomes["network_or_error"] += 1
        dt_s = time.monotonic() - t0
        if dt_s < args.delay:
            time.sleep(args.delay - dt_s)

    n_shop = outcomes["shopify_ssr"]
    n_async = sum(1 for r in records if r["asyncLoadCount"] > 0)
    lo, hi = wilson_ci(n_async, n_shop)
    out = {
        "scanDateUtc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "cutoffDate": "2027-03-01",
        "funnel": {"uniqueSeedCandidates": len(seeds), "outcomes": dict(outcomes), "confirmedShopifySsr": n_shop},
        "headlines": {
            "storesWithAsyncLoadScriptTags": n_async,
            "asyncLoadExposurePct": round(100.0 * n_async / n_shop, 1) if n_shop else 0.0,
            "asyncLoadCi95Pct": [round(lo, 1), round(hi, 1)],
        },
        "asyncLoadVendorCounts": dict(async_vendors.most_common()),
        "topUncatalogedAsyncLoadHosts": [{"host": h, "storeCount": c} for h, c in unknown_hosts.most_common(25)],
        "anonymizedRecords": records,
    }
    args.out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.out_json} (confirmedShopifySsr={n_shop}, withAsyncLoad={n_async})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
