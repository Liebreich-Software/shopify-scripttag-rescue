# The March 1, 2027 Shopify ScriptTag Extinction Index

**Empirical Snapshot (`2026-12-30` · 61 days before Shopify's March 1, 2027 `ScriptTag` shutdown)**  
*Read-only public storefront SSR HTML study · Anonymized merchants (`SHOP-001`–`SHOP-077`) · Zero merchant defamation · Zero CAPTCHA/bot bypass*

---

## Executive Summary

On **October 1, 2026**, Shopify froze `scriptTagCreate` and `scriptTagUpdate` across API versions. On **March 1, 2027**, legacy `asyncLoad` `ScriptTag` injection stops running on storefronts.

To measure real-world readiness **61 days before cutoff**, we politely probed **545 public DTC brand candidates** across 13 retail categories and 6 regions (US, UK, CA, AU, EU, DE) using our Apache-2.0 / SSRF-hardened read-only scanner ([`Liebreich-Software/shopify-scripttag-rescue`](https://github.com/Liebreich-Software/shopify-scripttag-rescue) + 29-vendor catalog):

- **`84.4%` (`65 / 77`, 95% Wilson CI `74.7%–90.9%`)** of confirmed live SSR Shopify storefronts still emit **`>= 1` legacy `asyncLoad` ScriptTag** (`var urls = [...]`) in initial homepage HTML.
- **`428` total `asyncLoad` ScriptTag instances** were observed across those 65 exposed stores (**`6.58` tags per exposed store**).
- **The Dual-Stack Blindspot (`65 / 65 = 100.0%`):** Every single store still shipping legacy `asyncLoad` ScriptTags **already loads `web-pixels-manager` / `trekkie`** (`71 / 77 = 92.2%` overall). Teams see Web Pixels firing in Admin and assume migration is complete, while **6.6 legacy `asyncLoad` ScriptTags per store** continue riding along silently.
- **`100.0%` (`77 / 77`, 95% CI `95.2%–100.0%`)** showed at least one legacy tracking/widget signal across *all* surfaces (`asyncLoad`, external `<script src>`, or inline pixel snippets).
- **Grade distribution (confirmed SSR Shopify stores, `N=77`):** `A: 0`, `B: 4`, `C: 4`, `D: 16`, `F: 53`.

---

## Sampling Funnel & Ethics

| Stage | Count | Share of Seeds | Handling |
| :--- | ---: | ---: | :--- |
| Unique public DTC brand candidates | 545 | 100.0% | Diverse US/UK/CA/AU/EU/DE retail list |
| Cleanly skipped (`403` / `429` / `503` / bot challenge) | 317 | 58.2% | **Never bypassed** (zero CAPTCHA/anti-bot evasion) |
| Non-Shopify or headless Hydrogen/Oxygen | 120 | 22.0% | `<2` classic Liquid Shopify SSR signals |
| Network error or timeout (`6.0s` cap) | 23 | 4.2% | Skipped cleanly |
| HTTP error or empty body (`<400 B`) | 8 | 1.5% | Skipped cleanly |
| **Confirmed live SSR Shopify storefronts (`N`)** | **77** | **14.1%** | Complete initial SSR HTML analyzed |

*Pacing & safety:* Max 2 concurrent requests with a `0.55s` floor per worker (`~1.5–2 req/s` across distinct hosts), each domain fetched at most once, `1.5 MB` streaming cap, DNS-pinned SSRF protection, zero cookies, zero credentials, transparent User-Agent. Public dataset contains **only anonymized IDs (`SHOP-001`–`SHOP-077`)** and third-party vendor/CDN hostnames.

---

## Exposure by Region & Category

### By Region
| Region | Confirmed SSR Stores | With `asyncLoad` ScriptTags | Exposure % |
| :--- | ---: | ---: | ---: |
| US | 52 | 47 | 90.4% |
| DE | 9 | 6 | 66.7% |
| UK | 8 | 6 | 75.0% |
| EU (ex-DE) | 4 | 2 | 50.0% |
| CA | 3 | 3 | 100.0% |
| AU | 1 | 1 | 100.0% |

### By Retail Category (Top 9, `n >= 4`)
| Category | Confirmed SSR Stores | With `asyncLoad` ScriptTags | Exposure % |
| :--- | ---: | ---: | ---: |
| Apparel | 22 | 15 | 68.2% |
| Food & Beverage | 9 | 6 | 66.7% |
| Footwear | 9 | 9 | 100.0% |
| Beauty & Skincare | 7 | 7 | 100.0% |
| Home & Kitchen | 7 | 7 | 100.0% |
| Jewelry & Watches | 5 | 5 | 100.0% |
| Tech & Accessories | 5 | 5 | 100.0% |
| Fitness | 4 | 3 | 75.0% |
| Outdoor | 4 | 3 | 75.0% |

*(Small strata: Stationery `2/2`, Eyewear `1/1`, Kids `1/1`, Pets `1/1`. High-n strata drive headline conclusions; treat single-store strata descriptively.)*

---

## Vendor Survival Table — Matched Catalog (`N = 77`)

### Inside `asyncLoad` (`var urls = [...]`) — Direct March 1, 2027 Kill Surface
| App / Vendor | `asyncLoad` Stores | % (`N=77`) | 95% Wilson CI | Any Legacy Surface | Risk | Recommended Migration Path |
| :--- | ---: | ---: | :---: | ---: | :--- | :--- |
| Attentive SMS & Onsite Tag | 17 | 22.1% | 14.3%–32.5% | 19 (24.7%) | MODERATE | Customer Events Web Pixel / Theme App Embed |
| Gorgias Chat Widget | 15 | 19.5% | 12.2%–29.7% | 25 (32.5%) | HIGH | Theme App Embed (UI widgets need DOM access) |
| Yotpo Reviews / Loyalty | 11 | 14.3% | 8.2%–23.8% | 20 (26.0%) | MODERATE | Theme App Embed |
| Recharge Subscriptions | 9 | 11.7% | 6.3%–20.7% | 10 (13.0%) | HIGH | Theme App Embed / App Proxy |
| Rebuy Smart Cart / Upsell | 7 | 9.1% | 4.5%–17.6% | 15 (19.5%) | HIGH | Theme App Embed |
| Klaviyo Onsite / Tracking | 6 | 7.8% | 3.6%–16.0% | 58 (75.3%) | MODERATE | Official Shopify App Embed + Web Pixel |
| Signifyd Fraud Protection | 4 | 5.2% | 2.0%–12.6% | 4 (5.2%) | HIGH | Official Shopify App / Web Pixel |

### Notable Tracking Pixels Observed Outside `asyncLoad` (Legacy `<script src>` / Inline Theme Snippets)
| Vendor | Any Legacy Surface Stores | % (`N=77`) | Risk | Migration Path |
| :--- | ---: | ---: | :--- | :--- |
| Google Ads / GA4 / GTM | 40 | 51.9% | CRITICAL | Google & YouTube App or Consent-Gated Web Pixel |
| Microsoft Advertising UET | 15 | 19.5% | CRITICAL | Customer Events Web Pixel |
| Meta / Facebook Pixel | 12 | 15.6% | CRITICAL | Meta Sales Channel / Web Pixel + CAPI |
| Pinterest Tag | 7 | 9.1% | CRITICAL | Pinterest App / Web Pixel |

*(Note: Zero `asyncLoad` hits for GA4/Meta/UET/Pinterest does **not** mean zero migration work — legacy inline theme scripts still need Consent Mode v2 + Web Pixel sandboxing for checkout/Thank-You parity.)*

---

## Top Uncataloged Third-Party Hosts Inside `asyncLoad` (`var urls = [...]`)

Every host below appeared **literally inside Shopify's `var urls = [...]` `asyncLoad` loader** across `N = 77` confirmed SSR storefronts, outside our initial 29-vendor signature catalog (raw hostnames preserved without unverified attribution):

| Rank | Hostname inside `asyncLoad` | Stores | % (`N=77`) | Spot-Check / Ecosystem Note |
| ---: | :--- | ---: | ---: | :--- |
| 1 | `cdn.shopify.com` | 37 | 48.1% | App/merchant-hosted legacy JS via `/proxy/` or `/s/files/...?shop=` (not core Shopify checkout) |
| 2 | `media.9gtb.com` | 15 | 19.5% | Uncataloged third-party loader (`loader.js?g_cvt_id=...` observed on spot-check) |
| 3 | `crossborder-integration.global-e.com` | 13 | 16.9% | Global-e cross-border integration |
| 4 | `s3.eu-west-1.amazonaws.com` | 12 | 15.6% | Spot-check included `production-klarna-il-shopify-osm`; other tenants may share S3 host |
| 5 | `dr4qe3ddw9y32.cloudfront.net` | 12 | 15.6% | Uncataloged CloudFront distribution |
| 6 | `id-shop.govx.com` | 8 | 10.4% | GovX ID discount verification |
| 7 | `unpkg.com` | 7 | 9.1% | Generic npm CDN loaded via `asyncLoad` |
| 8 | `services.nofraud.com` | 7 | 9.1% | NoFraud fraud screening |
| 9 | `tag.rmp.rakuten.com` | 7 | 9.1% | Rakuten Advertising tracking |
| 10 | `str.rise-ai.com` / `strn.rise-ai.com` | 7 | 9.1% | Rise.ai gift cards & loyalty |
| 11 | `intg.snapchat.com` | 6 | 7.8% | Snapchat pixel integration (outside prior `sc-static.net` pattern) |
| 12 | `backinstock.useamp.com` | 6 | 7.8% | AMP Back in Stock |
| 13 | `beacon.riskified.com` | 5 | 6.5% | Riskified fraud beacon |
| 14 | `container.pepperjam.com` | 5 | 6.5% | Pepperjam / Ascend affiliate tag |
| 15 | `pc-quiz.s3.us-east-2.amazonaws.com` | 5 | 6.5% | Uncataloged S3 quiz asset |
| 16 | `widgets.automizely.com` | 5 | 6.5% | Automizely / AfterShip widgets |
| 17 | `shopify.rakutenadvertising.io` | 4 | 5.2% | Rakuten Advertising Shopify integration |
| 18 | `static-resources.botnot.io` | 4 | 5.2% | BotNot |
| 19 | `storage.googleapis.com` | 4 | 5.2% | Generic GCS bucket |
| 20 | `api.socialsnowball.io` | 4 | 5.2% | Social Snowball affiliate |
| 21 | `ecommplugins-scripts.trustpilot.com` | 4 | 5.2% | Trustpilot widget script |
| 22 | `static.shareasale.com` | 4 | 5.2% | ShareASale affiliate tracking |
| 23 | `shopify-widget.route.com` | 4 | 5.2% | Route package protection widget |

---

## Limitations & Methodology Honesty

1. **Initial SSR homepage HTML only:** No headless JS execution, no authenticated cart/checkout/Thank-You pages, no Shopify Admin `ScriptTag` API reads.
2. **Survivorship / bot-wall selection:** `317 / 545` (`58.2%`) candidates returned `403`/`429`/`503` or bot-challenge pages and were strictly skipped — results apply to publicly readable SSR Shopify storefronts, not Cloudflare-gated stores.
3. **Headless exclusion:** Hydrogen/Oxygen storefronts do not emit classic Liquid `asyncLoad` loaders and fall into `non_shopify_or_headless`.
4. **Catalog gap discovered empirically:** `cdn.shopify.com` proxied scripts plus `global-e`, `govx`, `nofraud`, `rakuten`, `rise-ai`, `intg.snapchat.com`, `useamp`, `riskified`, `pepperjam`, `automizely`, `socialsnowball`, `trustpilot`, `shareasale`, and `route` should be added to open-source `ScriptTag` rescue catalogs (`shopify-scripttag-rescue` PR follow-up!).
5. **No legal advice / no merchant claim:** Presence of a URL inside `var urls = [...]` proves legacy `asyncLoad` delivery on `2026-12-30`; vendors may already offer a Web Pixel / Theme App Embed migration path that individual stores have not yet toggled on.

---

## Reproducible Artifacts & SHA-256 Receipts

- Scanner script: [`scan_index_public.py`](scan_index_public.py) (caller-supplied `--domains-file` CSV; no merchant domains embedded)
- Public anonymized JSON (`SHOP-001`–`SHOP-077`): [`extinction_index_2027_public.json`](extinction_index_2027_public.json) (`48,395 B`, SHA-256 `ce556886fa87365c5d1038880b2ee17306920ea08ca5477e0b4c649fe187705f`)
- Vendor CSV: [`extinction_index_2027_vendors.csv`](extinction_index_2027_vendors.csv) (`3,048 B`, SHA-256 `a95db47b32072ea5c416fb976370b4f4f3a0288f354f8f11555b22d18087497f`)
- Apache-2.0 scanner & Web Pixel templates: [`github.com/Liebreich-Software/shopify-scripttag-rescue`](https://github.com/Liebreich-Software/shopify-scripttag-rescue)
- Hosted browser check (free, read-only): [`liebreichsoftware.com/tools/shopify-scripttag-rescue/`](https://liebreichsoftware.com/tools/shopify-scripttag-rescue/)

---

## Ready-to-Post External Distribution Hooks

### Show HN Draft
- **Title:** `Show HN: 84% of 77 public Shopify stores still load legacy ScriptTags (61 days to cutoff)`
- **First comment (transparent vendor disclosure):** Built an Apache-2.0 Python scanner (`github.com/Liebreich-Software/shopify-scripttag-rescue`) to test Shopify's March 1, 2027 `asyncLoad` ScriptTag deprecation against 545 public DTC brands (317 skipped at bot walls, 120 non-Shopify/headless, 77 confirmed SSR Shopify homepages). Result: 65/77 (84.4%, 95% CI 74.7%–90.9%) still inject 428 legacy `asyncLoad` tags (6.58/store) — and 65/65 *also* run `web-pixels-manager`, meaning teams migrated partially without removing old loaders. Anonymized dataset + vendor CDN list included; feedback welcome on missing vendor patterns.

### `r/ShopifyAppDev` / `r/shopify` Draft
- **Title:** `[Data] We scanned 77 readable SSR Shopify storefronts 61 days before the March 1, 2027 ScriptTag cutoff — 84.4% still run legacy asyncLoad (6.6 tags/store)`
- **Disclosure:** Maintained by Liebreich Software (Apache-2.0 scanner, optional hosted report). Merchants are anonymized; the goal is helping app devs and agencies audit `var urls = [...]` before March 1, 2027.
