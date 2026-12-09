import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://junovhs.github.io",
  base: "/coldworlds",
  build: {
    assets: "_astro",
  },
});
