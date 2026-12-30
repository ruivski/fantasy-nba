// O formato do ficheiro que a página lê. As contas são todas feitas em Python.
export interface JogoPrevisto {
  nome: string;
  pontos: number;
}

interface Dia {
  data: string; // AAAA-MM-DD, data dos Estados Unidos
}

export interface DiaFeito extends Dia {
  meus_pontos: number;
  pontos_dele: number;
}

export interface DiaPorJogar extends Dia {
  meus_jogos: JogoPrevisto[];
  jogos_dele: number;
}

export interface Semana {
  exemplo: boolean; // dados inventados
  hoje: string;
  lido_as: string;
  duelo: {
    adversario: string;
    meu_total: number;
    total_dele: number;
    erro_medio: number | null; // null: semana longa demais, nunca medida
    em_aberto: boolean;
  };
  dias: (DiaFeito | DiaPorJogar)[];
  acoes: { titulo: string; detalhes: string[] }[];
  olheiro: { data: string; linhas: string[] } | null;
  limite: { maximo: number; equipas: { nome: string; minha: boolean; usados: number }[] };
}

export function jaFeito(dia: DiaFeito | DiaPorJogar): dia is DiaFeito {
  return "meus_pontos" in dia;
}
