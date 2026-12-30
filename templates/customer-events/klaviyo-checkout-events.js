// Shopify Customer Events Custom Web Pixel — Klaviyo Checkout Events (Apache-2.0)
// Note: onsite popup forms still require the Klaviyo Theme App Embed (no DOM in Worker sandbox).

const KLAVIYO_COMPANY_ID = "REPLACE_COMPANY_ID";
const COLLECTOR_URL = "";

const CONSENT = {
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
  analytics: Boolean(init.customerPrivacy?.analyticsProcessingAllowed),
};

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
  CONSENT.analytics = Boolean(ev?.customerPrivacy?.analyticsProcessingAllowed);
});

analytics.subscribe("checkout_completed", async (event) => {
  if (!CONSENT.marketing && !CONSENT.analytics) return;
  if (!COLLECTOR_URL) return;
  const checkout = event.data.checkout;
  const orderId = String(checkout?.order?.id || checkout?.token || event.id);
  try {
    await fetch(COLLECTOR_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        company_id: KLAVIYO_COMPANY_ID,
        metric: "Placed Order",
        unique_id: `kl_${orderId}`,
        value: Number(checkout?.totalPrice?.amount || 0),
        currency: checkout?.currencyCode || "EUR",
      }),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking
  }
});
