// Algarismos de camisola, desenhados num retângulo de 40 por 70. Assim são iguais em todos os
// aparelhos, sem descarregar um tipo de letra.
const ALGARISMOS = [
  "M10 0H30L40 10V60L30 70H10L0 60V10Z",
  "M7 13L20 0V70M5 70H35",
  "M0 16V10L10 0H30L40 10V25L0 60V70H40",
  "M0 14V10L10 0H30L40 10V27L32 35L40 43V60L30 70H10L0 60V56M14 35H32",
  "M30 70V0L0 42V50H40",
  "M38 0H0V30H30L40 40V60L30 70H10L0 60V56",
  "M40 14V10L30 0H10L0 10V60L10 70H30L40 60V42L30 32H0",
  "M0 0H40V12L16 70",
  "M10 0H30L40 10V27L32 35L40 43V60L30 70H10L0 60V43L8 35L0 27V10ZM8 35H32",
  "M0 56V60L10 70H30L40 60V10L30 0H10L0 10V28L10 38H40",
];
const TECIDO =
  "M60 14L88 6Q120 34 152 6L180 14C176 66 188 98 222 114C216 160 216 230 220 284H20C24 230 24 160 18 114C52 98 64 66 60 14Z";
const PASSO = 64; // de um algarismo ao seguinte
const LARGURA_DO_NOME = 104;

/** As costas da camisola de quem vai à frente. O texto da página já diz o mesmo. */
export function Camisola({ nome, numero, minha }: { nome: string; numero: number; minha: boolean }) {
  const algarismos = [...String(numero)].map(Number);
  const largura = PASSO * (algarismos.length - 1) + 40;
  const escala = Math.min(1.35, 142 / (largura + 22));
  return (
    <svg className={minha ? "camisola" : "camisola dele"} viewBox="0 0 240 290" aria-hidden="true">
      <clipPath id="tecido">
        <path d={TECIDO} />
      </clipPath>
      <path className="tecido" d={TECIDO} />
      <path
        className="debrum"
        clipPath="url(#tecido)"
        d="M88 6Q120 34 152 6M60 14C64 66 52 98 18 114M180 14C176 66 188 98 222 114M10 270H230"
      />
      <text
        x="120"
        y="84"
        textAnchor="middle"
        // Só aperta os nomes que não cabem.
        {...(nome.length > 9 && { textLength: LARGURA_DO_NOME, lengthAdjust: "spacingAndGlyphs" })}
      >
        {nome}
      </text>
      <g transform={`translate(${120 - (largura * escala) / 2} ${182 - 35 * escala}) scale(${escala})`}>
        {["contorno", "algarismo"].map((camada) => (
          <g key={camada} className={camada}>
            {algarismos.map((algarismo, posicao) => (
              <path key={posicao} d={ALGARISMOS[algarismo]} transform={`translate(${posicao * PASSO})`} />
            ))}
          </g>
        ))}
      </g>
    </svg>
  );
}
