import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import exemplo from "./exemplo.json";
import "./estilos.css";
import { Pagina } from "./Pagina";
import type { Semana } from "./semana";

// O TypeScript confirma aqui que o ficheiro tem o formato certo.
const semana: Semana = exemplo;

const raiz = document.getElementById("raiz");
if (!raiz) throw new Error("falta o elemento raiz no index.html");
createRoot(raiz).render(
  <StrictMode>
    <Pagina semana={semana} />
  </StrictMode>,
);
