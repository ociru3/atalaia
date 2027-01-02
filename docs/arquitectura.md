# Arquitectura

O programa é um único processo em Python. Não usa serviços pagos nem IA.

| Ficheiro | Função |
| --- | --- |
| `atalaia/autostream.py` | Fluxo da live: escolher, abrir, acompanhar, passar à seguinte e fechar |
| `atalaia/camara.py` | O que os dois modos partilham: ler a janela do CaptureAge, decidir e mover a câmara, esperar e pausar |
| `atalaia/assistente.py` | Só a câmara, para quem transmite à mão (`iniciar-current.bat`) |
| `atalaia/cao.py` | Decide quando o cão da live reage ao jogo |
| `atalaia/falas.py` | Lê as frases do cão, sorteia as piadas de cada jogo e conta o que sai (`registos/frases.csv`) |
| `atalaia/chat.py` | O que os jogadores escrevem, lido da gravação enquanto ela cresce |
| `atalaia/chat_live.py` | Os 106 do chat do YouTube, pela ligação do Restream |
| `atalaia/momentos.py` | Reconhece os grandes momentos da partida (ver a tabela em baixo) |
| `atalaia/castelos.py` | Segue no minimapa os castelos em construção |
| `atalaia/edificios.py` | Percebe no minimapa que um edifício foi destruído |
| `atalaia/avisos.py` | Lê os avisos que o CaptureAge escreve à esquerda |
| `atalaia/cla.py` | Partidas a decorrer dos membros do clã |
| `atalaia/escolha.py` | Regras de escolha da partida e do jogador a seguir |
| `atalaia/minimapa.py` | Leitura do minimapa: piscos, movimento e bases |
| `atalaia/zoom.py` | Põe o mapa do CaptureAge sempre no mesmo zoom |
| `atalaia/ecras.py` | Reconhece os ecrãs do jogo, o resultado e a velocidade do CaptureAge |
| `atalaia/fontes.py` | Ligação ao aoe2recs.com (Chrome) e ao OBS (WebSocket) |
| `atalaia/ler_jogos.js` | Lê as partidas da página do aoe2recs.com |
| `atalaia/janelas.py` | Janelas, rato, teclado e capturas no Windows |
| `atalaia/restream.py` | Descrição da live e painel do Restream |
| `atalaia/confronto.py` | Números do cartão head to head, buscados à parte |
| `atalaia/nome_live.py` | Título da live e citação do dia |
| `atalaia/registo.py` | Registo de cada partida e de cada escolha |
| `atalaia/noite.py` | Ensaios seguidos, sem ninguém ao PC |

## Como se reconhece um grande momento

| Momento | O que se vê | Quando se conclui |
| --- | --- | --- |
| Castelo negado | O CaptureAge desenha o castelo em obra com contorno branco e o acabado com contorno preto | O contorno branco desaparece sem passar a preto, com o adversário por perto |
| Tiro de mangonel | As colunas K/D, ECO K/D e VAL da tabela em baixo, e as unidades de cada jogador | Um jogador perde de uma vez 5 tropas, ou 3 que valiam 500 ou mais, o outro no máximo 2, e tem mangonéis |
| Mangonel a lutar | O mesmo | Numa batalha, morrem 2 ou mais tropas a quem tem mangonéis pela frente. O cão só o diz 2 vezes por partida |
| Muitas baixas | O mesmo | Mais de 5 tropas perdidas de uma vez, sem ser por um mangonel. O cão grita, 2 vezes por partida ao todo |
| Edifício destruído | O minimapa | Uma mancha da cor de um jogador, que não se mexia, piscou toda e desapareceu. Conta para os mesmos 2 gritos |
| Castelo atacado | O aviso "Castle is under attack" do CaptureAge | Aparece mais um. O cão espera pelo menos 1 minuto até o repetir |
| Conversão | O aviso "was converted by" do CaptureAge | Aparece mais um |
| Trebuchets abertos | Os quadrados das unidades, no topo do CaptureAge | O desenho passa de carroça a trebuchet erguido. O cão espera pelo menos 90 segundos até o repetir |
| Chat dos jogadores | O ficheiro da gravação, que o jogo escreve durante a partida | O relógio do CaptureAge chega à hora da mensagem. Os números só contam sozinhos na mensagem |
| 106 no YouTube | A caixa de chat do Restream | Alguém escreve só 106. A mesma espera de 10 minutos serve para o jogo e para o YouTube |
| É guerra | Os piscos do minimapa | Mais de 7 ao mesmo tempo, no mapa todo. O cão espera pelo menos 3 minutos até o repetir |
| Aldeão morto pelo javali | A coluna ECO K/D dos dois jogadores | Nos primeiros 8 minutos morre um aldeão que o adversário não matou |
| Castle ou Imperial em breve | A comida, o ouro e a idade no brasão de cada jogador, no topo | O primeiro jogador passa quase o preço da idade seguinte, e ninguém a clicou ainda. Uma vez por partida |
| Primeiro ataque | Os piscos do minimapa e as tropas, no topo | O primeiro pisco com unidades dos dois jogadores ao pé, quando já há mais tropas do que os batedores. Uma vez por partida |
| Town Center parado | A coluna IDL TC da tabela em baixo, e a idade no topo | Mais de 2 minutos ao todo antes da Castle Age, em duas leituras seguidas. Uma vez por jogador |
| Recursos a mais | O ouro, a comida e a madeira, no topo | Mais de 1000 de ouro, 1500 de comida ou 1000 de madeira em duas leituras seguidas. Uma vez por jogador e por recurso |
| Exército perdido | A tabela K/D em baixo | Morrem 5 ou mais tropas de um jogador de uma vez, sem ser por um mangonel. Só depois dos dois gritos da partida, e uma vez |
| Poucas tropas | As tropas e o relógio, no topo | Aos 20 minutos de jogo um dos jogadores tem menos de 10. Uma vez por partida |
| Feudal tarde | A idade e o relógio, no topo | Aos 13 minutos de jogo ninguém chegou à Feudal. Uma vez por partida |
| Jogo longo | O relógio, no topo | O jogo chega aos 60 minutos. Uma vez por partida |
| Batalha na Feudal | Os piscos, a idade e a estimativa de tropas na zona | Na Feudal Age, três piscos juntos e cerca de 8 tropas à volta, 3 de cada jogador. Uma vez por partida |
| Pausa | O relógio do jogo | Parado 8 segundos a meio da partida, com a internet a funcionar. Uma vez por pausa |
| Fim do jogo | O quadro do resultado, ou o minimapa parado | Passa à frente de tudo. Uma vez por partida |
| Batalha com muitas tropas | Os piscos do minimapa e as tropas no topo | Há uma batalha grande e pelo menos 30 tropas nos dois lados. Na Imperial tem outro nome |

O tiro de mangonel é uma dedução: o CaptureAge não diz que unidade matou. Nas 40 partidas gravadas só foi possível conferir os castelos negados: 4, todos verdadeiros, e nenhum falso.

Na gravação da live de 29/12 (36 partidas, 9 horas) conferiram-se os avisos escritos (147 de 149 imagens com um castelo atacado, 212 de 213 com uma conversão, nenhuma a mais), a idade de cada partida e o aldeão morto pelo javali (o único que houve). Os edifícios destruídos conferiram-se em 50 minutos dela.

Uma relíquia é um ponto sempre branco no minimapa. Quando uma unidade lhe passa por cima parece um ataque a piscar, por isso os pontos que ficam brancos muitas leituras seguidas deixam de contar.

A ligação ao chat do Restream é a que a caixa de chat dele usa, e não está documentada por eles. O código de acesso lê-se do OBS a cada arranque e nunca se escreve no registo. Se deixar de funcionar, só se perde o 106 do YouTube.

## Como a câmara decide

Em cada ciclo, de cerca de 2 segundos, o programa tira cinco imagens do minimapa. Um ponto que ora é branco ora tem a cor de um jogador é uma unidade sob ataque.

1. **Batalha grande:** três ou mais piscos na mesma região e, à volta deles, cerca de 15 tropas ao todo e pelo menos 3 de cada jogador. Fica lá até deixar de o ser. As tropas são uma estimativa: conta as unidades que se mexem no minimapa, sem passar das tropas que o CaptureAge mostra no topo para cada jogador, porque no minimapa um aldeão é igual a um soldado.
2. **Ataque:** vai ao pisco com mais unidades por perto e salta para outro a cada 15 segundos. No início do jogo, a caça também conta.
3. **Movimento:** sem piscos, procura tropas a mexer perto do adversário. O que está parado é edifício e não prende a câmara.
4. **Economia:** sem nada disso, percorre as bases do jogador escolhido.

## Registos

Cada partida cria uma pasta em `registos/` com `jogo.json` (jogadores, mapa e nome da gravação), `decisoes.jsonl` (uma linha por ciclo) e imagens do relógio e do minimapa. O ficheiro `registos/escolhas.jsonl` guarda a lista de partidas disponível em cada escolha.

## Limites conhecidos

- As posições no ecrã foram medidas a 2560x1440 e guardam-se em fracções da janela; a 1920x1080 os textos pequenos são ampliados antes de se lerem. Uma actualização do jogo, do CaptureAge ou do Restream pode obrigar a acertá-las.
- O título e a descrição dependem de cliques no painel do Restream dentro do OBS.
- As partidas do clã e dos favoritos vêm do aoe2companion.com; as restantes, só do aoe2recs.com. Aí o programa lê só a página, porque o site pede aos robôs que não usem a API.
