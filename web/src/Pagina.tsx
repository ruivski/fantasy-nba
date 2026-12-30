import type { CSSProperties } from "react";

import { Camisola } from "./Camisola";
import { diaEMes, nomeDoDia } from "./datas";
import { Dias } from "./Dias";
import type { Acao, Semana } from "./semana";

const REPOSITORIO = "https://github.com/ruivski/fantasy-nba";

export function Pagina({ semana }: { semana: Semana }) {
  return (
    <>
      <header>
        <p>
          <strong>Assistente de fantasy NBA.</strong> Todos os dias vê a minha liga e diz-me quem deve
          ganhar a semana e o que há a fazer.
          {semana.exemplo && " Aqui, a liga e os jogadores são inventados."}
        </p>
        <a href={REPOSITORIO} lang="en">
          Read about it in English
        </a>
      </header>
      <main>
        <Duelo duelo={semana.duelo} />
        <div className="hoje">
          <Acoes acoes={semana.acoes} />
          {semana.olheiro && <Olheiro olheiro={semana.olheiro} />}
        </div>
        <Dias semana={semana} />
        <Limite limite={semana.limite} />
      </main>
      <footer>
        <p>
          Dados lidos a {diaEMes(semana.lido_em)}, às {semana.lido_em.slice(11)}. Os dias são os dos
          Estados Unidos: em Portugal, muitos jogos já são de madrugada.
        </p>
        <a href={`${REPOSITORIO}/blob/main/README.pt.md`}>Como funciona</a>
      </footer>
    </>
  );
}

function Duelo({ duelo }: { duelo: Semana["duelo"] }) {
  const { eu, adversario } = duelo;
  const diferenca = eu.total - adversario.total;
  const titulo =
    diferenca === 0
      ? "Vais empatado"
      : `Vais ${Math.abs(diferenca)} pontos ${diferenca > 0 ? "à frente" : "atrás"}`;
  return (
    <section className="duelo">
      <div className="largura">
        <Camisola
          nome={diferenca === 0 ? "Empate" : diferenca > 0 ? "Tu" : adversario.nome}
          numero={Math.abs(diferenca)}
          minha={diferenca >= 0}
        />
        <div>
          <h1>{titulo}</h1>
          <dl>
            <div>
              <dt>{eu.nome}</dt>
              <dd>{eu.total}</dd>
            </div>
            <div>
              <dt>{adversario.nome}</dt>
              <dd>{adversario.total}</dd>
            </div>
          </dl>
          {duelo.erro_medio !== null && <Margem diferenca={diferenca} erro={duelo.erro_medio} />}
          <p>Pontos previstos para o fim da semana. {explicarErro(duelo)}</p>
        </div>
      </div>
    </section>
  );
}

function explicarErro({ erro_medio, em_aberto }: Semana["duelo"]): string {
  if (erro_medio === null) return "Ainda está em aberto: falta mais de uma semana.";
  if (em_aberto) {
    return `Nesta altura, a previsão falha em média por ${erro_medio}: ainda está em aberto.`;
  }
  return `A diferença é maior do que o erro médio nesta altura, que é de ${erro_medio}.`;
}

/** A diferença prevista e o erro médio à volta dela. Se a faixa passa o meio, está em aberto. */
function Margem({ diferenca, erro }: { diferenca: number; erro: number }) {
  const alcance = (Math.abs(diferenca) + erro) * 1.15;
  const posicao = (pontos: number) => `${50 + (50 * pontos) / alcance}%`;
  const estilo = {
    "--de": posicao(diferenca - erro),
    "--ate": posicao(diferenca + erro),
    "--aqui": posicao(diferenca),
  } as CSSProperties;
  return (
    <div className="margem" style={estilo} aria-hidden="true">
      <div className="regua">
        <span className="faixa" />
        <span className="meio" />
        <span className="ponto" />
      </div>
      <span>Perdes</span>
      <span>Empate</span>
      <span>Ganhas</span>
    </div>
  );
}

function Acoes({ acoes }: { acoes: Acao[] }) {
  return (
    <section className="acoes">
      <h2>O que fazer hoje</h2>
      {acoes.length === 0 && <p className="nada">Nada. A equipa está bem como está.</p>}
      {acoes.map((acao) => (
        <div key={acao.titulo} className="acao">
          <h3>{acao.titulo}</h3>
          {acao.detalhes.map((detalhe) => (
            <p key={detalhe}>{detalhe}</p>
          ))}
          {acao.copiar && <pre>{acao.copiar}</pre>}
        </div>
      ))}
    </section>
  );
}

function Olheiro({ olheiro }: { olheiro: NonNullable<Semana["olheiro"]> }) {
  return (
    <section className="olheiro">
      <h2>A noite de {nomeDoDia(olheiro.data).toLowerCase()}</h2>
      <ul>
        {olheiro.linhas.map((linha) => (
          <li key={linha}>{linha}</li>
        ))}
      </ul>
    </section>
  );
}

function Limite({ limite }: { limite: Semana["limite"] }) {
  return (
    <section className="limite">
      <h2>Só contam {limite.maximo} jogos por semana</h2>
      <p>Cada traço é um jogo que a equipa já usou, até ontem.</p>
      <ul style={{ "--maximo": limite.maximo } as CSSProperties}>
        {limite.equipas.map((equipa) => (
          <li key={equipa.nome} className={equipa.minha ? "minha" : undefined}>
            <span>{equipa.nome}</span>
            <span className="jogos" aria-hidden="true">
              <span style={{ width: `calc(${Math.min(100, (100 * equipa.usados) / limite.maximo)}% - 1px)` }} />
            </span>
            <span className="numero">{equipa.usados}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
