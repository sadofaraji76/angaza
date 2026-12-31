export async function triggerStkPush({ orderId, storeId, phone, amount, lipaNamba }) {
  const cleanOrderId = String(orderId ?? "").trim();
  const cleanAccountRef = String(lipaNamba ?? "").trim();
  const cleanPhone = String(phone ?? "").replace(/\D/g, "");
  const cleanAmount = Number.parseInt(amount, 10);

  if (
    !cleanOrderId ||
    !cleanAccountRef ||
    !storeId ||
    !cleanPhone ||
    !Number.isFinite(cleanAmount) ||
    cleanAmount <= 0
  ) {
    throw new Error(
      "Kosa la data: order_id, account_ref, store_id, phone, au amount havijakamilika."
    );
  }

  const payload = {
    order_id: cleanOrderId,
    store_id: String(storeId).trim(),
    phone: cleanPhone,
    amount: cleanAmount,
    account_ref: cleanAccountRef,
  };

  console.debug("ANGAZA stkpush payload:", payload);

  const res = await fetch(
    "https://angaza-api-fswt.onrender.com/api/v1/payments/stkpush",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }
  );

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`STK/Payment request failed (${res.status}): ${errText}`);
  }

  return res.json();
}
