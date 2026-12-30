// O formato do ficheiro que a página lê. As contas são todas feitas em Python.
export interface JogoPrevisto {
  nome: string;
  pontos: number;
}

export interface Dia {
  data: string; // AAAA-MM-DD, data dos Estados Unidos
  meus_pontos: number;
  pontos_dele: number;
  // null: o dia já passou e os pontos são os que contaram. Senão, são previstos.
  jogos: { meus: JogoPrevisto[]; dele: JogoPrevisto[] } | null;
}

export interface Lado {
  nome: string;
  total: number;
}

export interface Acao {
  titulo: string;
  detalhes: string[];
  copiar: string | null; // texto pronto a colar no grupo
}

export interface Semana {
  exemplo: boolean; // dados inventados
  hoje: string;
  lido_em: string; // AAAA-MM-DDTHH:MM, hora de quem correu o programa
  duelo: {
    eu: Lado;
    adversario: Lado;
    erro_medio: number | null; // null: semana longa demais, nunca medida
    em_aberto: boolean;
  };
  dias: Dia[];
  acoes: Acao[];
  olheiro: { data: string; linhas: string[] } | null;
  limite: { maximo: number; equipas: { nome: string; minha: boolean; usados: number }[] };
}
