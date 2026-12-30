import { type ReactNode, useState } from "react";

import { type DiaFeito, type DiaPorJogar, jaFeito, type Semana } from "./semana";

// As datas não têm hora: em UTC, o dia da semana é igual em todo o lado.
const DIA_DA_SEMANA = new Intl.DateTimeFormat("pt-PT", { weekday: "long", timeZone: "UTC" });

function nomeDoDia(data: string): string {
  const nome = DIA_DA_SEMANA.format(new Date(`${data}T00:00:00Z`)).replace("-feira", "");
  return nome.charAt(0).toUpperCase() + nome.slice(1);
}

/** A semana como um campo: a minha metade, a linha com os dias, a metade do adversário. */
export function Campo({ semana }: { semana: Semana }) {
  const [aberto, setAberto] = useState(semana.hoje);
  const { adversario } = semana.duelo;
  return (
    <section className="campo" aria-label="A semana, dia a dia">
      <div className="metades">
        <h2>A tua equipa</h2>
        <h2>{adversario}</h2>
      </div>
      <ol>
        {semana.dias.map((dia) => {
          const escolhido = dia.data === aberto;
          const [meu, dele] = jaFeito(dia)
            ? [dia.meus_pontos, dia.pontos_dele]
            : [dia.meus_jogos.length, dia.jogos_dele];
          const unidade = jaFeito(dia) ? "pontos" : "jogos por fazer";
          const nome = dia.data === semana.hoje ? "Hoje" : nomeDoDia(dia.data);
          return (
            <li key={dia.data}>
              <button
                type="button"
                aria-expanded={escolhido}
                aria-controls={`dia-${dia.data}`}
                aria-label={`${nome}. ${unidade}: ${meu} teus, ${dele} da ${adversario}`}
                onClick={() => setAberto(dia.data)}
              >
                <Lado dia={dia} quantos={meu} meu />
                <span className="dia">{nome}</span>
                <Lado dia={dia} quantos={dele} />
              </button>
              <div className="detalhe" id={`dia-${dia.data}`} hidden={!escolhido}>
                <Detalhe semana={semana} dia={dia} />
              </div>
            </li>
          );
        })}
      </ol>
      <p className="legenda">Números: pontos já feitos. Bolas: jogos por fazer.</p>
    </section>
  );
}

function Lado({
  dia,
  quantos,
  meu = false,
}: {
  dia: DiaFeito | DiaPorJogar;
  quantos: number;
  meu?: boolean;
}) {
  return (
    <span className={meu ? "lado meu" : "lado dele"}>
      {jaFeito(dia)
        ? quantos
        : Array.from({ length: quantos }, (_, numero) => <span key={numero} className="bola" />)}
    </span>
  );
}

function Detalhe({ semana, dia }: { semana: Semana; dia: DiaFeito | DiaPorJogar }) {
  const { adversario } = semana.duelo;
  const partes: ReactNode[] = [];
  if (dia.data === semana.hoje) {
    partes.push(<Acoes key="acoes" acoes={semana.acoes} />);
  }
  if (jaFeito(dia)) {
    const diferenca = dia.meus_pontos - dia.pontos_dele;
    partes.push(
      <h3 key="titulo">
        {nomeDoDia(dia.data)}:{" "}
        {diferenca === 0
          ? "igual"
          : `${Math.abs(diferenca)} pontos ${diferenca > 0 ? "a mais" : "a menos"} do que a ${adversario}`}
      </h3>,
    );
  } else {
    partes.push(<Jogos key="jogos" dia={dia} adversario={adversario} />);
  }
  if (dia.data === semana.olheiro?.data) {
    partes.push(
      <ul key="olheiro" className="olheiro">
        {semana.olheiro.linhas.map((linha) => (
          <li key={linha}>{linha}</li>
        ))}
      </ul>,
    );
  }
  return partes;
}

function Acoes({ acoes }: { acoes: Semana["acoes"] }) {
  if (acoes.length === 0) return <h3>Hoje não tens nada a fazer</h3>;
  return acoes.map((acao) => (
    <div key={acao.titulo} className="acao">
      <h3>{acao.titulo}</h3>
      {acao.detalhes.map((detalhe) => (
        <p key={detalhe}>{detalhe}</p>
      ))}
    </div>
  ));
}

function Jogos({ dia, adversario }: { dia: DiaPorJogar; adversario: string }) {
  const meus = dia.meus_jogos.length;
  return (
    <>
      <h3>
        {meus} {meus === 1 ? "jogo teu" : "jogos teus"}, {dia.jogos_dele} da {adversario}
      </h3>
      {meus > 0 && (
        <table>
          <caption>Pontos previstos</caption>
          <tbody>
            {dia.meus_jogos.map((jogo) => (
              <tr key={jogo.nome}>
                <th scope="row">{jogo.nome}</th>
                <td>{Math.round(jogo.pontos)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
