# Histórico de versões

## 1.0 (27/12/2026)

Primeira versão de produção, depois de uma live de 20 partidas.

**Incluído**

- Escolha automática de partidas, abertura no jogo e passagem à partida seguinte
- Câmara guiada pelos piscos brancos do minimapa, incluindo a caça no início do jogo
- Partida inteira a 2X até apanhar o directo
- Título com citação de Sun Tzu e data; descrição com todos os jogos
- Registo de cada decisão da câmara e de cada escolha, para comparar com a gravação do jogo

**Corrigido depois da live de 27/12**

- Partidas cortadas a meio: a areia do mapa era confundida com o quadro de resultado. Aconteceu em 5 das 20 partidas da live e em 3 das 6 do ensaio seguinte.
- Saída de uma partida ainda a decorrer, quando o menu do jogo tem o botão "Invitations"
- O ensaio pára sozinho ao fim de 2 jogos (`limites.jogos_no_ensaio`)
- Fecho: a live parava antes de o público ver "Stream Ended". O programa conta agora com o atraso do OBS, espera pela ligação se ela cair e deixa a cena 30 segundos no ar.
- "Starting soon" e "Stream Ended" ficam no ar mesmo que o OBS tente mudar de cena
- O OBS é maximizado antes de preencher o painel do Restream
- As quedas de ligação ao Restream ficam contadas no registo

**Por provar numa live**

O fecho, a detecção do resultado, a saída com "Invitations", o botão Update do Restream, o fim por falta de partidas e a pausa com Ctrl+Alt+P só foram testados em simulação.
