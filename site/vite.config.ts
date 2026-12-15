import { defineConfig, type Plugin } from "vitest/config";

// Content-Security-Policy for the built site. Also sent as a header by Cloudflare (public/_headers);
// the <meta> copy is what protects the GitHub Pages copy, which cannot send headers.
// Build only: the Vite dev server injects inline <style> tags that this policy would block.
export const CSP = [
  "default-src 'self'", "script-src 'self'", "style-src 'self'", "img-src 'self' data:",
  "font-src 'self'", "connect-src 'self'", "worker-src 'self'", "object-src 'none'",
  "base-uri 'self'", "form-action 'self'",
].join("; ");

const cspMeta = (): Plugin => ({
  name: "pitwall-csp-meta",
  apply: "build",
  transformIndexHtml: () => [{ tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content: CSP }, injectTo: "head-prepend" }],
});

// Relative base so the build works on any GitHub Pages path (user.github.io/<repo>/).
export default defineConfig({
  base: "./",
  plugins: [cspMeta()],
  build: { target: "es2022", chunkSizeWarningLimit: 700 },
  worker: { format: "es" },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
