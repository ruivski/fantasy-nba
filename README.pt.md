# Assistente de fantasy NBA

[English](README.md) | Português

Um assistente diário para a minha liga privada de fantasy NBA na ESPN, com cinco amigos. Lê a minha equipa todos os dias e diz-me no Discord o que vale a pena fazer e como correu a noite anterior aos meus jogadores.

No fantasy, cada um gere uma equipa de jogadores reais da NBA e ganha pontos com o que eles fazem nos jogos. A nossa liga tem um limite de jogos que contam por semana, por isso o difícil é escolher quais usar.

![Exemplo de aviso no Discord com três partes: mudar o cinco, contratar um jogador e avisar que uma equipa vai passar o limite de jogos](docs/alert.pt.png)

*Texto escrito pelo programa, com jogadores e equipas inventados.*

**[Ver uma semana de exemplo](https://ruivski.github.io/fantasy-nba/)**, com uma liga inventada.

## O que faz

- **Cinco:** avisa quando alguém do meu banco devia ser titular hoje.
- **Contratações:** procura o melhor jogador livre para contratar e quem largar por ele.
- **Limite de jogos:** conta os jogos das seis equipas e escreve um aviso para o grupo quando uma está prestes a passar o limite. Antes, o gestor da liga contava-os à mão.
- **Duelo da semana:** os pontos com que devo acabar, contra os do adversário, ao lado do que essa previsão costuma falhar nessa altura da semana.
- **Olheiro:** umas linhas sobre quem teve uma grande noite e quem está em má fase, e se perdeu minutos. Só sugere uma troca quando as contas da semana já a justificam.

Só lê da ESPN. As mudanças na equipa sou sempre eu que as faço.

![Exemplo da tabela de jogos usados por seis equipas, com uma a passar o limite de 34](docs/limit.png)

*Jogos usados até ontem, titulares que jogam hoje e total de cada equipa. A Equipa B passa por um. Dados inventados.*

## Como funciona

```mermaid
flowchart TB
    A[ESPN<br>liga, calendário, jogos] --> B[Verificar os dados<br>e calcular os pontos]
    B --> C[Prever os pontos<br>de cada jogo]
    C --> D[Escolher os melhores<br>jogos da semana]
    D --> E[Comparar a semana<br>com e sem cada troca]
    E --> F{Vale uma<br>mensagem?}
    F -->|sim| G[Discord]
    F -->|não| H[Silêncio]
```

- **Previsão:** pontos por minuto na época, vezes os minutos esperados. Os minutos esperados mudam com os últimos cinco jogos e com a ausência de colegas importantes. No fim, ajusta-se ao adversário.
- **Escolha dos jogos:** vai do melhor jogo previsto para o pior e fica com cada um que ainda caiba nas posições e no limite da semana, trocando jogadores de posição se for preciso. Neste tipo de problema (um matroide), este método simples dá o melhor total possível para essas previsões.
- **Valor de uma troca:** a melhor semana com o jogador novo menos a melhor semana sem ele. Um jogo que ficava no banco não vale nada.
- **Um dado em falta é um erro, nunca um zero.** Um total errado é mais difícil de notar do que um programa que para.

Uma tarefa agendada no GitHub Actions corre-o uma vez por dia durante a época. A tarefa está num repositório privado à parte, com os dados da liga e o acesso à ESPN. Se o programa falhar, avisa no Discord. No primeiro dia de cada semana manda sempre mensagem, por isso um silêncio longo quer dizer que algo avariou.

## O que medi

**Os pontos batem certo com os da ESPN?** Sim, nas nove semanas já fechadas quando verifiquei: 1903 jogos de jogadores, 54 totais de equipa e 27 vencedores, sem diferenças. Isto mostra que as regras da liga estão bem feitas no código. Não mostra que os dados da ESPN estão certos.

**A previsão é boa?** É ligeiramente melhor do que usar a média da época. Afinei-a nos dias 1 a 47 da época e medi-a nos dias 48 a 69 (1337 jogos):

| Previsão | Erro médio por jogo, em pontos |
|---|---|
| Últimos cinco jogos | 9,49 |
| Média da época | 8,99 |
| Este projeto | **8,87** |

É cerca de 1% melhor do que a média da época. E é um número um pouco otimista: o teste sabia que colegas iam faltar a cada jogo, e usei os mesmos dias de teste para várias escolhas.

**O aviso do limite funciona?** Repetido nessas nove semanas, apanhou as 8 vezes em que uma equipa passou o limite e deu 4 avisos a mais. A repetição usou o cinco final de cada dia, por isso no uso real pode falhar mais.

**Uma má fase é razão para largar alguém?** Não o consegui mostrar. Vi 163 casos de jogadores em má fase. Nos cinco jogos seguintes, quem tinha perdido minutos rendeu menos 3% do que quem os manteve, face à média de cada um. Pode ser acaso (intervalo de 95%: de menos 10% a mais 4%), por isso o olheiro descreve a má fase mas não a usa como conselho.

**Consegue dizer a probabilidade de eu ganhar a semana?** Não de forma útil. Repeti 27 confrontos fechados, dia a dia. A percentagem não foi melhor do que uma conta simples com as médias da época (nota de Brier de 0,183 contra 0,178, em que menos é melhor) e era confiante demais. Por isso o duelo mostra a diferença de pontos prevista e o erro habitual dela.

## Limites

- Ainda não sei se seguir os conselhos ganha mais jogos. A tarefa diária foi configurada a 28 de dezembro de 2026 e guarda cada sugestão antes dos jogos, para eu as avaliar mais tarde.
- A ESPN não tem uma API oficial para isto. Se mudar algo, o programa para com um erro até ser corrigido. Todo o acesso à ESPN está num [só ficheiro](src/fantasy_nba/espn.py).
- Alguns valores são palpites que não medi, como os 50% de hipótese de jogar de quem está em dúvida hoje.
- Foi feito para as regras da nossa liga. Não o experimentei noutra.

## Como correr

Precisas do [uv](https://docs.astral.sh/uv/), que também instala a versão certa do Python. Os testes não precisam de conta nem de rede:

```
git clone https://github.com/ruivski/fantasy-nba.git
cd fantasy-nba
uv run pytest
```

Para o usar com uma liga, copia o `.env.example` para `.env` e preenche-o. Os cookies da ESPN valem como uma palavra-passe, por isso não partilhes esse ficheiro.

| Comando | O que mostra |
|---|---|
| `uv run fantasy semana` | O confronto da semana, a minha equipa e os melhores livres |
| `uv run fantasy limite` | Os jogos usados por cada equipa |
| `uv run fantasy plano` | Os meus melhores jogos até ao fim da semana |
| `uv run fantasy troca` | A melhor contratação de hoje |
| `uv run fantasy duelo` | Quem deve ganhar a semana e por quanto |
| `uv run fantasy exportar` | Escreve a minha semana para a página, só neste computador |
| `uv run fantasy olheiro` | Como correu a última noite aos meus jogadores |
| `uv run fantasy aviso` | O aviso de hoje, sem o enviar |
| `uv run fantasy prova` | Os nossos pontos comparados com os da ESPN |

`troca`, `olheiro` e `aviso` também precisam de um ficheiro `intocaveis.txt`, com um nome por linha: os jogadores que nunca quero largar.

A página de exemplo está em `web/` e precisa do [Node.js](https://nodejs.org/) 24: `npm ci` e depois `npm run dev`. Depois de `fantasy exportar`, o `npm run dev` mostra a liga a sério; a página publicada usa sempre a inventada. Só mostra um ficheiro de dados; as contas ficam todas no Python.

## Como a IA foi usada

O Claude Code escreveu quase todo o código e aparece como coautor na maioria dos commits. A primeira versão foi feita num só dia, 28 de dezembro de 2026, e é por isso que o histórico está tão concentrado.

A minha parte foi escolher o problema, tomar as decisões e testar o resultado na minha liga. O [DECISOES.md](DECISOES.md) regista cada decisão, com as alternativas e os motivos, incluindo as ideias que foram medidas e rejeitadas.

## Feito com

Python 3.14, só com `requests` e `python-dotenv` como dependências para correr. A página usa React, TypeScript e Vite. Cada pull request é verificado com pytest, mypy em modo estrito e ruff.
