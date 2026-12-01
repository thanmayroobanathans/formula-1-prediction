import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../web/tokens.css", import.meta.url), "utf8");
const lum = hex => { const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
  .map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const block = re => Object.fromEntries([...css.match(re)[0].matchAll(/--([\w-]+):\s*(#[0-9A-Fa-f]{6})/g)].map(m => [m[1], m[2]]));
const dark = block(/:root \{[^}]*\}/);
const light = { ...dark, ...block(/:root\[data-theme="light"\] \{[^}]*\}/) };

test("dark pitwall is the default palette; parchment is the toggle", () => {
  assert.equal(dark.canvas, "#0D0E11"); assert.equal(dark.surface, "#14161B"); assert.equal(dark.rule, "#232730");
  assert.equal(dark.accent, "#E1251B"); assert.equal(dark.amber, "#E8931A");
  assert.equal(light.canvas, "#F4F1EA");
});
for (const [name, t] of [["dark", dark], ["light", light]]) {
  test(`${name}: text pairs meet WCAG AA (4.5:1)`, () => {
    for (const [fg, on] of [["ink", "canvas"], ["ink", "surface"], ["muted", "canvas"], ["muted", "surface"],
                            ["accent-text", "canvas"], ["accent-text", "surface"]]) {
      assert.ok(ratio(t[fg], t[on]) >= 4.5, `${name} ${fg}/${on} = ${ratio(t[fg], t[on]).toFixed(2)}`);
    }
    assert.ok(ratio(t["amber-text"], t.canvas) >= 4.5, "amber used as text must be readable");
  });
}
test("white on the vermilion button is large/bold UI text (>= 4.5 on #E1251B? at least 3)", () => {
  assert.ok(ratio("#FFFFFF", dark.accent) >= 3.5);
});
