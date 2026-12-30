// Shopify Customer Events Custom Web Pixel — Google Ads Conversion (Apache-2.0)
// Fail-closed Consent Mode v2 + orderId deduplication.

const GADS_CONVERSION_ID = "AW-000000000";
const GADS_CONVERSION_LABEL = "REPLACE_LABEL";
const COLLECTOR_URL = "";

const CONSENT = {
  marketing: Boolean(init.customerPrivacy?.marketingAllowed),
  saleOfData: Boolean(init.customerPrivacy?.saleOfDataAllowed),
};

api.customerPrivacy.subscribe("visitorConsentCollected", (ev) => {
  CONSENT.marketing = Boolean(ev?.customerPrivacy?.marketingAllowed);
  CONSENT.saleOfData = Boolean(ev?.customerPrivacy?.saleOfDataAllowed);
});

analytics.subscribe("checkout_completed", async (event) => {
  if (!CONSENT.marketing || !COLLECTOR_URL) return;
  const checkout = event.data.checkout;
  const transactionId = String(checkout?.order?.id || checkout?.token || event.id);
  try {
    await fetch(COLLECTOR_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        send_to: `${GADS_CONVERSION_ID}/${GADS_CONVERSION_LABEL}`,
        transaction_id: transactionId,
        value: Number(checkout?.totalPrice?.amount || 0),
        currency: checkout?.currencyCode || "EUR",
        ad_user_data: CONSENT.saleOfData ? "granted" : "denied",
        ad_personalization: CONSENT.saleOfData ? "granted" : "denied",
      }),
      keepalive: true,
    });
  } catch (_) {
    // Non-blocking
  }
});
