# Operação

## Antes da live

1. Abra o OBS, o CaptureAge e o jogo no menu principal.
2. Confirme no OBS, em Definições, Stream, um servidor do Restream perto de si ou o Autodetect.
3. Se a ligação costuma cair, desligue o Stream Delay em Definições, Avançadas. Com ele ligado, o OBS não consegue baixar a qualidade quando a internet falha.
4. Decida se quer o Automatic Scene Switcher (menu Tools). Ligado, o público vê os menus do jogo entre partidas.
5. Corra `iniciar.bat`. Se o painel do Restream não ficar preenchido, o programa copia o título e pede-lhe que o cole. Sem resposta em 3 minutos, começa a live com o nome anterior; o novo entra com a descrição, no fim.

## Durante a live

- O programa usa o rato e põe as janelas à frente. Para usar o PC, carregue em **Ctrl+Alt+P**; a mesma combinação retoma. Ao fim de 10 minutos sem ninguém mexer no PC, retoma sozinho.
- O microfone e o som do Discord ficam sem som e são repostos no fim.
- Para limitar o número de partidas, mude `limites.jogos_maximos` em `config.json` antes de começar.

Para retomar uma live que ficou no ar, corra `iniciar.bat` outra vez e responda `s` a "Assumir essa live?". A stream não é reiniciada, o título não muda e os jogos já mostrados entram na descrição final.

## Fim da live

1. Muda para "Stream Ended".
2. Preenche a descrição com os jogos e carrega em Update, o que altera o YouTube e a Twitch. Tenta até três vezes. No ensaio, preenche mas não carrega, porque os canais são públicos.
3. Espera que o público veja a cena de fim: o atraso do OBS mais 30 segundos. Se a ligação cair, a contagem recomeça.
4. Pára a live.

Isto acontece quando faltam jogos. Para fechar a live quando quiser, faça duplo clique em `terminar.bat` ou carregue em **Ctrl+Alt+T** em qualquer janela, e não mexa no rato até aparecer "Live terminada." O programa pode demorar uns segundos a responder. Se o programa já estiver fechado e a live ainda no ar, `terminar.bat` faz o fecho sozinho; Ctrl+Alt+T só funciona com o programa a correr.

Para deixar acabar o jogo em curso, carregue em **Ctrl+Alt+F** ou use `terminar-no-fim.bat`. O jogo segue até ao fim, passam o resultado e as estatísticas, e só então a live fecha, sem escolher outro jogo. Pode pedi-lo em qualquer altura do jogo e continuar a ver. Se não houver nenhum jogo em curso, a live fecha logo. Se mudar de ideias e quiser fechar já, Ctrl+Alt+T continua a funcionar.

Fechar a janela, Ctrl+C ou criar o ficheiro `parar.txt` param só o programa. A live continua no OBS.

## Transmitir à mão, com o assistente

1. Abra o jogo no CaptureAge e trate da live no OBS como de costume.
2. Corra `iniciar-current.bat` e clique no CaptureAge. O assistente só trabalha com ele à frente, e nunca o traz para a frente sozinho.
3. Mexa no rato quando quiser a câmara. O assistente continua 5 segundos depois de parar (`assistente.segundos_depois_de_mexer`).
4. **Ctrl+Alt+P** pausa até carregar outra vez. Fechar a janela preta acaba o assistente; a live não é afectada.

No fim da partida, o assistente espera. Quando abrir outra, recomeça sozinho. Não corre ao mesmo tempo que `iniciar.bat`: o segundo a abrir avisa e fecha.

## Quando algo falha

| Mensagem no registo | O que fazer |
| --- | --- |
| A sessão pode ter expirado | Corra `instalar.bat` outra vez, ou `python atalaia/autostream.py entrar` |
| Painel não actualizado | Maximize o OBS. Se continuar, corra `calibrar_painel.bat` |
| Não consegui trazer o CaptureAge | Feche a janela que o tapa. O registo diz qual é o programa |
| A ligação ao Restream caiu | Mude de servidor no OBS |
| A live pode continuar ligada | Pare-a no OBS e confirme no YouTube e na Twitch |

O registo geral fica em `autostream.log`. Cada partida tem uma pasta em `registos/`: ficam as das últimas 24 horas e, das mais antigas, até completar 40 (`registo.jogos_guardados`).
