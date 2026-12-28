"""O cao da live: uma pagina no OBS (fonte Browser) que muda de expressao quando o jogo aquece.

Sem ordens, a pagina comenta sozinha. Aqui so se decide quando reage; um erro nunca chega a camara.
"""
EVENTO = "moe-cao"
BATALHA = "batalha_grande"
NOVAS = dict(segundos_entre_momentos=10, tropas_batalha_grande=30)  # opcoes que um config.json antigo nao tem


class Cao:
    """Um por partida. `pedir(dados)` manda a ordem ao OBS: um estado com segundos, ou um evento que a pagina conhece."""

    def __init__(self, cfg, pedir, agora, avisar):
        self.cfg, self.pedir, self.agora, self.avisar = {**NOVAS, **cfg}, pedir, agora, avisar
        self.livre_em = 0                # antes disto nao volta a reagir a camara
        self.momento_em = 0              # nem a um grande momento, que passa a frente
        self.ultimo_ataque = agora()     # a partida comeca calma
        self.ja_reagiu = False           # uma furia por batalha

    def ver(self, modo, momentos=(), contas=(None, None)):
        """`modo`: o que a camara esta a seguir (ver `Camara.passo`); `momentos` e `contas`: ver `Momentos`."""
        grande, agora = modo == "batalha grande", self.agora()
        calma = agora - self.ultimo_ataque
        if grande or modo == "ataque":
            self.ultimo_ataque = agora
        if not grande:
            self.ja_reagiu = False
        if momentos and agora >= self.momento_em:
            self.momento_em = agora + self.cfg["segundos_entre_momentos"]
            return self._reagir(dict(evento=momentos[0]))
        if agora < self.livre_em:
            return
        if grande and not self.ja_reagiu:
            self.ja_reagiu = True
            tropas = [c[0] for c in contas if c]
            muitas = len(tropas) == 2 and min(tropas) >= 8 and sum(tropas) >= self.cfg["tropas_batalha_grande"]
            self._reagir(dict(evento=BATALHA) if muitas else dict(estado="furia", segundos=self.cfg["furia"]))
        elif modo == "ataque" and calma >= self.cfg["segundos_de_calma"]:
            self._reagir(dict(estado="choque", segundos=self.cfg["choque"]))

    def _reagir(self, dados):
        self.livre_em = self.agora() + self.cfg["segundos_entre_reaccoes"]
        try:
            self.pedir(dados)
        except Exception as e:
            self.livre_em = self.momento_em = self.agora() + 300
            self.avisar(f"O cao nao reagiu ({e}); volto a tentar daqui a 5 minutos.")
