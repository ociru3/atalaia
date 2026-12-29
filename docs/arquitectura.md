# Arquitectura

O programa é um único processo em Python. Não usa serviços pagos nem IA.

| Ficheiro | Função |
| --- | --- |
| `atalaia/autostream.py` | Fluxo da live: escolher, abrir, acompanhar, passar à seguinte e fechar |
| `atalaia/camara.py` | O que os dois modos partilham: ler a janela do CaptureAge, decidir e mover a câmara, esperar e pausar |
| `atalaia/assistente.py` | Só a câmara, para quem transmite à mão (`iniciar-current.bat`) |
| `atalaia/cao.py` | Decide quando o cão da live reage ao jogo |
| `atalaia/momentos.py` | Reconhece castelos negados, tiros de mangonel e aldeões mortos pelo javali |
| `atalaia/castelos.py` | Segue no minimapa os castelos em construção |
| `atalaia/cla.py` | Partidas a decorrer dos membros do clã |
| `atalaia/escolha.py` | Regras de escolha da partida e do jogador a seguir |
| `atalaia/minimapa.py` | Leitura do minimapa: piscos, movimento e bases |
| `atalaia/ecras.py` | Reconhece os ecrãs do jogo, o resultado e a velocidade do CaptureAge |
| `atalaia/fontes.py` | Ligação ao aoe2recs.com (Chrome) e ao OBS (WebSocket) |
| `atalaia/ler_jogos.js` | Lê as partidas da página do aoe2recs.com |
| `atalaia/janelas.py` | Janelas, rato, teclado e capturas no Windows |
| `atalaia/restream.py` | Descrição da live e painel do Restream |
| `atalaia/nome_live.py` | Título da live |
| `atalaia/registo.py` | Registo de cada partida e de cada escolha |
| `atalaia/noite.py` | Ensaios seguidos, sem ninguém ao PC |

## Como se reconhece um grande momento

| Momento | O que se vê | Quando se conclui |
| --- | --- | --- |
| Castelo negado | O CaptureAge desenha o castelo em obra com contorno branco e o acabado com contorno preto | O contorno branco desaparece sem passar a preto, com o adversário por perto |
| Tiro de mangonel | As tropas de cada jogador, no topo | Um jogador perde 6 ou mais entre duas leituras, o outro quase nenhuma, e tem mangonéis entre as suas unidades |
| Aldeão morto pelo javali | Os aldeões de cada jogador, no topo | Nos primeiros 8 minutos falta um aldeão que não volta, e o adversário só tem o batedor |
| Castle ou Imperial em breve | A comida, o ouro e a idade no brasão de cada jogador, no topo | O primeiro jogador passa quase o preço da idade seguinte, e ninguém a clicou ainda. Uma vez por partida |
| Primeiro ataque | Os piscos do minimapa e as tropas, no topo | O primeiro pisco com unidades dos dois jogadores ao pé, quando já há mais tropas do que os batedores. Uma vez por partida |
| Town Center parado | A coluna IDL TC da tabela em baixo, e a idade no topo | Mais de 2 minutos ao todo antes da Castle Age, em duas leituras seguidas. Uma vez por jogador |
| Pausa | O relógio do jogo | Parado 8 segundos a meio da partida, com a internet a funcionar. Uma vez por pausa |
| Fim do jogo | O quadro do resultado, ou o minimapa parado | Passa à frente de tudo. Uma vez por partida |
| Batalha com muitas tropas | Os piscos do minimapa e as tropas no topo | Há uma batalha grande e pelo menos 30 tropas nos dois lados |

O tiro de mangonel e o javali são deduções: o CaptureAge não diz quem matou. Nas 40 partidas gravadas só foi possível conferir os castelos: 4 negados, todos verdadeiros, e nenhum falso.

## Como a câmara decide

Em cada ciclo, de cerca de 2 segundos, o programa tira cinco imagens do minimapa. Um ponto que ora é branco ora tem a cor de um jogador é uma unidade sob ataque.

1. **Batalha grande:** três ou mais piscos na mesma região. Fica lá até deixarem de piscar.
2. **Ataque:** vai ao pisco com mais unidades por perto e salta para outro a cada 15 segundos. No início do jogo, a caça também conta.
3. **Movimento:** sem piscos, procura tropas a mexer perto do adversário. O que está parado é edifício e não prende a câmara.
4. **Economia:** sem nada disso, percorre as bases do jogador escolhido.

## Registos

Cada partida cria uma pasta em `registos/` com `jogo.json` (jogadores, mapa e nome da gravação), `decisoes.jsonl` (uma linha por ciclo) e imagens do relógio e do minimapa. O ficheiro `registos/escolhas.jsonl` guarda a lista de partidas disponível em cada escolha.

## Limites conhecidos

- As posições no ecrã foram medidas a 2560x1440. Uma actualização do jogo, do CaptureAge ou do Restream pode obrigar a acertá-las.
- O título e a descrição dependem de cliques no painel do Restream dentro do OBS.
- As partidas do clã e dos favoritos vêm do aoe2companion.com; as restantes, só do aoe2recs.com. Aí o programa lê só a página, porque o site pede aos robôs que não usem a API.
