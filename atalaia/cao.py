"""O cao da live: uma pagina no OBS (fonte Browser) que muda de expressao quando o jogo aquece.

Sem ordens, a pagina comenta sozinha. Aqui so se decide quando reage; um erro nunca chega a camara.
"""
EVENTO = "moe-cao"
BATALHA = "batalha_grande"
AVISOS = ("castle_em_breve", "imperial_em_breve")  # uma vez por partida: esperam a vez dele em vez de se perderem
CANTA = ("castelo_negado", "tiro_mangonel", "aldeao_javali")  # a pagina canta 13 s e entretanto nao ouve mais nada
NOVAS = dict(segundos_entre_momentos=10, segundos_a_cantar=14, segundos_de_aviso=15, segundos_entre_repousos=30, tropas_batalha_grande=30)  # opcoes que um config.json antigo nao tem


class Cao:
    """Um por partida. `pedir(dados)` manda a ordem ao OBS: um estado com segundos, ou um evento que a pagina conhece."""

    def __init__(self, cfg, pedir, agora, avisar):
        self.cfg, self.pedir, self.agora, self.avisar = {**NOVAS, **cfg}, pedir, agora, avisar
        self.livre_em = 0                # antes disto nao volta a reagir a camara
        self.momento_em = 0              # nem a um grande momento, que passa a frente
        self.repouso, self.repouso_em = None, 0  # a cara que tem quando nada acontece, e quando se lhe disse
        self.aviso = None                # (nome, ate quando ainda vem a tempo)
        self.ultimo_ataque = agora()     # a partida comeca calma
        self.ja_reagiu = False           # uma furia por batalha

    def ver(self, modo, momentos=(), contas=(None, None), idade=0):
        """`modo`: o que a camara esta a seguir (ver `Camara.passo`); `momentos`, `contas` e `idade`: ver `Momentos`."""
        grande, agora = modo == "batalha grande", self.agora()
        self._descansar("castle" if idade >= 3 else "normal", agora)
        calma = agora - self.ultimo_ataque
        if grande or modo == "ataque":
            self.ultimo_ataque = agora
        if not grande:
            self.ja_reagiu = False
        for nome in momentos:
            if nome in AVISOS:
                self.aviso = nome, agora + self.cfg["segundos_de_aviso"]
        nome = next((m for m in momentos if m not in AVISOS), None)
        if agora >= self.momento_em:
            if not nome and self.aviso:
                (nome, ate), self.aviso = self.aviso, None
                nome = nome if agora <= ate else None
            if nome:
                self.momento_em = agora + self.cfg["segundos_a_cantar" if nome in CANTA else "segundos_entre_momentos"]
                return self._reagir(dict(evento=nome))
        if agora < self.livre_em:
            return
        if grande and not self.ja_reagiu:
            self.ja_reagiu = True
            tropas = [c[0] for c in contas if c]
            muitas = len(tropas) == 2 and min(tropas) >= 8 and sum(tropas) >= self.cfg["tropas_batalha_grande"]
            self._reagir(dict(evento=BATALHA) if muitas else dict(estado="furia", segundos=self.cfg["furia"]))
        elif modo == "ataque" and calma >= self.cfg["segundos_de_calma"]:
            self._reagir(dict(estado="choque", segundos=self.cfg["choque"]))

    def _descansar(self, repouso, agora):
        """Muda a cara de repouso. Repete-a de vez em quando: a pagina pode ter recarregado no OBS."""
        if repouso == self.repouso and agora < self.repouso_em:
            return
        self.repouso, self.repouso_em = repouso, agora + self.cfg["segundos_entre_repousos"]
        try:
            self.pedir(dict(repouso=repouso))
        except Exception:
            self.repouso_em = agora + 300  # sem aviso: a primeira reaccao ja o da

    def _reagir(self, dados):
        self.livre_em = self.agora() + self.cfg["segundos_entre_reaccoes"]
        try:
            self.pedir(dados)
        except Exception as e:
            self.livre_em = self.momento_em = self.agora() + 300
            self.avisar(f"O cao nao reagiu ({e}); volto a tentar daqui a 5 minutos.")
