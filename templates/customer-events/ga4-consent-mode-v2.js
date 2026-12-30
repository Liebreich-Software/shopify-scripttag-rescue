// Shopify Customer Events Custom Web Pixel — GA4 + Consent Mode v2 (Apache-2.0)
// Fail-closed consent: never emits granted defaults on reload after a visitor declines.

const GA4_MEASUREMENT_ID = "G-REPLACE_ME";
const COLLECTOR_URL = ""; // Optional: server-side sGTM / Measurement Protocol proxy

const CONSENT = {
  analytics: Boolean(init.customerPrivacy?.analyticsProcessingAllowed),
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
  saleOfData: Boolean(init.customerPrivacy?.saleOfDataAllowed),
};

function consentModeV2State() {
  return {
    analytics_storage: CONSENT.analytics ? "granted" : "denied",
    ad_storage: CONSENT.marketing ? "granted" : "denied",
    ad_user_data: CONSENT.marketing && CONSENT.saleOfData ? "granted" : "denied",
    ad_personalization: CONSENT.marketing && CONSENT.saleOfData ? "granted" : "denied",
  };
}

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.analytics = Boolean(ev?.customerPrivacy?.analyticsProcessingAllowed);
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
  CONSENT.saleOfData = Boolean(ev?.customerPrivacy?.saleOfDataAllowed);
});

async function emit(name, params) {
  if (!CONSENT.analytics) return;
  if (!COLLECTOR_URL) return;
  try {
    await fetch(COLLECTOR_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        measurement_id: GA4_MEASUREMENT_ID,
        consent: consentModeV2State(),
        event: name,
        params,
      }),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking
  }
}

analytics.subscribe("checkout_completed", (event) => {
  if (!CONSENT.analytics) return;
  const checkout = event.data.checkout;
  const transactionId = String(checkout?.order?.id || checkout?.token || event.id);
  emit("purchase", {
    transaction_id: transactionId,
    value: Number(checkout?.totalPrice?.amount || 0),
    currency: checkout?.currencyCode || "EUR",
    items: (checkout?.lineItems || []).map((li) => ({
      item_id: String(li.variant?.sku || li.variant?.id || ""),
      item_name: String(li.title || ""),
      quantity: Number(li.quantity || 1),
      price: Number(li.variant?.price?.amount || 0),
    })),
  });
});
