// Deployment settings. "demo" works with no backend (bundled example data, local preview pass).
// "live" uses Supabase (Google sign-in) + Razorpay. Only PUBLIC keys belong here; every secret
// lives in Cloudflare environment variables. See app/README.md.
export const CONFIG = {
  mode: "demo",
  dataBase: "data/example",
  supabaseUrl: "https://qdwoxhdobpyimmonyadk.supabase.co",
  supabaseAnonKey: "sb_publishable_OvJF6extLwIf85T3ylorvQ_7g5DhdIr",
  razorpayKeyId: "rzp_test_U7rxvsE2z6IHeQ",
  apiBase: "",
  replayUrl: "https://thanmayroobanathans.github.io/formula-1-prediction/dashboard/",
};
