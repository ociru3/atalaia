"""O cao da live: uma pagina no OBS (fonte Browser) que muda de expressao quando o jogo aquece.

Sem ordens, a pagina comenta sozinha. Aqui so se decide quando reage; um erro nunca chega a camara.
"""
EVENTO = "moe-cao"


class Cao:
    """Um por partida. `pedir(estado, segundos)` manda a ordem ao OBS."""

    def __init__(self, cfg, pedir, agora, avisar):
        self.cfg, self.pedir, self.agora, self.avisar = cfg, pedir, agora, avisar
        self.livre_em = 0                # antes disto nao volta a reagir
        self.ultimo_ataque = agora()     # a partida comeca calma
        self.ja_reagiu = False           # uma furia por batalha

    def ver(self, modo):
        """`modo`: o que a camara esta a seguir (ver `Camara.passo`)."""
        grande, agora = modo == "batalha grande", self.agora()
        calma = agora - self.ultimo_ataque
        if grande or modo == "ataque":
            self.ultimo_ataque = agora
        if not grande:
            self.ja_reagiu = False
        if agora < self.livre_em:
            return
        if grande and not self.ja_reagiu:
            self.ja_reagiu = True
            self._reagir("furia")
        elif modo == "ataque" and calma >= self.cfg["segundos_de_calma"]:
            self._reagir("choque")

    def _reagir(self, estado):
        self.livre_em = self.agora() + self.cfg["segundos_entre_reaccoes"]
        try:
            self.pedir(estado, self.cfg[estado])
        except Exception as e:
            self.livre_em = self.agora() + 300
            self.avisar(f"O cao nao reagiu ({e}); volto a tentar daqui a 5 minutos.")
