import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** Segunda proteção: se a minha semana a sério entrasse na versão a publicar, não compilava. */
const semDadosReais: Plugin = {
  name: "sem-dados-reais",
  apply: "build",
  load(id) {
    if (id.includes("minha-semana")) {
      throw new Error("a página a publicar não pode levar o minha-semana.json");
    }
  },
};

// No GitHub Pages, a página fica em /fantasy-nba/ e não na raiz do site.
export default defineConfig({ base: "/fantasy-nba/", plugins: [react(), semDadosReais] });
