"""O cao da live: uma pagina no OBS (fonte Browser) que muda de expressao quando o jogo aquece.

Sem ordens, a pagina comenta sozinha. Aqui so se decide quando reage; um erro nunca chega a camara.
"""
import random

EVENTO = "moe-cao"
BATALHA, NA_IMPERIAL, NA_FEUDAL, GUERRA = "batalha_grande", "batalha_imperial", "batalha_feudal", "guerra"
FIM = "fim_jogo"  # a pagina larga o que estiver a dizer ou a cantar
AVISOS = ("castle_em_breve", "imperial_em_breve", "primeiro_ataque", "tc_parado", "pausa", "trebs_abertas",
          "muito_ouro", "muita_comida", "muita_madeira", "poucas_tropas", "jogo_longo", "feudal_tarde")  # esperam a vez dele em vez de se perderem
CANTA = ("castelo_negado", "tiro_mangonel")  # o primeiro da partida: a pagina canta 13 s e entretanto nao ouve mais nada
GRITO = {"edificio_destruido": "grito", "muitas_baixas": "grito"}  # dois momentos com a mesma reaccao
VEZES = {"grito": 2, "mangonel_luta": 2, NA_FEUDAL: 1, "exercito_perdido": 1}  # por partida
FOLGA = {"castelo_atacado": 60, "wololo": 30, GUERRA: 180, "trebs_abertas": 90, "muito_ouro": 120, "muita_comida": 120, "muita_madeira": 120}  # segundos ate se repetir
CANCAO = "chat_106"  # a pedido, no chat do jogo ou no do YouTube
FOLGA_CHAT = 10  # os dois jogadores a escreverem o mesmo contam uma vez; a cancao tem a sua espera, em segundos_entre_106
FALA = 4  # segundos: a voz dele numa batalha dura 3, e entretanto a pagina nao ouve mais nada
NOVAS = dict(segundos_entre_momentos=10, segundos_a_cantar=14, segundos_entre_106=600, segundos_de_aviso=15, segundos_entre_repousos=30,
             tropas_batalha_grande=30, piscos_batalha=4, piscos_guerra=8,
             pensamentos_por_jogo=10, pensamentos_de_evento=4, segundos_entre_pensamentos=[150, 210],
             tropas_batalha_feudal=8, tropas_feudal_de_cada_lado=3)  # opcoes que um config.json antigo nao tem


class Cao:
    """Um por partida. `pedir(dados)` manda a ordem ao OBS: um estado com segundos, ou um evento que a pagina conhece."""

    def __init__(self, cfg, pedir, agora, avisar, pedidas=None, falas=None):
        self.cfg, self.pedir, self.agora, self.avisar = {**NOVAS, **cfg}, pedir, agora, avisar
        self.livre_em = 0                # antes disto nao volta a reagir a camara
        self.momento_em = 0              # nem a um grande momento, que passa a frente
        self.calado_em = 0               # ate la esta a falar ou a cantar, e a pagina nao ouve mais nada
        self.chat = []                   # [(nome, ate quando ainda vem a tempo)], do que se escreveu
        self.pedidas = {} if pedidas is None else pedidas  # {evento do chat: quando foi}; passa de partida para partida
        self.repouso, self.repouso_em = None, 0  # a cara que tem quando nada acontece, e quando se lhe disse
        self.fila = []                   # [(nome, ate quando ainda vem a tempo, tropas mortas)]
        self.ditos = {}                  # {evento: (quantas vezes, quando foi a ultima)}
        self.cantou = False              # a cancao e uma por partida
        self.ja_reagiu = False           # uma furia por batalha
        self.falas = falas               # as frases e as contas delas (`Falas`); sem elas e a pagina que escolhe o que diz
        self.idade = 0
        self.pensa_em = agora() + 40     # quando vem a proxima piada solta; ao entrar na cena corre o rodape

    def ver(self, modo, momentos=(), contas=(None, None), idade=0, piscos=0, tarde=(), ataques=0, baixas=0, chat=(), lutam=(0, 0)):
        """`modo`: o que a camara esta a seguir (ver `Camara.passo`); `momentos`, `contas`, `idade` e `tarde`: ver `Momentos`.

        `piscos`: quantos ataques ha ao mesmo tempo na regiao com mais. A camara contenta-se com menos do que o cao.
        `ataques`: quantos ha no mapa todo; `baixas`: quantas tropas matou o ultimo tiro de mangonel.
        `chat`: os eventos do que os jogadores, ou quem ve a live, acabaram de escrever.
        `lutam`: na zona que a camara segue, as tropas do jogador que tem menos e as dos dois juntos.
        """
        grande, agora = modo == "batalha grande", self.agora()
        self.idade = idade
        repouso = dict(repouso="castle" if idade >= 3 else "normal", idade=max(1, idade))
        self._descansar(repouso | dict(comenta=False) if self.falas else repouso, agora)  # as piadas passam a vir daqui
        if not grande:
            self.ja_reagiu = False
        respondeu = self._responder(chat, agora)
        for nome in momentos:
            nome = GRITO.get(nome, nome)
            if nome == "mangonel_luta" and piscos < self.cfg["piscos_batalha"]:
                continue  # os mangoneis podem estar em casa
            if self.falas and not self.falas.entra(nome):
                continue  # nao foi sorteado para este jogo, ou ja saiu
            if nome == "exercito_perdido" and self._pode("grito", agora):
                continue  # enquanto houver gritos, e com eles que se diz
            if nome not in [m[0] for m in self.fila] and self._pode(nome, agora):
                self.fila.append((nome, agora + (self.cfg["segundos_de_aviso"] if nome in AVISOS else FALA), baixas))
        self.fila = [m for m in self.fila if agora <= m[1] and m[0] not in tarde]
        self.fila.sort(key=lambda m: m[0] in AVISOS)  # primeiro o que acabou de acontecer
        if respondeu or agora < self.calado_em:
            return
        if agora >= self.momento_em:
            if self.fila:
                nome, _, mortas = self.fila.pop(0)
                dados, canta = dict(evento=nome), nome in CANTA and not self.cantou
                if nome in CANTA:
                    dados["canta"], self.cantou = canta, True
                if nome == "tiro_mangonel":
                    dados["baixas"] = mortas
                self._dito(nome, agora)
                self.momento_em = agora + self.cfg["segundos_a_cantar" if canta else "segundos_entre_momentos"]
                self.calado_em = agora + (self.cfg["segundos_a_cantar"] if canta else FALA)
                return self._reagir(dados)
        if agora < self.livre_em:
            return
        if ataques >= self.cfg["piscos_guerra"] and self._pode(GUERRA, agora):
            self.ja_reagiu = True
            self._dito(GUERRA, agora)
            self.momento_em = self.calado_em = agora + FALA
            return self._reagir(dict(evento=GUERRA))
        if (grande and piscos and idade == 2 and self._pode(NA_FEUDAL, agora) and (not self.falas or self.falas.entra(NA_FEUDAL)) and lutam[0] >= self.cfg["tropas_feudal_de_cada_lado"]
                and lutam[1] >= self.cfg["tropas_batalha_feudal"]):
            self.ja_reagiu = True
            self._dito(NA_FEUDAL, agora)
            self.momento_em = self.calado_em = agora + FALA
            return self._reagir(dict(evento=NA_FEUDAL))
        if grande and piscos >= self.cfg["piscos_batalha"] and not self.ja_reagiu:
            self.ja_reagiu = True
            tropas = [c[0] for c in contas if c]
            muitas = len(tropas) == 2 and min(tropas) >= 8 and sum(tropas) >= self.cfg["tropas_batalha_grande"]
            self.momento_em = self.calado_em = agora + FALA
            return self._reagir(dict(evento=NA_IMPERIAL if idade >= 4 else BATALHA) if muitas else dict(estado="furia", segundos=self.cfg["furia"]))
        if self.falas and not grande and agora >= self.pensa_em:
            self._pensar(agora)

    def _pensar(self, agora):
        """Uma das piadas soltas deste jogo. Nao gasta a vez das reaccoes: a pagina troca-a por elas."""
        frase = self.falas.solta(self.idade)
        self.pensa_em = agora + random.uniform(*self.cfg["segundos_entre_pensamentos"])
        if frase and self._mandar(dict(estado="comenta", pt=frase["pt"], en=frase["en"])):
            self.falas.saiu(frase)

    def fim(self):
        """O jogo acabou: diz GG, sem esperar pela vez."""
        self._reagir(dict(evento=FIM))

    def ocupado(self):
        """A meio de uma fala ou da cancao, a pagina nao ouve mais nada."""
        return self.agora() < self.calado_em

    def dizer(self, evento):
        """Uma fala com hora marcada, que nao espera pela vez."""
        self._reagir(dict(evento=evento))
        self.calado_em = self.momento_em = max(self.calado_em, self.agora() + FALA + 1)

    def _responder(self, chat, agora):
        """Responde ao chat, a frente do resto. So espera que o cao se cale: a meio de uma fala a pagina perdia o pedido."""
        for nome in chat:
            if nome not in [c[0] for c in self.chat]:
                self.chat.append((nome, agora + self.cfg["segundos_de_aviso"]))
        folga = lambda nome: self.cfg["segundos_entre_106"] if nome == CANCAO else FOLGA_CHAT
        self.chat = [c for c in self.chat if agora <= c[1] and agora - self.pedidas.get(c[0], -9999) >= folga(c[0])]
        self.chat.sort(key=lambda c: c[0] != CANCAO)
        if not self.chat or agora < self.calado_em:
            return False
        nome, _ = self.chat.pop(0)
        self.calado_em = agora + (self.cfg["segundos_a_cantar"] if nome == CANCAO else FALA + 1)
        self.momento_em = max(self.momento_em, self.calado_em)
        if self._reagir(dict(evento=nome)):
            self.pedidas[nome] = agora  # os 10 minutos so contam se chegou a cantar
        return True

    def _pode(self, evento, agora):
        vezes, ultima = self.ditos.get(evento, (0, None))
        return vezes < VEZES.get(evento, 999) and (ultima is None or agora - ultima >= FOLGA.get(evento, 0))

    def _dito(self, evento, agora):
        self.ditos[evento] = self.ditos.get(evento, (0, None))[0] + 1, agora

    def _descansar(self, repouso, agora):
        """Muda a cara de repouso, e diz a idade do jogo: ha frases que so vem em certas idades. Repete-a de vez em quando: a pagina pode ter recarregado no OBS."""
        if repouso == self.repouso and agora < self.repouso_em:
            return
        self.repouso, self.repouso_em = repouso, agora + self.cfg["segundos_entre_repousos"]
        try:
            self.pedir(repouso)
        except Exception:
            self.repouso_em = agora + 300  # sem aviso: a primeira reaccao ja o da

    def _reagir(self, dados):
        self.livre_em = self.agora() + self.cfg["segundos_entre_reaccoes"]
        frase = self.falas and self.falas.frase(dados.get("evento") or dados["estado"], self.idade, dados.get("baixas", 0))
        if frase and (frase["pt"] or frase["en"]):
            dados = dados | {k: frase[k] for k in ("pt", "en", "voz") if frase[k]}
        feito = self._mandar(dados)
        if feito and frase:
            self.falas.saiu(frase)
        return feito

    def _mandar(self, dados):
        try:
            self.pedir(dados)
            return True
        except Exception as e:
            self.livre_em = self.momento_em = self.calado_em = self.agora() + 300
            self.avisar(f"O cao nao reagiu ({e}); volto a tentar daqui a 5 minutos.")
