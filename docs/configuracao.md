# Configuração

As opções ficam em `config.json`, na pasta principal. As posições são fracções da janela, de 0 a 1.

| Opção | Significado |
| --- | --- |
| `obs.porta` | Porta do WebSocket do OBS |
| `obs.cena_inicio`, `cena_jogo`, `cena_fim` | Nomes das cenas |
| `obs.fonte_captureage` | Fonte do OBS que mostra o CaptureAge |
| `obs.segundos_da_cena_fim` | Tempo que o público vê a cena de fim, além do atraso do OBS |
| `obs.silenciar` | Fontes de som desligadas durante a live |
| `paises_prioritarios` | Códigos dos países, por ordem de preferência |
| `cla.nome` | Clã com prioridade; vazio desliga |
| `cla.seguidos` | Jogos do clã seguidos antes de um da lista geral |
| `cla.segundos_ate_abrir` | Idade a partir da qual uma partida do clã abre a espectadores |
| `cla.minutos_maximos` | Partidas do clã mais antigas são ignoradas |
| `cao.furia` | Quantos segundos dura a fúria do cão numa batalha. Apagar o bloco `cao` desliga as reacções |
| `cao.piscos_batalha` | Ataques ao mesmo tempo na mesma zona para o cão reagir. A câmara usa `ataques.piscos_batalha` |
| `cao.piscos_guerra` | Ataques ao mesmo tempo no mapa todo para o cão dizer que é guerra |
| `cao.segundos_entre_reaccoes` | Tempo mínimo entre duas reacções |
| `cao.segundos_entre_momentos` | Tempo mínimo entre dois grandes momentos (a lista está em [arquitectura.md](arquitectura.md)) |
| `cao.segundos_a_cantar` | Silêncio que o programa guarda depois do momento em que o cão canta. Só acontece uma vez por partida |
| `cao.segundos_entre_106` | Quanto tempo o 106 fica sem se repetir depois de o cão cantar |
| `cao.segundos_de_aviso` | Quanto tempo um aviso pode esperar pela vez dele antes de perder o sentido |
| `cao.segundos_entre_repousos` | De quanto em quanto tempo se repete ao cão a cara de repouso, para o caso de a página recarregar |
| `cao.quase` | Comida e ouro que o primeiro jogador tem de passar para o aviso de Castle e o de Imperial |
| `cao.tropas_batalha_grande` | Soma das tropas dos dois jogadores a partir da qual a batalha é das grandes |
| `cao.tropas_batalha_feudal`, `tropas_feudal_de_cada_lado` | Tropas à volta dos piscos, ao todo e de cada jogador, para o cão comentar uma batalha na Feudal Age (estimativa) |
| `cao.pensamentos_por_jogo`, `pensamentos_de_evento` | Quantas piadas entram em cada jogo, e quantas dessas dependem de um acontecimento |
| `cao.segundos_entre_pensamentos` | Mínimo e máximo entre duas piadas soltas |
| `cao.muito` | Ouro, comida e madeira a partir dos quais o cão acha que um jogador tem recursos a mais |
| `assistente.segundos_depois_de_mexer` | No `iniciar-current.bat`, quantos segundos depois de largar o rato a câmara volta ao assistente |
| `minimapa` | Onde está o minimapa na janela do CaptureAge |
| `abrir_captureage` | Programa do CaptureAge, tentativas e esperas ao abrir uma partida |
| `abrir_captureage.afastar_zoom` | Quantas voltas da roda do rato afastar o mapa quando o zoom do CaptureAge ainda é o de fábrica. Com 0 não mexe. Para escolher outro zoom, acerte-o no CaptureAge e carregue em Shift+Alt+2: o programa usa sempre esse |
| `favoritos.antes_do_cla` | Favoritos à frente do clã; com `false`, entram só na vez da lista |
| `apoio.ficheiro` | Vídeo do cartão de apoio. Vazio, ou sem o ficheiro, não há cartão |
| `apoio.fonte` | Nome da fonte no OBS, na cena do jogo. O programa cria-a se faltar, com o vídeo a 1:1 numa tela de 2560x1440. Se já existir, a posição, o tamanho e o vídeo que tiver no OBS mandam |
| `apoio.ate_ao_minuto` | Minuto do relógio do jogo em que o cartão sai. Volta quando o jogo termina |
| `apoio.rodape` | Fonte de vídeo do OBS, na cena do jogo, que corre desde o início sempre que o cartão aparece. Vazio, não corre nada |
| `intervalo_camara` | Pausa entre leituras do minimapa, em segundos |
| `ataques.imagens`, `segundos_entre_imagens` | Quantas imagens compara para ver os piscos, e com que intervalo |
| `ataques.troca` | Segundos até saltar para outro ataque |
| `ataques.piscos_batalha` | Piscos na mesma região que podem ser uma batalha grande |
| `ataques.tropas_batalha` | Tropas dos dois jogadores à volta dos piscos para ser uma batalha grande (estimativa). Com 0 bastam os piscos |
| `ataques.tropas_de_cada_lado` | O mínimo de tropas de cada jogador nessa zona |
| `ataques.tolerancia` | Segundos que um pisco continua a contar |
| `tensao` | Tempo máximo numa zona só com movimento, e descanso antes de lá voltar |
| `registo.jogos_guardados` | Partidas guardadas em `registos/`; as mais antigas são apagadas |
| `registo.gravacoes` | Onde o jogo guarda as gravações |
| `segundos_por_zona_economica` | Tempo em cada base quando não há acção |
| `segundos_minimos_no_combate` | Tempo mínimo a mostrar um combate |
| `segundos_sem_uso_para_sair_da_pausa` | Retoma da pausa quando ninguém usa o PC |
| `fim_do_jogo` | Tempo a mostrar o resultado e sinais de que a partida acabou |
| `fim_do_jogo.estatisticas` | Separadores a mostrar no fim, por ordem: Score, Military, Economy, Technology, Society ou APM. Lista vazia desliga |
| `fim_do_jogo.segundos_por_estatistica` | Tempo em cada ecrã das estatísticas |
| `limites.jogos_maximos` | Partidas por live; 0 é sem limite |
| `limites.jogos_no_ensaio` | Partidas até o ensaio parar sozinho |
| `limites.sem_jogos` | Leituras seguidas sem partidas antes de fechar a live |
| `limites.erros`, `nao_abriu` | Falhas seguidas antes de fechar a live |
| `limites.segundos_por_prioritario` | Quanto esperar por um jogo do clã, de um país prioritário ou sem stream que ainda não abriu a espectadores; 0 desliga |
| `confronto` | Cartão head to head: fonte do OBS (vazia desliga), minuto do relógio do jogo em que aparece, minuto a partir do qual já não vale a pena, e quantos jogos de cada jogador se analisam |
| `nome_da_live` | Título das lives, até 100 letras. A citação de Sun Tzu do dia vai na descrição; com `""`, volta a ser ela o título |
| `restream` | Posição dos campos do painel, texto base e tamanho máximo da descrição |

## Favoritos

`favoritos.txt`, ao lado de `config.json`, tem um jogador por linha: o nome no jogo, o número do perfil no aoe2companion.com ou o endereço dessa página. As linhas começadas por `#` não contam. Quando há várias contas com o mesmo nome, vale a verificada e depois a que tem mais jogos; o registo diz qual ficou. Na dúvida, use o endereço do perfil.

Para usar a mesma lista em vários computadores, crie uma folha do Google com um jogador por linha na primeira coluna, partilhe-a com "Qualquer pessoa com o link" como leitor e cole o link numa linha do `favoritos.txt` de cada um. O que estiver na folha é visível para quem tiver o link: ponha só nomes de jogadores.
