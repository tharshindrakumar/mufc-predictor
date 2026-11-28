import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
// Built into docs/quant so GitHub Pages serves it next to the landing page and dashboard.
const csp = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'";
// Production only (the dev server injects inline scripts). GitHub Pages cannot send headers, so a meta tag is the available lever.
const hardening = { name: "hardening", apply: "build", transformIndexHtml: (html) => html.replace("<head>", `<head>\n    <meta http-equiv="Content-Security-Policy" content="${csp}" />\n    <meta name="referrer" content="no-referrer" />`) };
export default defineConfig({ base: "./", plugins: [react(), tailwind(), hardening], build: { outDir: "../docs/quant", emptyOutDir: true } });
