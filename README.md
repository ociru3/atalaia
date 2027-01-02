# Atalaia

Realizador automático de lives de **Age of Empires II: Definitive Edition**. Escolhe uma partida 1v1 ranked, abre-a no jogo, segue-a no CaptureAge, transmite-a pelo OBS e, quando acaba, passa à seguinte.

Corre no seu PC, sem IA e sem gastar créditos. *Atalaia* é a torre de vigia de onde se avistava o inimigo.

**Versão actual:** 1.15 ([o que mudou](CHANGELOG.md) · [próximas versões](docs/roteiro.md))

## O que faz

1. Escolhe uma partida, sempre 1v1 ranked, num ciclo de 2 do clã e 1 da lista geral:
   - **Clã:** partidas a decorrer dos membros do clã indicado em `config.json`, lidas no [aoe2companion.com](https://www.aoe2companion.com/).
   - **Lista geral:** partidas do [aoe2recs.com](https://aoe2recs.com/) com um jogador que não esteja em stream, por ordem Portugal, Brasil e maior Elo. Se não houver nenhuma, servem as que têm os dois em stream.
2. Mostra a cena "Starting soon", inicia a live e abre a partida.
3. Aponta a câmara do CaptureAge para onde há ataques. Sem ataques, segue o movimento das tropas ou a economia do jogador escolhido.
4. Quando o CaptureAge mostra o resultado, percorre as estatísticas (Score, APM, Society, Military) e escolhe outra partida.
5. Sem mais partidas, mostra "Stream Ended", preenche a descrição com todos os jogos e só depois pára a live.

## Requisitos

- Windows com ecrã de 2560x1440 ou 1920x1080, com a escala a 100%
- Python 3 e Google Chrome
- Age of Empires II: DE (testado na versão Xbox) e CaptureAge
- OBS Studio com o WebSocket ligado e o painel "Stream Information" do Restream
- Conta Steam ou Xbox para entrar no aoe2recs.com

## Instalar

1. Descarregue esta pasta para o PC.
2. Corra `instalar.bat` e inicie sessão no aoe2recs.com na janela do Chrome que se abre.
3. No OBS, crie as cenas "Starting soon", "Main Scene NO CAM" e "Stream Ended", ou ponha os nomes das suas em `config.json`.
4. Corra `ensaio.bat` com a live desligada. Faz tudo menos iniciar a transmissão.

O `config.json` é criado a partir de `config.exemplo.json` na primeira utilização. Veja todas as opções em [docs/configuracao.md](docs/configuracao.md).

## Usar

| Ficheiro | Para que serve |
| --- | --- |
| `iniciar.bat` | Live a sério |
| `terminar.bat` | Fecha a live: cena de fim, descrição com os jogos, e só depois pára |
| `terminar-no-fim.bat` | O mesmo, mas deixa acabar o jogo em curso e mostra as estatísticas antes de fechar |
| `iniciar-current.bat` | Assistente para quem transmite à mão: só move a câmara no jogo que já está aberto |
| `ensaio.bat` | Tudo menos a transmissão; pára ao fim de 2 partidas |
| `listar.bat` | Mostra as partidas e qual seria escolhida |
| `estatisticas.bat` | Abre a tabela com quantas vezes saiu cada frase do cão |
| `calibrar_painel.bat` | Grava onde ficam os campos do Restream no OBS |
| `noite.bat` | Corre ensaios seguidos, sem ninguém ao PC |

Durante a live, **Ctrl+Alt+P** pausa e retoma o programa para poder usar o PC, e **Ctrl+Alt+T** fecha a live logo e **Ctrl+Alt+F** fecha-a no fim do jogo em curso, depois das estatísticas. Fechar o programa não pára a live no OBS.

## Documentação

- [Operação](docs/operacao.md): antes, durante e depois da live, e o que fazer quando algo falha
- [Configuração](docs/configuracao.md): todas as opções
- [Arquitectura](docs/arquitectura.md): como o programa está organizado e como decide
- [Roteiro](docs/roteiro.md): melhorias para as próximas versões

## Testes

Correm sem jogo, OBS nem browser:

```
python testes/teste_minimapa.py
python testes/teste_confronto.py
python testes/teste_restream.py
python testes/teste_cla.py
python testes/teste_apoio.py
python testes/teste_cao.py
python testes/teste_chat.py
python testes/teste_momentos.py
python testes/teste_fontes.py
python testes/teste_assistente.py
python testes/teste_fluxo.py
```

## Privacidade

O repositório não inclui palavras-passe, sessões nem registos. A palavra-passe do OBS é lida do próprio OBS quando o programa arranca, e a sessão do aoe2recs fica num perfil do Chrome só deste programa, fora desta pasta.
