// Shopify Customer Events Custom Web Pixel — Unified Multi-Vendor Router (Apache-2.0)
// Single consent-gated checkout_completed listener with deterministic orderId deduplication.

const CONFIG = {
  metaPixelId: "REPLACE_WITH_META_PIXEL_ID",
  ga4Id: "G-REPLACE_ME",
  googleAdsId: "AW-000000000",
  tiktokPixelId: "REPLACE_TIKTOK_PIXEL_ID",
  klaviyoCompanyId: "REPLACE_COMPANY_ID",
  collectorUrl: "",
};

const CONSENT = {
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
  analytics: Boolean(init.customerPrivacy?.analyticsProcessingAllowed),
  saleOfData: Boolean(init.customerPrivacy?.saleOfDataAllowed),
};

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
  CONSENT.analytics = Boolean(ev?.customerPrivacy?.analyticsProcessingAllowed);
  CONSENT.saleOfData = Boolean(ev?.customerPrivacy?.saleOfDataAllowed);
});

analytics.subscribe("checkout_completed", async (event) => {
  if (!CONSENT.marketing && !CONSENT.analytics) return;
  const checkout = event.data.checkout;
  const orderId = String(checkout?.order?.id || checkout?.token || event.id);
  const value = Number(checkout?.totalPrice?.amount || 0);
  const currency = checkout?.currencyCode || "EUR";
  const payload = {
    event_id: `purchase_${orderId}`,
    order_id: orderId,
    value,
    currency,
    consent: { ...CONSENT },
    destinations: {
      meta: CONSENT.marketing ? CONFIG.metaPixelId : null,
      ga4: CONSENT.analytics ? CONFIG.ga4Id : null,
      gads: CONSENT.marketing ? CONFIG.googleAdsId : null,
      tiktok: CONSENT.marketing ? CONFIG.tiktokPixelId : null,
      klaviyo: CONSENT.marketing || CONSENT.analytics ? CONFIG.klaviyoCompanyId : null,
    },
  };
  if (!CONFIG.collectorUrl) return;
  try {
    await fetch(CONFIG.collectorUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking
  }
});
