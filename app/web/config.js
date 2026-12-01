// Deployment settings. "demo" works with no backend: it reads the bundled example data and lets
// you flip between free and pass views. "live" uses Supabase auth + Razorpay. Keys here are the
// PUBLIC ones (Supabase anon key, Razorpay key id); secrets live in Cloudflare env vars only.
export const CONFIG = {
  mode: "demo",
  dataBase: "data/example",
  supabaseUrl: "",
  supabaseAnonKey: "",
  razorpayKeyId: "",
  apiBase: "",
};
