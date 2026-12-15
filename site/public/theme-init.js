// Theme before first paint (no flash): saved choice, else the system setting.
// A separate file, not an inline <script>, so the Content-Security-Policy can stay script-src 'self'.
try { const t = localStorage.getItem("pitwall-theme"); if (t) document.documentElement.dataset.theme = t; } catch {}
