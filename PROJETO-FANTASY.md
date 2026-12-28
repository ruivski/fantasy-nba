# Assistente de fantasy NBA

## A ideia numa frase

Um assistente que vê todos os dias a minha equipa na ESPN e me manda uma notificação só quando há uma jogada que vale a pena fazer.

## Contexto

- Liga na ESPN, 6 amigos, na brincadeira. Os que perdem pagam juntos uma camisola da NBA a quem ganha.
- Cada estatística vale pontos e os confrontos são semanais.
- Com só 6 equipas sobram bons jogadores livres, por isso as trocas com o mercado devem ser onde mais se ganha.

### Regras da liga (página de definições, 2026-12-28)

- Privada, formato Head to Head Points. O ID fica no `.env`.
- 13 jogadores: 10 titulares (PG, SG, SF, PF, C, G, F, 3 UTIL) e 3 no banco. Mais 1 lugar IR (lesionados). Máximo de 4 postes (C).
- Máximo de 34 jogos por confronto de 7 dias. A ESPN guarda 4,857 por dia com jogos NBA: com 6 dias são 29, com 5 são 24. O dia em que se atinge conta todo e nos dias seguintes nenhum jogo conta.
- **Regra da casa:** se uma equipa passar o limite, o gestor da liga retira à mão as maiores pontuações, tantas quantos os jogos a mais. A correção aparece no campo `adjustment` da ESPN.
- 7 contratações por confronto de 7 dias (1 por dia; por confirmar se também desce em semanas curtas). Espera de 1 dia nos waivers (jogadores acabados de largar).
- A lista de jogadores que não se podem largar está ativa. A proteção de lesionados está desligada.
- 20 confrontos na época regular, depois 2 rondas de playoffs de 2 semanas.

| Estatística | Pontos | Estatística | Pontos |
|---|---|---|---|
| Ponto (PTS) | 1 | Lançamento falhado (FGMI) | -0,3 |
| Triplo marcado (3PM) | 1 | Triplo falhado (3PMI) | -0,75 |
| Ressalto ofensivo (OREB) | 1,5 | Lance livre falhado (FTMI) | -0,25 |
| Ressalto defensivo (DREB) | 1 | Perda de bola (TO) | -0,5 |
| Assistência (AST) | 1,75 | Falta pessoal (PF) | -0,25 |
| Roubo de bola (STL) | 2 | Falta técnica (TF) | -1 |
| Desarme (BLK) | 2 | Falta flagrante (FF) | -1 |
| Duplo-duplo (DD) | 2 | Expulsão (EJ) | -1 |
| Triplo-duplo (TD) | 5 | Desqualificação (DQ) | -1 |
| Quádruplo-duplo (QD) | 10 | Vitória da equipa NBA (TW) | 3 |

## A regra central

O valor de um jogador esta semana não é só a média dele:

    pontos esperados = pontos previstos por jogo x jogos que faltam na semana x probabilidade de jogar

Uma troca só é sugerida se o ganho esperado passar um mínimo (a definir com dados). Sem nada útil para dizer, não há notificação.

Atenção: jogos a mais não contam se já não houver lugar no cinco nesse dia. O cálculo tem de ser feito dia a dia, com as posições.

## Fases

### 0. Provar que os dados chegam

- [x] Ler a minha equipa, os jogadores livres e o confronto da semana.
- [x] Confirmar que os pontos calculados por mim batem certo com os da ESPN.

Se isto falhar, para-se aqui e repensa-se o projeto.

### 1. Versão que já uso

- [ ] **Primeira funcionalidade: aviso do limite de jogos, para as 6 equipas.** Hoje o gestor da liga conta os jogos à mão e avisa o grupo.
  - Jogos já usados + titulares com jogo hoje, comparados com o limite da semana (34, 29 ou 24). Só há mensagem se alguém for passar.
  - O programa manda o texto pronto a colar no WhatsApp do grupo. Sem envio automático para o WhatsApp.
  - Dizer a que horas foi lido: o cinco pode mudar até à hora de cada jogo.
- [ ] Calcular os pontos esperados até ao fim da semana, para a minha equipa e para os livres.
- [ ] Uma mensagem por dia com, no máximo, 3 coisas: lesionado a jogar, titular sem jogo, melhor troca.
- [ ] Correr sozinho todos os dias, sem o meu computador ligado.

### 2. A parte forte para o CV

- [ ] Guardar o histórico numa base de dados.
- [ ] Previsão própria de pontos por jogo (forma recente, minutos, adversário, dias de descanso).
- [ ] Comparar com duas referências simples: a média da época e a projeção da ESPN.
- [ ] Simular semanas passadas: quantos pontos teria ganho se seguisse as sugestões?

Ao testar com o passado, usar só o que se sabia naquele dia. Senão os resultados saem bons demais e não valem nada.

### 3. Extra

- [ ] Página simples com o confronto da semana e o acerto das sugestões.
- [ ] Abrir aos outros 5 da liga (ou não, que há uma camisola em jogo).

## Tecnologia proposta

| Parte | Escolha | Porquê |
|---|---|---|
| Linguagem | Python | Já existem bibliotecas para a ESPN e para a NBA, e acrescenta algo ao Java, C# e TypeScript do CV |
| Dados da liga | `espn-api` | Tem equipas, jogadores livres, lesões, calendário e projeções |
| Dados da NBA | `nba_api` | Histórico de jogos para a fase 2 |
| Base de dados | SQLite, depois PostgreSQL se fizer falta | Zero configuração no início |
| Notificações | Bot de Telegram | Simples e grátis |
| Correr todos os dias | GitHub Actions agendado | Não precisa de servidor |

## Riscos

- **A `espn-api` não é oficial.** Se a ESPN mudar algo, pode partir. Todo o acesso à ESPN fica num só módulo, para ser fácil de trocar.
- **Liga privada precisa dos cookies `espn_s2` e `SWID`.** Valem como login: só em `.env` ou nos secrets do GitHub, nunca no código nem num chat.
- **Só lê.** O assistente sugere, eu faço a troca na app da ESPN.
- **Lesões mudam em cima da hora.** A mensagem deve dizer a que horas foram lidos os dados.

## Está pronto para o CV quando

- corre sozinho há várias semanas;
- há um número honesto a comparar com as referências, mesmo que não seja brilhante;
- o README explica o problema, a arquitetura e os resultados em 2 minutos;
- consigo explicar todas as decisões sem abrir o código.
