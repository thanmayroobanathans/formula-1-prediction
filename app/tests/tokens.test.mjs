import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../web/tokens.css", import.meta.url), "utf8");
const lum = hex => { const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
  .map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const block = re => Object.fromEntries([...css.match(re)[0].matchAll(/--([\w-]+):\s*(#[0-9A-Fa-f]{6})/g)].map(m => [m[1], m[2]]));
const light = block(/:root \{[^}]*\}/), dark = block(/:root\[data-theme="dark"\] \{[^}]*\}/);

test("brief palette is exact", () => {
  assert.equal(light.canvas, "#F4F1EA"); assert.equal(light.accent, "#D9231B"); assert.equal(light.amber, "#E08A1E");
  assert.equal(light.surface, "#EAE6DC"); assert.equal(light.rule, "#D5CFC2");
  assert.equal(dark.canvas, "#111214"); assert.equal(dark.surface, "#181A1E"); assert.equal(dark.rule, "#2A2D34");
});
for (const [name, t] of [["light", light], ["dark", dark]]) {
  test(`${name}: text pairs meet WCAG AA (4.5:1)`, () => {
    const bg = t.canvas ?? light.canvas;
    for (const [fg, on] of [["ink", "canvas"], ["ink", "surface"], ["muted", "canvas"], ["muted", "surface"], ["on-accent", "accent"]]) {
      const a = t[fg] ?? light[fg], b = t[on] ?? light[on];
      assert.ok(ratio(a, b) >= 4.5, `${name} ${fg}/${on} = ${ratio(a, b).toFixed(2)}`);
    }
    assert.ok(ratio(t.accent ?? light.accent, bg) >= 3, "accent as large text/graphics");
  });
}
