import { Campo } from "./Campo";
import type { Semana } from "./semana";

const REPOSITORIO = "https://github.com/ruivski/fantasy-nba";

export function Pagina({ semana }: { semana: Semana }) {
  return (
    <>
      <header>
        <p lang="en">
          A daily assistant for my fantasy NBA league: who is winning the week, and what to do about
          it. <a href={REPOSITORIO}>Read about it in English</a>
        </p>
        {semana.exemplo && <p className="exemplo">Liga, equipas e jogadores inventados</p>}
      </header>
      <main>
        <Duelo duelo={semana.duelo} />
        <Campo semana={semana} />
        <Limite limite={semana.limite} />
      </main>
      <footer>
        Dados lidos às {semana.lido_as}. Os dias são os dos Estados Unidos: em Portugal, muitos jogos
        já são de madrugada. <a href={`${REPOSITORIO}/blob/main/README.pt.md`}>Como funciona</a>
      </footer>
    </>
  );
}

function Duelo({ duelo }: { duelo: Semana["duelo"] }) {
  const diferenca = duelo.meu_total - duelo.total_dele;
  const titulo =
    diferenca === 0
      ? "Vais empatado"
      : `Vais ${Math.abs(diferenca)} pontos ${diferenca > 0 ? "à frente" : "atrás"}`;
  return (
    <section className="duelo">
      <h1>{titulo}</h1>
      <p>
        Previsão para o fim da semana: {duelo.meu_total} contra {duelo.total_dele} da {duelo.adversario}.{" "}
        {explicarErro(duelo)}
      </p>
    </section>
  );
}

function explicarErro({ erro_medio, em_aberto }: Semana["duelo"]): string {
  if (erro_medio === null) return "Ainda está em aberto: falta mais de uma semana.";
  if (em_aberto) return `Ainda está em aberto: nesta altura, o erro médio é de ${erro_medio}.`;
  return `É mais do que o erro médio nesta altura, que é de ${erro_medio}.`;
}

function Limite({ limite }: { limite: Semana["limite"] }) {
  return (
    <section className="limite">
      <h2>Só contam {limite.maximo} jogos por semana</h2>
      <p>Quantos já usou cada equipa, até ontem.</p>
      <ul>
        {limite.equipas.map((equipa) => (
          <li key={equipa.nome} className={equipa.minha ? "minha" : undefined}>
            <span>{equipa.nome}</span>
            <span className="barra" aria-hidden="true">
              <span style={{ width: `${Math.min(100, (100 * equipa.usados) / limite.maximo)}%` }} />
            </span>
            <span className="numero">{equipa.usados}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
