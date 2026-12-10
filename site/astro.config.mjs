import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://coldworlds.strangesystems.dev",
  base: "/",
  build: {
    assets: "_astro",
  },
});
