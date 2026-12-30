// As datas não têm hora: em UTC, o dia da semana é igual em todo o lado.
const DIA_DA_SEMANA = new Intl.DateTimeFormat("pt-PT", { weekday: "long", timeZone: "UTC" });

export function nomeDoDia(data: string): string {
  const nome = DIA_DA_SEMANA.format(new Date(`${data}T00:00:00Z`)).replace("-feira", "");
  return nome.charAt(0).toUpperCase() + nome.slice(1);
}

/** "2027-01-14" passa a "14/01". */
export function diaEMes(data: string): string {
  return `${data.slice(8, 10)}/${data.slice(5, 7)}`;
}
