import { type CSSProperties, useState } from "react";

import { diaEMes, nomeDoDia } from "./datas";
import type { Dia, JogoPrevisto, Semana } from "./semana";

/** A semana em barras: os meus pontos de um lado dos dias, os do adversário do outro. */
export function Dias({ semana }: { semana: Semana }) {
  const [aberto, setAberto] = useState(semana.hoje);
  const { eu, adversario } = semana.duelo;
  const maximo = Math.max(1, ...semana.dias.flatMap((dia) => [dia.meus_pontos, dia.pontos_dele]));
  const escolhido = semana.dias.find((dia) => dia.data === aberto);
  return (
    <section className="dias">
      <h2>A semana, dia a dia</h2>
      <p className="legenda">
        <span className="amostra" /> pontos feitos <span className="amostra prevista" /> pontos
        previstos
      </p>
      <div className="grafico">
        <p className="equipa meu">{eu.nome}</p>
        <p className="equipa dele">{adversario.nome}</p>
        <ol>
          {semana.dias.map((dia) => (
            <li key={dia.data}>
              <button
                type="button"
                className={dia.jogos ? "previsto" : undefined}
                aria-pressed={dia.data === aberto}
                aria-label={descrever(dia, semana)}
                onClick={() => setAberto(dia.data)}
              >
                <Barra pontos={dia.meus_pontos} maximo={maximo} lado="meu" />
                <span className="dia">
                  {dia.data === semana.hoje ? "Hoje" : nomeDoDia(dia.data).slice(0, 3)}
                  <small>{diaEMes(dia.data)}</small>
                </span>
                <Barra pontos={dia.pontos_dele} maximo={maximo} lado="dele" />
              </button>
            </li>
          ))}
        </ol>
      </div>
      <div className="detalhe" aria-live="polite">
        {escolhido && <Detalhe dia={escolhido} semana={semana} />}
      </div>
    </section>
  );
}

function descrever(dia: Dia, semana: Semana): string {
  const nome = dia.data === semana.hoje ? "Hoje" : nomeDoDia(dia.data);
  const tipo = dia.jogos ? "pontos previstos" : "pontos feitos";
  return `${nome}, ${tipo}: ${Math.round(dia.meus_pontos)} teus, ${Math.round(dia.pontos_dele)} do adversário`;
}

function Barra({ pontos, maximo, lado }: { pontos: number; maximo: number; lado: string }) {
  return (
    <span className={`lado ${lado}`}>
      <span className="barra" style={{ "--parte": pontos / maximo } as CSSProperties} />
      <span className="pontos">{Math.round(pontos)}</span>
    </span>
  );
}

function Detalhe({ dia, semana }: { dia: Dia; semana: Semana }) {
  const meus = Math.round(dia.meus_pontos);
  const dele = Math.round(dia.pontos_dele);
  const nome = dia.data === semana.hoje ? "Hoje" : nomeDoDia(dia.data);
  if (!dia.jogos) {
    const diferenca = meus - dele;
    const resultado =
      diferenca === 0
        ? "Ficaram iguais"
        : `${diferenca > 0 ? "Ganhaste" : "Perdeste"} o dia por ${Math.abs(diferenca)}`;
    return (
      <h3>
        {nome}: {meus} contra {dele}. {resultado}.
      </h3>
    );
  }
  return (
    <>
      <h3>
        {nome}: {meus} contra {dele}, se correr como previsto
      </h3>
      <div className="frente-a-frente">
        <Jogos nome={semana.duelo.eu.nome} jogos={dia.jogos.meus} lado="meu" />
        <Jogos nome={semana.duelo.adversario.nome} jogos={dia.jogos.dele} lado="dele" />
      </div>
    </>
  );
}

function Jogos({ nome, jogos, lado }: { nome: string; jogos: JogoPrevisto[]; lado: string }) {
  if (jogos.length === 0) return <p>{nome}: sem jogos</p>;
  return (
    <table className={lado}>
      <caption>
        {nome}: {jogos.length} {jogos.length === 1 ? "jogo" : "jogos"}
      </caption>
      <tbody>
        {jogos.map((jogo) => (
          <tr key={jogo.nome}>
            <th scope="row">{jogo.nome}</th>
            <td>{Math.round(jogo.pontos)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
