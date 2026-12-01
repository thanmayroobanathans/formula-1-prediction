// Razorpay webhook signature: hex(HMAC-SHA256(secret, raw body)). Verify BEFORE parsing.
const enc = new TextEncoder();

export async function hmacHex(secret: string, body: string): Promise<string> {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(body)));
  return Array.from(sig, b => b.toString(16).padStart(2, "0")).join("");
}

/** Constant-time compare so a wrong signature leaks nothing about the right one. */
export function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

export async function verifySignature(secret: string, rawBody: string, header: string | null): Promise<boolean> {
  if (!secret || !header) return false;
  return safeEqual(await hmacHex(secret, rawBody), header.trim().toLowerCase());
}
