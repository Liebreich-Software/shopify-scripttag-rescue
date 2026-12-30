// Shopify Customer Events Custom Web Pixel — Meta Pixel + CAPI Deduplication (Apache-2.0)
// Runs inside Shopify's sandboxed Web Worker: ZERO window.document / DOM calls.
// Fail-closed consent via init.customerPrivacy + live visitorConsentCollected updates.

const PIXEL_ID = "REPLACE_WITH_META_PIXEL_ID";
const CAPI_COLLECTOR_URL = ""; // Optional: your server-side Meta CAPI collector endpoint

const CONSENT = {
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
  analytics: Boolean(init.customerPrivacy?.analyticsProcessingAllowed),
};

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
  CONSENT.analytics = Boolean(ev?.customerPrivacy?.analyticsProcessingAllowed);
});

function buildEventId(prefix, uniqueKey) {
  return `${prefix}_${String(uniqueKey || Date.now())}`;
}

async function sendToCollector(payload) {
  if (!CAPI_COLLECTOR_URL || !CONSENT.marketing) return;
  try {
    await fetch(CAPI_COLLECTOR_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking in checkout sandbox
  }
}

analytics.subscribe("page_viewed", (event) => {
  if (!CONSENT.marketing) return;
  sendToCollector({
    pixel_id: PIXEL_ID,
    event_name: "PageView",
    event_id: buildEventId("pv", event.id),
    event_time: Math.floor(Date.parse(event.timestamp) / 1000),
  });
});

analytics.subscribe("checkout_completed", (event) => {
  if (!CONSENT.marketing) return;
  const checkout = event.data.checkout;
  const orderId = checkout?.order?.id || checkout?.token || event.id;
  // Deterministic event_id matches server-side Meta CAPI `orders/create` / `orders/paid` webhook.
  // Note: for Cash-on-Delivery (COD) stores, treat browser Purchase as order-placed;
  // send confirmed paid revenue server-side from Shopify's `orders/paid` webhook.
  sendToCollector({
    pixel_id: PIXEL_ID,
    event_name: "Purchase",
    event_id: buildEventId("purchase", orderId),
    event_time: Math.floor(Date.parse(event.timestamp) / 1000),
    custom_data: {
      currency: checkout?.currencyCode || "USD",
      value: Number(checkout?.totalPrice?.amount || 0),
      order_id: String(orderId),
      content_ids: (checkout?.lineItems || []).map((li) => String(li.variant?.id || li.id || "")),
    },
  });
});
