// Order creation: price comes from the database, never from the browser.
export interface Product { id: string; kind: string; season: number | null; price_paise: number; active: boolean }
export interface OrderDeps {
  userId: string | null;
  product(id: string): Promise<Product | null>;
  gpExists(id: string): Promise<boolean>;
  alreadyOwns(userId: string, product: Product, gpId: string | null): Promise<boolean>;
  createRazorpayOrder(amountPaise: number, receipt: string): Promise<{ id: string }>;
  saveOrder(row: { user_id: string; product_id: string; gp_id: string | null; amount_paise: number; razorpay_order_id: string }): Promise<void>;
}
export async function createOrder(input: { product?: string; gp?: string }, d: OrderDeps) {
  if (!d.userId) return { status: 401, body: { error: "sign in first" } };
  const product = input.product ? await d.product(input.product) : null;
  if (!product || !product.active) return { status: 400, body: { error: "unknown product" } };
  let gp: string | null = null;
  if (product.kind === "weekend") {
    if (!input.gp || !(await d.gpExists(input.gp))) return { status: 400, body: { error: "unknown race" } };
    gp = input.gp;
  }
  if (await d.alreadyOwns(d.userId, product, gp)) return { status: 409, body: { error: "you already have this pass" } };
  const rz = await d.createRazorpayOrder(product.price_paise, `${product.id}-${Date.now()}`);
  await d.saveOrder({ user_id: d.userId, product_id: product.id, gp_id: gp, amount_paise: product.price_paise, razorpay_order_id: rz.id });
  return { status: 200, body: { order_id: rz.id, amount: product.price_paise, currency: "INR" } };
}
