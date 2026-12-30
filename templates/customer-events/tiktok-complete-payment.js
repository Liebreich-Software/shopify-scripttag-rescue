// Shopify Customer Events Custom Web Pixel — TikTok CompletePayment (Apache-2.0)

const TIKTOK_PIXEL_ID = "REPLACE_TIKTOK_PIXEL_ID";
const COLLECTOR_URL = "";

const CONSENT = {
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
};

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
});

analytics.subscribe("checkout_completed", async (event) => {
  if (!CONSENT.marketing || !COLLECTOR_URL) return;
  const checkout = event.data.checkout;
  const orderId = String(checkout?.order?.id || checkout?.token || event.id);
  try {
    await fetch(COLLECTOR_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pixel_code: TIKTOK_PIXEL_ID,
        event: "CompletePayment",
        event_id: `tt_${orderId}`,
        properties: {
          currency: checkout?.currencyCode || "USD",
          value: Number(checkout?.totalPrice?.amount || 0),
          contents: (checkout?.lineItems || []).map((li) => ({
            content_id: String(li.variant?.id || ""),
            content_name: String(li.title || ""),
            quantity: Number(li.quantity || 1),
          })),
        },
      }),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking
  }
});
