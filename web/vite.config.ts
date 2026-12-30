import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// No GitHub Pages, a página fica em /fantasy-nba/ e não na raiz do site.
export default defineConfig({ base: "/fantasy-nba/", plugins: [react()] });
