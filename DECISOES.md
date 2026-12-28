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

## 2026-12-28: a minha equipa é encontrada pelo `SWID`
- **Alternativa:** pôr o número da equipa no `.env`.
- **Motivo:** o `SWID` do login é também o identificador do dono da equipa. É menos uma coisa para preencher mal.

## 2026-12-28: livres ordenados pela média da época
- **Alternativa:** a ordem da ESPN, por percentagem de ligas em que o jogador tem equipa.
- **Motivo:** interessa-nos quem pontua com as nossas regras. Pedimos os 100 mais usados e mostramos os 15 com melhor média.
- **Custo:** um bom jogador fora desses 100 não aparece. É uma lista para ver, ainda não é uma sugestão.

## 2026-12-28: o limite de jogos depende dos dias com jogos
- **O que vimos:** nos 10 confrontos, o limite foi atingido aos 34 jogos com 7 dias, aos 29 com 6 e aos 24 com 5. É 4,857 vezes o número de dias com jogos NBA, arredondado.
- **Consequência:** nunca assumir 34. No ecrã usamos o aviso de limite atingido que a própria ESPN envia.
- Algumas equipas passaram o limite (até 37), por isso o dia em que se atinge parece contar todo. Confirma-se no passo 5.
