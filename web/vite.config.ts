import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/**
 * A versão pública nunca pode levar o minha-semana.json e a privada nunca pode sair sem ele.
 * Se não for assim, não compila.
 */
function confirmarDados(privada: boolean): Plugin {
  return {
    name: "confirmar-dados",
    apply: "build",
    generateBundle() {
      const temDadosReais = [...this.getModuleIds()].some((id) => id.includes("minha-semana"));
      if (temDadosReais && !privada) {
        this.error("a página pública não pode levar o minha-semana.json");
      }
      if (!temDadosReais && privada) {
        this.error("falta o web/src/minha-semana.json: corre primeiro o fantasy exportar");
      }
    },
  };
}

export default defineConfig(({ mode }) => {
  const privada = mode === "privada";
  return {
    // No GitHub Pages, a página fica em /fantasy-nba/. No site privado, fica na raiz.
    base: privada ? "/" : "/fantasy-nba/",
    build: { outDir: privada ? "dist-privada" : "dist" },
    plugins: [react(), confirmarDados(privada)],
  };
});
