# Arquitectura

O programa é um único processo em Python. Não usa serviços pagos nem IA.

| Ficheiro | Função |
| --- | --- |
| `atalaia/autostream.py` | Fluxo da live: escolher, abrir, acompanhar, passar à seguinte e fechar |
| `atalaia/camara.py` | O que os dois modos partilham: ler a janela do CaptureAge, decidir e mover a câmara, esperar e pausar |
| `atalaia/assistente.py` | Só a câmara, para quem transmite à mão (`iniciar-current.bat`) |
| `atalaia/cao.py` | Decide quando o cão da live reage ao jogo |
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
