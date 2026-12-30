# Assistente de fantasy NBA

## A ideia numa frase

Um assistente que vê todos os dias a minha equipa na ESPN e me diz no Discord que jogadas vale a pena fazer e como correu a noite aos meus jogadores.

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

O valor de um jogador esta semana não é a média dele, nem a média vezes os jogos que faltam. É o que ele acrescenta aos **melhores jogos da semana**:

1. Para cada jogador e cada dia com jogo: pontos esperados = pontos previstos por jogo x probabilidade de jogar.
2. Escolher os jogos com mais pontos esperados que cabem nas posições de cada dia, sem passar o limite de jogos da semana (34 com 7 dias).
3. Ganho de uma troca = melhor semana com a troca - melhor semana sem ela.

Escolher o melhor cinco de cada dia em separado não chega: pode gastar o limite em jogos fracos no início da semana e deixar de fora jogos bons no fim.

Falta decidir como contar o que se perde nas semanas seguintes ao largar um jogador.

Uma troca só é sugerida se o ganho esperado passar um mínimo (a definir com dados). Sem nada a fazer e sem jogos meus na noite anterior, não há notificação.

## Fases

### 0. Provar que os dados chegam

- [x] Ler a minha equipa, os jogadores livres e o confronto da semana.
- [x] Confirmar que os pontos calculados por mim batem certo com os da ESPN.

Se isto falhar, para-se aqui e repensa-se o projeto.

### 1. Versão que já uso

- [ ] **Primeira funcionalidade: aviso do limite de jogos, para as 6 equipas.** Hoje o gestor da liga conta os jogos à mão e avisa o grupo.
  - Jogos já usados + titulares com jogo hoje, comparados com o limite da semana (34, 29 ou 24). Só há mensagem se alguém for passar.
  - Feito: `uv run fantasy limite` mostra a contagem e `uv run fantasy mensagem` escreve o texto para o grupo. Falta correr sozinho.
  - O programa manda o texto pronto a colar no WhatsApp do grupo. Sem envio automático para o WhatsApp.
  - Dizer a que horas foi lido: o cinco pode mudar até à hora de cada jogo.
- [ ] Escolher os melhores jogos da semana, com as posições de cada dia e o limite de jogos. Começa com a média da época como previsão.
- [ ] Calcular o ganho de cada troca possível com os livres.
- [ ] Guardar cada sugestão antes de se saber o resultado, com a hora, as previsões e os livres desse momento. É o que permite medir o acerto mais tarde, e não se recupera depois.
- [ ] Uma mensagem por dia com, no máximo, 3 coisas: lesionado a jogar, titular sem jogo, melhor troca.
- [ ] Correr sozinho todos os dias, sem o meu computador ligado.

### 2. Previsão e avaliação

- [ ] Guardar o histórico numa base de dados.
- [ ] Ir buscar os jogos das épocas passadas à parte pública da ESPN, sem login.
- [ ] Previsão própria: minutos previstos x pontos por minuto. Os minutos olham para os jogos mais recentes, os pontos por minuto para um período longo.
- [x] Testar adversário e dias de descanso. Ficou só o adversário (ver `DECISOES.md`).
- [ ] Voltar a medir os dias seguidos com mais jogos, em fevereiro.
- [ ] Comparar com duas referências simples: a média da época e a projeção da ESPN.
- [ ] Medir as sugestões guardadas na fase 1: quantos pontos deram a mais ou a menos?
- [ ] Simular semanas passadas: quantos pontos teria ganho se seguisse as sugestões?

Ao testar com o passado, usar só o que se sabia naquele dia. Senão os resultados saem bons demais e não valem nada.

### 3. Ajudar a ganhar a semana

Por esta ordem. Se o tempo faltar, corta-se pelo fim.

- [x] Olheiro: quem teve uma grande noite e quem está em má fase.
- [x] Duelo da semana: diferença de pontos prevista e os pontos fracos do adversário. A probabilidade de ganhar foi medida e ficou de fora (ver `DECISOES.md`).
- [x] Página pública com o duelo, o olheiro e o conselho do dia, com uma liga inventada.
- [x] A mesma página com a minha liga, só no meu computador (`fantasy exportar`).
- [ ] A página com a minha liga no telemóvel, atrás de um login. Falta a publicação automática, que espera por um horário mais certo.
- [ ] Radar de jogadores livres e pontos que ficaram no banco.
- [ ] Plano das contratações da semana, com o que se perde nas semanas seguintes.
- [ ] Alerta de última hora, se um titular ficar de fora. Precisa de um agendamento mais certo do que o do GitHub.
- [ ] Balanço das sugestões guardadas.

### 4. Extra

- [ ] Abrir aos outros 5 da liga (ou não, que há uma camisola em jogo).

## Tecnologia proposta

| Parte | Escolha | Porquê |
|---|---|---|
| Linguagem | Python | É a linguagem habitual em dados e previsões |
| Dados da liga | Pedidos nossos à ESPN, com `requests` | Um dado em falta dá erro, em vez de contar como 0 |
| Histórico de jogos | Parte pública da ESPN | As mesmas estatísticas que já lemos, sem login e sem outra biblioteca |
| Base de dados | SQLite, depois PostgreSQL se fizer falta | Zero configuração no início |
| Notificações | Webhook do Discord | Já o uso, e não precisa de bot |
| Correr todos os dias | GitHub Actions agendado | Não precisa de servidor |

## Riscos

- **A ESPN não tem uma API oficial para isto.** Se mudar algo, o programa pode deixar de funcionar. Todo o acesso à ESPN fica num só módulo, para ser fácil de trocar.
- **Liga privada precisa dos cookies `espn_s2` e `SWID`.** Valem como login: só em `.env` ou nos secrets do GitHub, nunca no código nem num chat.
- **Os cookies expiram.** O programa tem de avisar quando a ESPN recusar o acesso, em vez de ficar calado.
- **Só lê.** O assistente sugere, eu faço a troca na app da ESPN.
- **Lesões mudam em cima da hora.** A mensagem deve dizer a que horas foram lidos os dados.

## Está pronto quando

- corre sozinho há várias semanas;
- há um número honesto a comparar com as referências, mesmo que não seja brilhante;
- o README explica o problema, a arquitetura e os resultados em 2 minutos;
- consigo explicar todas as decisões sem abrir o código.
