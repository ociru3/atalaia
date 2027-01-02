# Histórico de versões

## 1.26 (02/01/2027)

- Cartão head to head: aos 5 minutos do relógio do jogo, durante 10 segundos, com as vitórias de cada um nos confrontos directos, a forma, o Elo, a posição na leaderboard e uma linha de estilo, como "Scout rusher · Castle 21:30". O cão anuncia-o.
- Os números vêm do aoe2companion.com, sem IA e sem custos. A busca começa quando o jogo é escolhido e corre à parte: a câmara nunca espera por ela. O estilo sai dos últimos 20 jogos de cada jogador; o que não chegar a tempo fica de fora do cartão.
- O cartão de apoio sai do ecrã enquanto passa o head to head.

## 1.25 (02/01/2027)

- As lives passam a ter um título fixo, em inglês e com o nome do jogo no início, para serem mais fáceis de encontrar. Muda-se em `nome_da_live`, no `config.json`. A citação de Sun Tzu e a data passam para a descrição.

## 1.24 (30/12/2026)

- `terminar-no-fim.bat` e **Ctrl+Alt+F**: a live fecha só depois de acabar o jogo em curso e de passarem as estatísticas, sem escolher outro. Sem nenhum jogo em curso, fecha logo. `terminar.bat` e Ctrl+Alt+T continuam a fechar de imediato.

## 1.23.1 (30/12/2026)

- Quando o Age of Empires fica preso num ecrã de onde o programa não consegue sair, por exemplo depois de cair a internet, o programa fecha-o e volta a abri-lo, em vez de falhar 5 jogos seguidos e fechar a live. No máximo uma vez em cada 20 minutos.

## 1.23 (29/12/2026)

- A câmara acompanha melhor uma batalha que se desloca: aponta aos piscos mais recentes, em vez da média dos últimos 6 segundos, e volta a centrar-se a partir de metade do desvio que antes tolerava, ao fim de 3 segundos.
- Depois de clicar, confere pelo rectângulo branco do minimapa se a câmara ficou no sítio. Se num computador ficar sempre ao lado pelo mesmo, desconta esse desvio e escreve-o no `autostream.log`.

## 1.22.2 (29/12/2026)

- O quadro do resultado também se reconhece quando o CaptureAge guarda a gravação sozinho e o botão dourado "Save recording" passa a "Saved to Vault", cinzento. Era por isso que o fim do jogo demorava um minuto e as estatísticas não apareciam.

## 1.22.1 (29/12/2026)

- O quadro do resultado reconhece-se pelo botão "Save recording" inteiro, em qualquer altura do ecrã. A 1920x1080 podia não ser visto: o jogo só acabava um minuto depois, por nada mexer no minimapa, e as estatísticas não apareciam.

## 1.22 (29/12/2026)

- As frases do cão dividem-se em pensamentos (piadas) e reacções. Em cada jogo entram só 10 pensamentos, os que não entram há mais tempo, e cada um sai no máximo uma vez. As reacções saem sempre que a coisa acontece.
- O programa conta quantas vezes sai cada frase. `estatisticas.bat` abre a tabela, com os dois tipos separados e o total de cada um; o registo de cada jogo guarda as sorteadas e as que saíram.
- As frases lêem-se do `falas.js` da página do cão a cada jogo. Se não se conseguir lê-lo, a página escolhe sozinha, como até aqui.

## 1.21 (29/12/2026)

- Oito pensamentos novos do cão: recursos a mais (1000 de ouro, 1500 de comida ou 1000 de madeira, uma vez por jogador), batalha na Feudal Age com cerca de 8 tropas, exército perdido depois dos dois gritos, menos de 10 tropas aos 20 minutos, ninguém na Feudal aos 13 e jogo com 60 minutos (uma vez por partida).

## 1.20 (29/12/2026)

- Batalha grande: além dos piscos, a câmara exige agora cerca de 15 tropas na zona e pelo menos 3 de cada jogador. Aldeões atacados por meia dúzia de soldados contam como ataque pequeno, e a câmara volta a alternar entre ataques.
- Zoom: na primeira partida o programa afasta o mapa do CaptureAge uma volta da roda do rato, guarda esse zoom no próprio CaptureAge e confirma o valor. Em cada partida volta a ele com Alt+2, por isso nunca se vai afastando mais.
- O registo de cada partida guarda a estimativa de tropas de cada zona.

## 1.19 (29/12/2026)

- Os favoritos podem estar numa folha do Google, igual para todos os computadores: basta pôr o link dela numa linha do `favoritos.txt`. É relida no máximo uma vez por minuto, e sem internet vale a última cópia. O `listar.bat` mostra os favoritos que está a usar.

## 1.18.1 (29/12/2026)

- A 1920x1080 o CaptureAge desenha as letras com menos pixéis do que uma imagem reduzida deixava prever. Os algarismos passam a comparar-se pela forma, e não pelo brilho. A 2560x1440 nada muda.

## 1.18 (29/12/2026)

- Funciona também com o ecrã a 1920x1080 e a escala do Windows a 100%. Os cliques já eram proporcionais ao ecrã; o relógio, os recursos e a tabela passam a ser ampliados com cuidado antes de se lerem. A 2560x1440 nada muda.
- Avisa no arranque se o ecrã tiver outra medida.
- Num PC novo, o painel do Restream tem de ser medido uma vez com `calibrar_painel.bat`.

## 1.17 (29/12/2026)

- O rodapé corre desde o início sempre que o cartão de apoio volta ao ecrã. Se a fonte não existir no OBS, a live segue sem ele.

## 1.16 (29/12/2026)

O cão responde ao que se escreve.

- Chat dos jogadores: glhf (ou "gl hf"), 7, 11, 30, 43, 105 e 106. Lê-se da gravação que o jogo vai escrevendo durante a partida, e o cão reage quando o relógio do CaptureAge lá chega, que é quando a mensagem aparece no ecrã.
- 106 no chat do YouTube também põe o cão a cantar, através da caixa de chat do Restream que já está no OBS.
- O 106 canta logo. Depois fica 10 minutos sem se repetir, venha de onde vier, mesmo que a partida mude.
- Trebuchets a abrir ou abertos: o cão pensa numa frase, no mínimo de 90 em 90 segundos.

## 1.15 (29/12/2026)

Revisão da arquitectura e de todos os ficheiros, medida nos registos e na gravação da live de 29/12.

- O início das partidas já se vê: o CaptureAge abre-as a 9.5X e o programa só carregava em 2X uns 6 segundos depois de o trazer para a frente, com o relógio já nos 3 minutos e meio. Agora carrega assim que o jogo aparece, e vai para o CaptureAge 7 segundos mais cedo.
- Uma partida seguia com a câmara três vezes mais lenta (uma leitura em 6 segundos, em vez de 2) se a primeira comparação do ecrã com o OBS falhasse. Volta a comparar de 20 em 20 segundos.
- Se o OBS não responder a meio de uma partida, o programa continua nela. Antes largava-a e passava a outra.
- Os registos das últimas 24 horas nunca se apagam. Numa live com mais de 40 partidas perdiam-se as primeiras, e com elas a lista final se a live fosse retomada.
- A página inicial do CaptureAge podia confundir-se com a barra de timeline e fazer o programa clicar em vão durante uns 10 segundos.
- A procura de castelos em obra gasta um quarto do tempo: 0,06 s por leitura em vez de 0,23 s.
- Se o painel do Restream falhar no arranque e ninguém responder em 3 minutos, a live começa com o nome anterior.
- O registo `autostream.log` tem a data em cada linha. Uma opção nova que falte no `config.json` vem do exemplo. Os `.bat` avisam quando falta instalar.

## 1.14 (29/12/2026)

O cão fala na altura certa.

- Lê os avisos que o CaptureAge escreve: castelo atacado e unidade convertida por um monge. São os únicos momentos para "defender o castelo" e para o "wololo".
- Baixas lidas na tabela K/D. O tiro de mangonel passa a contar com 5 tropas mortas, ou com 3 ou 4 das caras, como elefantes. O aldeão morto pelo javali deixa de ser uma suposição.
- Reconhece no minimapa um edifício destruído. Com isso, ou com mais de 5 tropas perdidas de uma vez, o cão grita, no máximo 2 vezes por partida.
- Mangonéis a lutar: no máximo 2 vezes por partida. A canção, uma vez por partida.
- Mais de 7 ataques ao mesmo tempo no mapa é guerra. Na Imperial, a batalha grande tem um evento próprio.
- O cão sabe em que idade vai o jogo. A Imperial nunca era reconhecida depois de lá se chegar: o brasão muda de desenho.
- As relíquias já não passam por ataques, nem para a câmara nem para o cão.

## 1.13 (29/12/2026)

- `terminar.bat`, ou Ctrl+Alt+T em qualquer janela, fecha a live a meio como se os jogos tivessem acabado: "Stream Ended", descrição com os jogos, e só depois pára. Também funciona em pausa, e com o programa já fechado e a live ainda no ar.
- O tempo de Town Center parado lê-se na coluna IDL TC do CaptureAge, em vez de se calcular pelos aldeões. O cão avisa quando um jogador passa dos 2 minutos, ao todo, antes da Castle Age.

## 1.12 (29/12/2026)

Correcções da auditoria à live desta noite.

- As estatísticas do fim do jogo apareciam, mas nem sempre eram reconhecidas: o mapa claro atrás do quadro confundia-se com as letras. Se o clique em Statistics se perder, repete-o.
- A idade de cada jogador lê-se no brasão nas quatro idades. Sem cor, o brasão diz que já se clicou a seguinte, e o programa passou a contar com isso.
- O aviso de Town Center parado saía em todas as partidas, durante a passagem para Feudal. Já não sai.
- O primeiro ataque do jogo precisa de tropas: um javali caçado com o batedor do adversário ao pé já não conta.

## 1.11 (29/12/2026)

- O cão diz "GG" quando o jogo termina, mesmo que esteja a meio de outra fala ou da música.
- Pausa: com o relógio do jogo parado 8 segundos, e com internet, o cão comenta. Uma vez por pausa.

## 1.10 (29/12/2026)

- Avisos de Castle e de Imperial só antes do clique. Se alguém já clicou, o cão não diz nada.
- O cão só reage a uma batalha com mais de 3 ataques ao mesmo tempo na mesma zona, e nunca a uma caçada. A câmara continua a contentar-se com 3.
- O susto depois de 30 segundos de calma acabou. Há um evento para o primeiro ataque do jogo, com unidades dos dois jogadores.
- O cartão de apoio volta quando o jogo termina e fica até ao fim da Dark Age do seguinte.
- Evento novo: Town Center parado mais de 2 minutos, antes da Castle Age.

## 1.9 (29/12/2026)

- Quando o primeiro jogador entra na Castle Age, a cara de repouso do cão muda. Volta à normal na partida seguinte.
- Se as estatísticas do fim do jogo não aparecerem, o log diz porquê e fica uma imagem em `registos/_falhas`.

## 1.8 (28/12/2026)

- O cão avisa do que está para acontecer: Castle, quando o primeiro jogador passa os 700 de comida e 150 de ouro, e Imperial, aos 900 e 700. Cada aviso vem no máximo uma vez por partida, e espera se o cão ainda estiver a cantar.
- O programa lê no topo do CaptureAge a comida, o ouro e a idade de cada jogador, e guarda-os no registo da partida.
- O relógio do jogo lê-se também com neve ou água clara por trás, e o 8 deixou de falhar. Sem relógio, o cão e o cartão de apoio ficavam à espera.
- Quando o painel do Restream não aceita o título ou a descrição, fica uma imagem do OBS em `registos/_falhas`.

## 1.7.1 (28/12/2026)

- Nos mapas com água, o mar deixou de contar como unidades do jogador azul. A câmara via uma base no meio do lago.

## 1.7 (28/12/2026)

- O cão reage ao que aconteceu no jogo, e não só ao ritmo da câmara: castelo negado, tiro de mangonel, aldeão morto pelo javali e batalha com muitas tropas. Estes momentos passam à frente das outras reacções.
- O programa lê no topo do CaptureAge as tropas e os aldeões de cada jogador, e guarda-os no registo da partida. Um número que não bata certo com a população é ignorado.
- Cada momento reconhecido guarda uma imagem do ecrã na pasta da partida, para se conferir depois.

## 1.6 (28/12/2026)

- O cão da live, uma fonte Browser no OBS, reage ao jogo: fúria nas batalhas grandes e susto no primeiro ataque depois de um período calmo. Entre duas reacções passam pelo menos 20 segundos. Só com `iniciar.bat`; o assistente continua sem mexer no OBS.

## 1.5 (28/12/2026)

- Passagem entre jogos mais curta. Demorava 48 segundos, quase tudo esperas fixas. Agora a lista de partidas recarrega enquanto se vê o resultado, e cada ecrã do jogo e do CaptureAge avança assim que é reconhecido.
- Sem internet, a câmara já não pára à espera do aoe2recs.com durante a partida.
- Se o site que dá os desenhos das cores e bandeiras falhar, as partidas lêem-se na mesma.
- O programa não deixa abrir duas cópias ao mesmo tempo, que disputavam o rato.
- A câmara passou para `camara.py`, usada pelo programa automático e pelo assistente. O assistente deixou de ter qualquer ligação ao OBS e ao browser.

## 1.4 (28/12/2026)

- Novo `iniciar-current.bat`: assistente de câmara para quem transmite à mão. Segue o jogo que estiver aberto no CaptureAge, sem escolher jogos nem mexer no OBS, no browser ou na velocidade. Descobre sozinho as cores dos jogadores e pára quando a pessoa mexe no rato.
- Corrigido: o jogador azul-turquesa não era reconhecido no minimapa, e a câmara ignorava-o.

## 1.3.1 (28/12/2026)

- Cartão de apoio nítido: a fonte é criada a 1:1, sem redimensionar. Se já existir no OBS, o programa não lhe muda a posição, o tamanho nem o vídeo.

## 1.3 (28/12/2026)

- **Favoritos:** os jogadores escritos em `favoritos.txt`, um por linha, passam à frente do clã e da lista quando estão num 1v1 ranked. O ficheiro é relido antes de cada escolha, por isso pode ser mudado com a live no ar. O ciclo do clã continua onde estava.
- **Cartão de apoio:** um vídeo do canal aparece no canto inferior esquerdo durante a Dark Age e sai aos 8 minutos do relógio do jogo. O programa lê o relógio no CaptureAge. Se o jogo já passou dessa altura, não aparece. Na primeira vez, o programa cria a fonte no OBS.

Testado em simulação; o relógio foi lido em 1940 imagens de jogos reais (84% lidas, nenhuma fora de ordem). Falta ver o cartão no OBS.

## 1.2.2 (28/12/2026)

- Depois das estatísticas, o CaptureAge fica com a barra de timeline ligada. A barra empurra os controlos para cima: o clique em 2X caía nela, voltava atrás no jogo e a partida seguia a 9.5X. O programa desliga agora a barra antes do jogo seguinte e sempre que a vê ligada.
- Quando um jogo acaba sem o quadro do resultado, guarda uma imagem do ecrã inteiro em `registos/_falhas`

As estatísticas da 1.2 foram vistas a funcionar no ensaio de 28/12.

## 1.2.1 (28/12/2026)

- Aviso "Unable to find match. Invalid match ID.": o programa tomava-o por uma partida aberta e ficava cerca de 5 minutos à espera do CaptureAge. Agora reconhece o aviso, carrega em OK, tenta mais uma vez e passa a outro jogo.
- Partidas que já acabaram não contam para o limite de falhas que fecha a live (`limites.nao_abriu`)

## 1.2 (28/12/2026)

- No fim de cada partida, o programa mostra as estatísticas do CaptureAge antes de passar à seguinte: 5 segundos no resultado, depois Statistics (abre em Score), APM, Society e Military, 5 segundos cada. No fim volta ao mapa.
- Os separadores são reconhecidos no ecrã antes de cada clique. Se as estatísticas não abrirem, o programa segue para a partida seguinte.
- A lista e os tempos mudam-se em `fim_do_jogo.estatisticas` e `fim_do_jogo.segundos_por_estatistica`. Uma lista vazia desliga.

Testado em simulação e com uma captura real do ecrã das estatísticas; falta ver numa partida.

## 1.1 (28/12/2026)

- Clã com prioridade: antes de cada escolha, o programa procura um 1v1 ranked a decorrer de um membro do clã MZEmp, na API pública do aoe2companion.com. Ciclo de 2 jogos do clã e 1 da lista do aoe2recs. Quem não tem jogo cede a vez.
- Num jogo do clã, a câmara segue o membro do clã
- Quando não há jogos sem stream, escolhe 1v1 com os dois jogadores em stream, em vez de fechar a live
- Os tempos da descrição contam desde o início da live, mesmo que a ligação ao Restream caia. Até aqui voltavam a zero, e uma live retomada depois de uma queda perdia os jogos anteriores.

A live de 28/12 provou o fecho completo: "Stream Ended", descrição, Update, espera e só depois o fim da stream. O ciclo do clã ainda não foi visto numa live.

## 1.0.3 (28/12/2026)

- Jogos de portugueses e brasileiros acabados de começar: só abrem a espectadores cerca de 2 minutos depois, e o programa escolhia outro jogo entretanto. Aconteceu 4 vezes em 27 escolhas na live de 28/12. Agora espera até 3 minutos por eles (`limites.segundos_por_prioritario`).

## 1.0.2 (28/12/2026)

- Retomar uma live: se o programa parar a meio e voltar a ser aberto com a live no ar, os jogos já mostrados continuam na descrição final e não são repetidos. Uma partida interrompida pode voltar a ser mostrada.
- Se o CaptureAge se fechar enquanto o programa espera pela partida, volta a abri-lo

## 1.0.1 (28/12/2026)

- Update do Restream: tenta três vezes quando outra janela tapa o OBS, e só regista que carregou se o clique foi mesmo feito. Na live de 27/12 o Update não chegou a ser carregado, porque o OBS estava a meio ecrã.
- Se mesmo assim falhar no fim da live, o registo avisa que a descrição não foi publicada
- O ensaio explica no registo que não carrega em Update

No ensaio de 28/12, as duas partidas foram mostradas até ao fim, confirmado nas gravações do jogo. O Update e o fecho continuam por provar numa live.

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
