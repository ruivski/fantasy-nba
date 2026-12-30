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
- O dia em que se atinge o limite conta todo, por isso dá para o passar (até 37 em 34). Nos dias seguintes, nenhum jogo contou.

## 2026-12-28: separar os pontos dos jogos das correções manuais
- **Alternativa:** comparar só com o total final da ESPN.
- **Motivo:** o gestor da liga retira pontos à mão a quem passa o limite. O total final é a soma dos dias mais o `adjustment`, e a prova tem de verificar as duas partes.
- **O que vimos em 9 confrontos fechados:** 8 casos acima do limite e 2 correções, de -48 e -86. Batem certo com as maiores pontuações do dia em que se atingiu o limite, arredondadas à unidade. Foram os 2 únicos casos em que a correção mudava o vencedor.
- **Consequência para as sugestões:** passar o limite não dá vantagem. Um jogo a mais pode custar a melhor pontuação desse dia.

## 2026-12-28: falhados e duplos-duplos calculados por nós
- **Alternativa:** usar os valores que a ESPN já traz prontos.
- **Motivo:** a prova fica mais forte, porque só partimos das contagens do jogo. E a fase 2 vai precisar disto, porque uma previsão não traz duplos-duplos feitos.
- **Resultado:** nos 1903 jogos disputados pelos plantéis nos 9 confrontos fechados, os pontos são iguais aos da ESPN. Não houve nenhum quádruplo-duplo, por isso essa regra só está testada com dados inventados.

## 2026-12-28: a prova da fase 0 é de baixo para cima
- **Alternativa:** comparar só o total final de cada confronto.
- **Motivo:** dois erros podem anular-se num total. Comparamos cada jogo, cada dia, cada total, o número de jogos e o vencedor. Os testes estragam os dados de propósito para confirmar que a prova apanha cada tipo de erro.
- **Resultado em 9 confrontos fechados:** 1903 jogos, 372 dias, 54 totais, 54 contagens de jogos e 27 vencedores, sem diferenças. A fase 0 passa.
- **O que isto não prova:** as estatísticas e os totais vêm ambos da ESPN. Prova que percebemos as regras, não que os dados de origem estão certos.
- **Verificação noutra fonte (pequena):** no jogo de Wembanyama de 4 de novembro, a FantasyData tem os mesmos valores, exceto as faltas, que não mostra. No de Jokic desse dia, a notícia da AP confirma pontos, ressaltos e assistências. No de Wembanyama de 21 de novembro, a AP dá 18 ressaltos, como a ESPN, e a Bleacher Report dá 19.

## 2026-12-28: o que aprendemos com projetos parecidos
Lemos seis projetos. O mais próximo é o [dsaw04/espn-fantasy-bot](https://github.com/dsaw04/espn-fantasy-bot). Não tem licença, por isso usamos ideias e não copiamos código.

**Histórico pela parte pública da ESPN**
- **Alternativa:** a biblioteca `nba_api`.
- **Motivo:** o site da NBA não responde a muitos servidores na nuvem. A ESPN dá as mesmas estatísticas que já lemos, sem login. Experimentámos com três jogadores em cada uma das duas últimas épocas.
- **Por testar:** se o histórico está completo e se inclui os jogadores que já saíram da liga.

**Previsão por minutos x pontos por minuto**
- **Alternativa:** prever logo o total de pontos, com um modelo mais complexo.
- **Motivo:** os minutos mudam depressa e o rendimento por minuto muda devagar. O autor desse projeto diz ter baixado o erro de 6,83 para 6,40 pontos por jogo face à média da época. Não reproduzimos esses números, e a pontuação dele é outra.

**Guardar cada sugestão antes do resultado**
- **Alternativa:** só simular o passado.
- **Motivo:** uma simulação pode usar, sem querermos, coisas que ainda não se sabiam. Uma sugestão guardada antes do jogo não.
- **Por decidir na fase 1:** onde guardar. Tem dados da liga, por isso não pode ir para um repositório público.

**Escolher os melhores jogos da semana inteira**
- **Alternativa:** o melhor cinco de cada dia em separado, como faz esse projeto.
- **Motivo:** com um limite de jogos, um jogo fraco à segunda pode tirar o lugar a um bom ao domingo. Não encontrámos código para esse limite em nenhum dos seis.

**O que fica de fora:** trocas entre equipas, aplicação para telemóvel, redes neuronais e recolha de outros sites. Não respondem ao problema da liga e tornam o projeto difícil de explicar.

## 2026-12-28: calcular nós as semanas e o limite
- **Alternativa:** esperar pelo aviso de limite atingido da ESPN.
- **Motivo:** a ESPN só avisa depois de atingido, e nós queremos avisar antes. Também não diz que dias tem um confronto que ainda não acabou.
- **Como:** semanas de segunda a domingo, a partir do calendário da NBA. As duas que a pausa do All-Star atravessa contam como uma. Se o número de semanas não for o da liga, dá erro.
- **Verificado:** os dias dos 10 primeiros confrontos são iguais aos da ESPN, e o limite calculado concorda com o aviso dela nos 60 casos.
- **Por confirmar em fevereiro:** o confronto 18 (All-Star), com 14 dias mas só 8 com jogos. Calculamos 38, arredondando para baixo; se a ESPN arredondar à unidade mais próxima, são 39.

## 2026-12-28: quem está em dúvida conta como se jogasse
- **Alternativa:** contar só quem está dado como apto.
- **Motivo:** é melhor avisar a mais do que deixar passar. Só quem está dado como fora não conta.
- **Repetido nos 9 confrontos fechados:** 12 avisos. Apanhou as 8 vezes em que uma equipa passou mesmo o limite e deu 4 avisos a mais. Aqui contaram todos os titulares com jogo, porque o estado de lesão desses dias não se recupera, e usou-se o cinco final de cada dia. Com o cinco lido horas antes, pode falhar mais.

## 2026-12-28: escolher os melhores jogos indo sempre ao melhor que ainda cabe
- **Alternativa:** uma biblioteca de otimização, ou experimentar todas as combinações.
- **Motivo:** aqui o método simples dá sempre o ótimo, porque aceitar um jogo bom nunca obriga a perder mais do que um pior (os conjuntos que cabem formam um matroide). Não precisa de biblioteca nova.
- **Verificado:** igual a experimentar todas as combinações em 100 casos sorteados.

## 2026-12-28: a primeira previsão é a média da época
- **Alternativa:** um modelo com forma recente, minutos e adversário. Fica para a fase 2, e tem de ganhar a esta.
- **Lesões:** quem está fora vale 0 até mudar de estado, porque não lemos a data de regresso. Quem está em dúvida vale metade no jogo de hoje. Este 0,5 é um palpite, por medir.
- **Repetido nos 9 confrontos fechados:** a minha equipa fazia 10 188 pontos em vez de 10 096 (+10 por semana). Nas 6 equipas juntas, +14 por equipa e semana, mas em duas delas ficava pior.
- **Cuidado com este número:** a repetição já sabia quem jogou em cada dia, por isso é otimista.

## 2026-12-28: lista de intocáveis em vez de calcular o valor até ao fim da época
- **Alternativa:** comparar a média de cada jogador com a do melhor livre, vezes os jogos que faltam. Falha com lesionados, porque não sabemos quando voltam.
- **Como:** `intocaveis.txt`, um nome por linha, fora do repositório. Um nome que não esteja na equipa dá erro: ignorá-lo deixava o jogador desprotegido por um engano a escrever.
- **Limite desta escolha:** o ganho só olha para a semana atual. Quem não está na lista pode sair por um jogador de média pior com mais jogos; o ecrã avisa.

## 2026-12-28: o ganho de uma troca é a diferença entre dois planos
- **Alternativa:** média do jogador vezes o número de jogos dele.
- **Motivo:** essa conta exagera, porque inclui jogos que ficavam no banco ou não cabiam no limite.
- **Regras da ESPN respeitadas:** máximo de 4 postes, jogadores que não se podem largar, jogadores em espera e plantel fechado depois do primeiro jogo do dia.

## 2026-12-28: sugestões guardadas num ficheiro local
- **Alternativa:** base de dados. É demais para uma linha por dia.
- **Como:** `dados/sugestoes.jsonl`, fora do repositório. Guarda também os dias sem sugestão, para a avaliação não olhar só para os casos bons.

## 2026-12-28: quando um intocável deixa de o ser
- **Má forma:** média dos últimos 30 dias mais de 15% abaixo da média da época, com pelo menos 8 jogos.
- **Lesão longa:** dado como fora, com regresso previsto daqui a 30 dias ou mais (ou só na próxima época), e com o IR cheio.
- **Se a ESPN não der** a data de regresso ou os jogos dos 30 dias, continua protegido.

## 2026-12-28: a previsão passa a olhar para os minutos e para os colegas ausentes
- **Substitui** a média simples da época, escolhida no mesmo dia.
- **Porquê:** o Murray-Boyles parecia uma descoberta, mas só passou a titular quando o Barnes se lesionou. Nem a média da época nem os últimos jogos percebem isso.
- **Como:** pontos por minuto da época, vezes os minutos esperados. Os minutos esperados são a média da época, mais 20% da diferença para os últimos 5 jogos, mais 0,04 por cada minuto a mais de colegas importantes em falta.
- **Alternativa:** seguir a forma recente. É pior: exagera.
- **Medido:** os dois números foram afinados nos dias 1 a 47 e medidos nos dias 48 a 69 (1337 jogos, 169 jogadores com média de 20 pontos ou mais). Erro médio por jogo: média da época 8,99; esta previsão 8,92; últimos 5 jogos 9,49. O ganho é pequeno (0,07, com intervalo de 95% entre 0,01 e 0,14).
- **Quem está em grande forma** (138 jogos): a média da época fica 2,7 pontos abaixo, os últimos 5 jogos 6,5 acima, e esta previsão 1,4 abaixo.
- **Cuidado:** a medição sabia que colegas iam faltar nesse dia. A sério só temos o estado de lesão, que pode estar errado.

## 2026-12-28: usar a data de regresso da ESPN
- **Porquê:** antes, quem estava fora valia 0 a semana toda.
- **Como:** vale 0 até à data prevista e metade a partir daí. O 0,5 é um palpite: não há datas antigas para medir se a ESPN acerta.
- **Onde:** só vem no pedido público com os jogos de cada jogador, que não leva cookies.

## 2026-12-28: o adversário entra na previsão, os dias seguidos não
- **Regra combinada antes de medir:** só entra o que baixar o erro. Afinado nos dias 1 a 47, medido nos dias 48 a 69 (1337 jogos), com um intervalo de 95% para o ganho.
- **Adversário: entra.** O erro desce de 8,92 para 8,87. Ganho de 0,05, com intervalo entre 0,01 e 0,10. Conta: pontos feitos contra cada equipa a dividir pelo que esses jogadores fazem em média, puxado para 1 enquanto há poucos jogos.
- **Render menos no segundo de dois dias seguidos: não entra.** Nos dias de medição rendiam 5% menos, mas nos de afinação não havia diferença nenhuma. O ganho era de 0,01, quase zero.
- **Faltar mais ao segundo de dois dias seguidos: ainda não entra.** Faltam mais (12% contra 6% nos dias de medição, 17% contra 5% nos de afinação), mas o ganho na previsão ainda pode ser acaso (o intervalo inclui zero). Voltar a medir em fevereiro.
- **Jogar sempre bem contra uma equipa: não entra.** Em 758 casos, o que um jogador fez antes contra uma equipa não diz nada sobre o jogo seguinte (correlação de -0,002).
- **Cuidado:** já usei os mesmos dias de medição para várias escolhas, o que torna os ganhos um pouco otimistas. A prova a sério são as sugestões guardadas a partir de hoje.

## 2026-12-28: aviso diário no GitHub Actions
- **Alternativa:** Agendador de Tarefas do Windows. Os cookies não saíam do computador, mas só corria com ele ligado.
- **Testado antes:** a ESPN respondeu a 6 pedidos públicos em 6 feitos do GitHub, sem cookies. Com cookies ainda não foi testado.
- **Risco aceite:** os cookies ficam nos segredos do GitHub. Se fugirem, mudar a palavra-passe da ESPN e tirá-los de lá.
- **Hora:** 14h07 de Lisboa, de outubro a abril. O primeiro jogo mais cedo é às 15h e o GitHub atrasa-se mais à hora certa.
- **Dados:** o `intocaveis.txt` e as sugestões ficam no ramo `dados`, que tem de sair antes de o repositório ser público.

## 2026-12-28: avisar pelo Discord, com uma mensagem por dia no máximo
- **Alternativas:** Telegram (não uso), ntfy, email e WhatsApp (a via oficial é para empresas, as outras podem bloquear o número).
- **Só avisa se houver algo a fazer:** troca de 5 pontos ou mais, mudança no cinco de 3 ou mais, ou alguém a passar o limite. Os 5 e os 3 são palpites.
- **O silêncio não pode querer dizer "avariou":** as falhas também são enviadas, e no primeiro dia de cada semana há sempre mensagem.

## 2026-12-29: README em inglês e português, a dizer como a IA foi usada
- **Alternativa:** só em inglês, ou não falar da IA.
- **Motivo:** o inglês é o principal porque chega a mais gente. O preço de ter os dois: cada mudança tem de ser feita em ambos. O histórico mostra tudo feito num dia e o Claude como coautor: explica-se no README, não se esconde nem se reescreve.
- **Imagens:** o texto é escrito pelo código do projeto, com jogadores e equipas inventados.
- **O que não se promete:** que dá vantagem. A previsão só é cerca de 1% melhor do que a média da época.

## 2026-12-29: o aviso diário corre num segundo repositório, privado
- **Alternativa:** manter tudo num só repositório. Privado, ninguém via o código; público, viam-se os intocáveis e as sugestões.
- **Motivo:** o código pode ser público e os dados não. Além disso, num repositório público o GitHub desliga as tarefas agendadas após 60 dias sem atividade.
- **Como:** o privado vai buscar o código ao `main` deste, corre-o e guarda lá a sugestão. Enquanto este for privado, usa uma chave temporária que só lê.
- **Custo:** um erro no `main` chega ao aviso do dia seguinte.

## 2026-12-30: não mexer em quem já começou a jogar
- **O que aconteceu:** um aviso às 3h25 mandou pôr no cinco um jogador com o jogo já começado. Com os atrasos do GitHub, podia repetir-se.
- **Como:** a ESPN diz que jogadores já não podem mudar de lugar (`lineupLocked`). Os titulares ficam onde estão e quem ficou no banco já não entra nesse dia.
- **Alternativa:** comparar as horas dos jogos com o relógio. Falha se um jogo for adiado.
- **Verificado:** numa noite, o campo estava ligado nos 50 jogadores das 6 equipas com jogo já começado e desligado nos 34 sem jogo.
- **Por confirmar:** um dia com alguns jogos já começados e outros ainda não.

## 2026-12-30: um travão antes de cada push
- **O que aconteceu:** a lista de intocáveis esteve num ramo à parte. O ramo foi apagado antes de o repositório ser público, mas a página Activity do GitHub continuou a mostrar os commits.
- **Como:** o `.githooks/pre-push` recusa ficheiros privados, o que pareça um segredo e pushes diretos para o `main`. Vê todos os commits novos, e não só o último.
- **Alternativa:** verificar no CI. Num repositório público é tarde: quando o CI corre, já se vê.
- **Limites:** só apanha o que está na lista, tem de ser instalado em cada computador e pode ser ignorado de propósito.
- **Verificado:** 13 casos numa cópia, incluindo um ramo sem ligação aos outros e um ficheiro já apagado.

## 2026-12-30: um olheiro todos os dias, por baixo do que há a fazer
- **Substitui** a regra "só avisa se houver algo a fazer", de 28/12.
- **Alternativas:** só à segunda-feira, ou só em casos graves. Escolhi todos os dias porque tem mais graça.
- **Risco:** com uma mensagem diária é mais fácil começar a ignorá-las. Por isso as ações vêm primeiro e o olheiro tem 4 linhas no máximo. `OLHEIRO_TODOS_OS_DIAS = False` volta ao modo antigo.
- **Sem IA:** as frases são escritas por nós e os números vêm dos dados.

## 2026-12-30: uma má fase não chega para aconselhar uma troca
- **Regra combinada antes de medir:** "considera trocar" só entrava se quem perdeu minutos rendesse depois menos do que quem os manteve.
- **Má fase:** última noite 30% ou mais abaixo do normal e últimos 5 jogos 15% ou mais. O normal é a média dos jogos anteriores a esses 5. Perder minutos é jogar menos 15% ou mais.
- **Medido** nos dias 1 a 69, com jogadores de 20 pontos ou mais: 163 casos. Nos 5 jogos seguintes, quem perdeu minutos (33 casos) ficou 10% abaixo do normal e quem os manteve (130) ficou 7% abaixo. A diferença é de 3 pontos percentuais, com intervalo de 95% entre -10 e +4. Pode ser acaso, por isso não entra.
- **Outra conta:** só com um caso por má fase, a diferença sobe para 8 pontos (entre 0 e 15). Não troquei de critério depois de ver o resultado. Voltar a medir em fevereiro.
- **"É azar, espera" também não entra:** quem manteve os minutos continuou abaixo do normal.
- **O que ficou:** o olheiro descreve. Só fala em trocar quando a conta da semana já encontrou um livre que dá 5 pontos ou mais no lugar desse jogador.

## 2026-12-30: o duelo da semana mostra pontos, não uma percentagem
- **Regra combinada antes de medir:** a probabilidade de ganhar só entrava se errasse menos do que uma conta simples (pontos feitos mais a média da época vezes os jogos que faltam).
- **Medido** nos 27 confrontos fechados até ao dia 62, dia a dia (186 previsões). Com a nota de Brier, em que menos é melhor e uma moeda ao ar dá 0,25: a nossa 0,183, a simples 0,178. Não ganhou, por isso não entra.
- **Também era confiante demais:** quando dizia 90% ou mais, o favorito ganhava 87% das vezes.
- **O que ficou:** a diferença de pontos prevista, ao lado do erro médio que ela teve nessa altura da semana (de 105 pontos com 7 dias por jogar até 35 no último). Nesses mesmos confrontos, quando a diferença passava o erro médio, o favorito ganhou 77 em 93; abaixo disso, 61 em 93. A tabela foi feita com os mesmos dados, por isso estes números são otimistas.
- **O adversário põe sempre o melhor cinco:** a alternativa era ficar com o de hoje, que falha assim que ele mexer. Ninguém conta com contratações.
- **Lesões na medição:** a ESPN não guarda o estado de cada dia. Contou como fora quem tinha faltado aos 2 últimos jogos da equipa.
- **Limites:** 27 confrontos são poucos. Em 2 deles, a correção manual do limite mudou o vencedor. Depois de os jogos do dia começarem, o duelo ainda os trata como previsão, e avisa.
- **Quando aparece:** no aviso, só se já houver mensagem. Não cria mensagens novas.

## 2026-12-30: a página mostra a semana como um campo, dia a dia
- **Alternativa:** um painel com cartões (duelo, conselho, olheiro, limite). Vê-se tudo sem clicar, mas parece-se com muitos outros.
- **Motivo:** o problema da liga é escolher que jogos usar em cada dia. A página tem a forma dessa decisão: a minha metade, a linha com os dias e a metade do adversário.
- **Telemóvel primeiro:** os dias são linhas. No computador passam a colunas.
- **As minhas bolas são cheias e as do adversário são anéis:** assim não depende só da cor.

## 2026-12-30: a página só mostra, as contas ficam no Python
- **Como:** a página lê um ficheiro JSON com o formato de `web/src/semana.ts`. Se o exemplo não tiver esse formato, não compila.
- **Alternativa:** calcular também em TypeScript. Ficavam duas versões das mesmas contas, que podiam deixar de concordar.
- **Exemplo escrito à mão:** a alternativa era inventar uma liga inteira e passá-la pelo programa. Dava um resultado real, mas muito trabalho antes de haver alguma coisa para ver.
- **Só dados inventados em público:** a minha semana ficará em `minha-semana.json`, que o Git ignora e o travão de push recusa.
- **Bibliotecas:** React, TypeScript e Vite. Sem biblioteca de gráficos nem letras de outros sites: a página não faz pedidos a terceiros.
- **Link privado com a minha liga:** adiado. Precisava de outro serviço, com login e com os dados da liga lá dentro.

## 2026-12-30: o Discord e a página usam as mesmas ações
- **Como:** o `aviso.py` prepara cada ação com título e detalhes. O Discord escreve-as como texto e o `fantasy exportar` põe-nas no ficheiro da página.
- **Alternativa:** a página interpretar o texto do Discord. Mexia em menos código, mas partia-se sempre que uma frase mudasse.
- **Verificado:** os testes que já havia para o aviso passaram sem alterações.
- **O dia de hoje conta como previsão:** a ESPN já envia os pontos de hoje, mas a meio dos jogos. O duelo também só usa os pontos até ontem.
- **Semana sem adversário:** o comando avisa e não escreve nada. Adaptar a página aos playoffs fica para quando for preciso.

## 2026-12-30: a minha liga nunca entra na página pública
- **Como:** a página só procura o `minha-semana.json` em desenvolvimento. Se ele aparecesse na versão a publicar, não compilava. O Git e o travão de push já o recusavam.
- **Verificado:** com o ficheiro real na pasta, nenhum dos nomes dele apareceu na versão compilada.

## 2026-12-30: a página passa a abrir com uma camisola
- **Substitui** o campo com bolas, do mesmo dia. As bolas contavam jogos, não pontos, o adversário quase não aparecia e o que fazer hoje ficava escondido num painel.
- **Porquê uma camisola:** é o prémio da liga. Leva o nome de quem vai à frente e, como número, os pontos de vantagem.
- **Ordem:** quem deve ganhar, o que fazer hoje, a noite anterior, a semana dia a dia e o limite de jogos.
- **Barras em pontos para as duas equipas:** cheias se já contaram, às riscas se são previsão. Assim não depende só da cor.
- **A faixa do duelo** mostra o erro médio à volta da diferença prevista. Se passa o meio, está em aberto.
- **Algarismos desenhados por nós:** são iguais em todos os aparelhos e não é preciso descarregar um tipo de letra.

## 2026-12-30: a minha liga no telemóvel, num site privado do Vercel
- **Substitui** o adiamento do link privado, do mesmo dia. Uma página que só abre no computador acabava por ser pouco usada.
- **O login é do serviço, não nosso:** escrever um login próprio era mais código e mais risco para uma só pessoa.
- **Alternativas:** o Cloudflare Access também é grátis e deixa entrar amigos por email, mas pede dados de pagamento e dá mais trabalho a configurar. No GitHub Pages, uma página privada exige um plano de empresa. Aceder ao meu computador à distância obrigava a tê-lo sempre ligado.
- **Medido com a liga inventada, antes de haver dados reais:** com a proteção em "All Deployments", os 3 endereços mandam para o login, e os ficheiros internos também. A opção normal pode deixar o endereço principal aberto.
- **Custo:** os nomes da liga passam a estar num serviço externo, atrás do login.
- **Ainda sem publicação automática:** vai depender da tarefa diária, que se atrasa horas. Primeiro resolve-se o horário.

## 2026-12-30: duas versões da página, e cada uma recusa os dados da outra
- **Como:** `npm run build` faz a pública e `npm run build:privada` a que leva a minha liga. A pública não compila com os dados reais, e a privada não compila sem eles.
- **Alternativa:** uma só versão que descarrega os dados ao abrir. Era mais simples, mas um engano na configuração chegava para os pôr no site público.
- **Verificado:** os dois erros, provocados de propósito. A pasta da versão privada é ignorada pelo Git e recusada pelo travão de push.
