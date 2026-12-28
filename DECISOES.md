# Decisões

## 2026-12-28: pedidos à ESPN feitos por nós, com `requests`
- **Alternativa:** usar os objetos da biblioteca `espn-api`.
- **Motivo:** se faltar o total de um jogador, a `espn-api` devolve 0 sem avisar, e os pedidos não têm tempo limite. Aqui, um dado em falta tem de dar erro.
- **Custo:** se a ESPN mudar, somos nós a corrigir. A `espn-api` fica como referência.

## 2026-12-28: `dataclasses` com verificações nossas
- **Alternativa:** `pydantic`, que valida sozinha.
- **Motivo:** usamos poucos campos e evitamos uma dependência.

## 2026-12-28: repositório privado primeiro, público depois
- **Alternativa:** público desde o início.
- **Motivo:** o Git guarda o histórico. É preciso rever nomes e segredos antes de publicar.

## 2026-12-28: sem nomes de pessoas, equipas ou da liga no repositório
- **Alternativa:** usar os nomes reais das equipas.
- **Motivo:** alguns identificam amigos. Os dados de teste usam "Equipa 1" a "Equipa 6"; no terminal aparecem os nomes reais.
- O `SOBRE-MIM.md` também fica fora do Git, por ser pessoal.

## 2026-12-28: `uv` e Python 3.14
- **Alternativa:** `pip` com `requirements.txt`.
- **Motivo:** o `uv.lock` fixa todas as versões, incluindo as dependências das dependências, e o GitHub Actions instala exatamente o mesmo.

## 2026-12-28: commits com o email privado do GitHub
- **Alternativa:** usar o email do ISEP.
- **Motivo:** o email de cada commit fica visível quando o repositório for público. Foi trocado antes do primeiro push.

## 2026-12-28: o que não conhecemos dá erro
- **Alternativa:** ignorar campos em falta e estatísticas desconhecidas, ou contá-los como 0.
- **Motivo:** um erro vê-se, um total errado não. Também não seguimos redirecionamentos, para os cookies só irem para a ESPN.
- **Custo:** se a liga ou a ESPN mudarem, o programa para até o corrigirmos.

## 2026-12-28: `Decimal` para os pontos
- **Alternativa:** `float`, o número decimal normal do Python.
- **Motivo:** com `float`, 0.1 + 0.2 não dá exatamente 0.3. Ao comparar com a ESPN, uma diferença tem de ser real e não um arredondamento nosso.
