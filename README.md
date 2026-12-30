# Shopify ScriptTag Rescue (March 1, 2027 Cutoff)

Zero-dependency scanner, GitHub Action, and sandboxed **Customer Events Web Pixel** templates for migrating legacy Shopify `ScriptTag` integrations ahead of:

- **October 1, 2026:** `scriptTagCreate` / `scriptTagUpdate` frozen across Shopify API versions.
- **March 1, 2027:** Legacy `asyncLoad` ScriptTags stop injecting on storefronts.

> Need an instant browser report with tailored pixel IDs, CWE-1236-safe CSV inventory, and printable A4 client checklist? Try the free hosted scanner at **[liebreichsoftware.com/tools/shopify-scripttag-rescue/](https://liebreichsoftware.com/tools/shopify-scripttag-rescue/)**.

## March 1, 2027 Extinction Index (`2026-12-30` · 61 Days to Cutoff)

We politely scanned **545 public DTC brand candidates** (`317` cleanly skipped at bot walls, `120` non-Shopify/headless, **`N = 77` confirmed live SSR Shopify storefronts**):
- **`84.4%` (`65 / 77`, 95% Wilson CI `74.7%–90.9%`)** still ship **`>= 1` legacy `asyncLoad` ScriptTag** (`428` instances, `6.58` tags/exposed store).
- **Dual-Stack Blindspot:** **`65 / 65` (`100.0%`)** of exposed stores already load `web-pixels-manager` / `trekkie`.
- Full anonymized dataset (`SHOP-001`–`SHOP-077`), vendor CSV, and standalone `--domains-file` runner: **[`data/extinction-index-2027/`](data/extinction-index-2027/)** · Release **[`v2.1.0`](https://github.com/Liebreich-Software/shopify-scripttag-rescue/releases/tag/v2.1.0)**.

## Quickstart (Zero Dependencies — Python 3.10+ Stdlib)

```bash
# Scan any public Shopify storefront (read-only HTTPS GET, SSRF-hardened)
python3 scanner/scan_scripttags.py --url your-store.myshopify.com

# Offline scan on a saved HTML snapshot (zero network egress)
python3 scanner/scan_scripttags.py --html-file snapshot.html --json --fail-on-findings
```

## GitHub Action

```yaml
- uses: Liebreich-Software/shopify-scripttag-rescue@main
  with:
    url: your-store.myshopify.com
    fail_on_findings: "true"
```

## Customer Events Web Pixel Templates (Web Worker Safe)

Shopify Custom Pixels execute inside a strict Web Worker **with no DOM (`window.document`) access**:

- **Tracking pixels** -> paste into *Shopify Admin -> Settings -> Customer events -> Add custom pixel* (set Customer privacy: **Required**).
- **UI widgets** (chat, reviews, popups, search) -> **do NOT** paste into Customer Events; migrate to the vendor's **Theme App Embed**.

Included Apache-2.0 templates in [`templates/customer-events/`](templates/customer-events/):

- `meta-pixel-capi-dedup.js` — `checkout_completed` + deterministic `order_id` deduplication for Meta Pixel / CAPI (with COD note).
- `ga4-consent-mode-v2.js` — fail-closed Consent Mode v2 (`init.customerPrivacy` + `visitorConsentCollected`), never emits granted defaults after a decline.
- `google-ads-enhanced.js` — conversion payload with `ad_user_data` / `ad_personalization` consent mapping.
- `tiktok-complete-payment.js` — `CompletePayment` with `tt_<orderId>` deduplication.
- `klaviyo-checkout-events.js` — `Placed Order` tracking (keep Klaviyo Theme App Embed for onsite forms).
- `multi-vendor-combined.js` — single consent-gated listener routing all destinations.

## Hosted Scanner & Optional Migration Pack

- Free read-only web scanner (EN/DE, zero data stored): **[liebreichsoftware.com/tools/shopify-scripttag-rescue/](https://liebreichsoftware.com/tools/shopify-scripttag-rescue/)**
- Optional one-time tailored Migration Pack ZIP (€49 final price, Steuerbefreiung für Kleinunternehmer gemäß § 19 UStG.) & Multi-Store Drift Monitor (€19/mo) are offered directly on the hosted page.
- **Air-Gapped Self-Host Docker Kit (`€490/yr` Single · `€1,490/yr` Agency, Steuerbefreiung für Kleinunternehmer gemäß § 19 UStG.):** [Liebreich-Software/liebreich-selfhost-kit](https://github.com/Liebreich-Software/liebreich-selfhost-kit) (bundles offline ScriptTag Rescue + German KoSIT v1.6.3 E-Rechnung validator).

## Verification

```bash
for f in templates/customer-events/*.js; do node --check "$f"; done
python3 -m unittest discover -s tests -v
```

## License

[Apache-2.0](LICENSE) — © 2026 Liebreich Software.
