import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import exemplo from "./exemplo.json";
import "./estilos.css";
import { Pagina } from "./Pagina";
import type { Semana } from "./semana";

async function escolherSemana(): Promise<Semana> {
  // Só em desenvolvimento: ao publicar, este bloco desaparece e fica o exemplo.
  if (import.meta.env.DEV) {
    const [minha] = Object.values(
      import.meta.glob<Semana>("./minha-semana.json", { import: "default" }),
    );
    if (minha) return minha();
  }
  // O TypeScript confirma aqui que o exemplo tem o formato certo.
  return exemplo;
}

const raiz = document.getElementById("raiz");
if (!raiz) throw new Error("falta o elemento raiz no index.html");
createRoot(raiz).render(
  <StrictMode>
    <Pagina semana={await escolherSemana()} />
  </StrictMode>,
);
