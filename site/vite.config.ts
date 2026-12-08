import { defineConfig } from "vitest/config";

// Relative base so the build works on any GitHub Pages path (user.github.io/<repo>/).
export default defineConfig({
  base: "./",
  build: { target: "es2022", chunkSizeWarningLimit: 700 },
  worker: { format: "es" },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
