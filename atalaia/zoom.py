"""O zoom do mapa no CaptureAge.

O CaptureAge abre cada partida com o zoom numero 2 dos tres que guarda, salta para ele com Alt+2 e guarda nele o zoom
actual com Shift+Alt+2. O valor le-se no ficheiro de definicoes dele, onde este programa nunca escreve.
"""
import json
import os
from pathlib import Path

DEFINICOES = r"%APPDATA%\CaptureAge\persistedState_prod.json"
DE_FABRICA = 0
ALT, SHIFT, DOIS = 0x12, 0x10, 0x32
NO_MAPA = (.5, .45)  # longe do minimapa e dos quadros


def guardado(ficheiro=DEFINICOES):
    """O valor do zoom numero 2, ou None se nao se conseguir ler."""
    try:
        valor = json.loads(Path(os.path.expandvars(ficheiro)).read_text(encoding="utf-8"))["zoomLevels"]["two"]
        return valor if isinstance(valor, (int, float)) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class Zoom:
    """Poe o mapa sempre no mesmo zoom. Se o do CaptureAge ainda for o de fabrica, afasta-o `voltas` da roda do rato e guarda-o la.

    Quem o mudar a mao e carregar em Shift+Alt+2 fica com o seu: so se mexe no de fabrica, e uma vez por arranque.
    """

    def __init__(self, voltas, jan, dormir, avisar, ler=guardado):
        self.voltas, self.jan, self.dormir, self.avisar, self.ler = voltas, jan, dormir, avisar, ler
        self.feito, self.dito = False, "nada"

    def por(self):
        ca = self.jan.CAPTUREAGE
        if not self.jan.atalho(ca, ALT, DOIS):
            return
        valor = self.ler()
        if valor == DE_FABRICA and self.voltas and not self.feito:
            self.dormir(2)  # o CaptureAge anima a mudanca
            if not self.jan.rodar(ca, *NO_MAPA, -self.voltas):
                return
            self.feito = True
            self.dormir(2)
            if not self.jan.atalho(ca, SHIFT, ALT, DOIS):
                return
            for _ in range(5):
                self.dormir(1)
                valor = self.ler()
                if valor != DE_FABRICA:
                    break
            else:
                return self.avisar("Afastei o zoom do CaptureAge, mas o ficheiro dele ainda mostra o valor antigo.")
            self.avisar(f"Zoom do CaptureAge afastado e guardado: era {DE_FABRICA}, agora e {valor}.")
        elif valor != self.dito:
            self.avisar(f"Zoom do CaptureAge: {'nao consegui ler o valor' if valor is None else valor}.")
        self.dito = valor
