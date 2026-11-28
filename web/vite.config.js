import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
// Built into docs/quant so GitHub Pages serves it next to the landing page and dashboard.
export default defineConfig({ base: "./", plugins: [react(), tailwind()], build: { outDir: "../docs/quant", emptyOutDir: true } });
