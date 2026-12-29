import "@fontsource-variable/archivo/wdth.css";
import "./styles.css";
import { loadLatest } from "./data";
import { renderBrief } from "./dossier";
import { renderForecast } from "./forecast";
import { initHero } from "./hero";
import { initReplay } from "./replayui";
import { initSimulator } from "./simui";

/* ---------- theme: saved choice, else the system setting ---------- */
const root = document.documentElement;
const themeBtn = document.getElementById("theme") as HTMLButtonElement;
const isDark = (): boolean => (root.dataset.theme ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
const paintTheme = (): void => {
  themeBtn.setAttribute("aria-pressed", String(isDark())); // a toggle keeps one name; the state says if dark is on
};
themeBtn.addEventListener("click", () => {
  root.dataset.theme = isDark() ? "light" : "dark";
  try { localStorage.setItem("pitwall-theme", root.dataset.theme); } catch { /* private mode: not saved */ }
  paintTheme();
});
paintTheme();

initHero();
initReplay();

/* ---------- data ---------- */
(async () => {
  const res = await loadLatest();
  renderForecast(res.ok ? res.data : null, res.ok ? undefined : res.reason);
  await renderBrief(res.ok ? res.data : null);
  initSimulator();
})();
