import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import zoom


class CaptureAge:
    """Guarda tres zooms, como o verdadeiro. `escreve`: se o ficheiro de definicoes muda logo."""

    def __init__(self, guardado=0, escreve=True, a_frente=True):
        self.guardado = self.ficheiro = guardado
        self.actual, self.escreve, self.a_frente = 9, escreve, a_frente
        self.CAPTUREAGE, self.avisos, self.espera = "CaptureAge", [], 0

    def atalho(self, janela, *teclas):
        assert janela == "CaptureAge" and teclas in ((zoom.ALT, zoom.DOIS), (zoom.SHIFT, zoom.ALT, zoom.DOIS))
        if self.a_frente and len(teclas) == 2:
            self.actual = self.guardado
        elif self.a_frente:
            self.guardado = self.actual
            self.ficheiro = self.guardado if self.escreve else self.ficheiro
        return self.a_frente

    def rodar(self, janela, x, y, voltas):
        assert 0 < x < 1 and 0 < y < .8  # nunca por cima do minimapa
        self.actual += voltas
        return self.a_frente

    def dormir(self, s):
        self.espera += s

    def programa(self, voltas=1):
        return zoom.Zoom(voltas, self, self.dormir, self.avisos.append, lambda: self.ficheiro)


ca = CaptureAge()
z = ca.programa()
for _ in range(5):
    z.por()
    ca.actual += 3  # alguem mexeu no zoom a meio do jogo
    assert ca.guardado == -1
z.por()
assert ca.actual == -1 and len(ca.avisos) == 1 and "agora e -1" in ca.avisos[0], ca.avisos
z = ca.programa()  # no arranque seguinte ja esta guardado: nao afasta mais
z.por()
assert ca.actual == ca.guardado == -1
ca = CaptureAge(escreve=False)  # o ficheiro so muda quando o CaptureAge fecha
z = ca.programa()
for _ in range(4):
    z.por()
assert ca.actual == ca.guardado == -1 and "valor antigo" in ca.avisos[0], ca.avisos
for ca, voltas, fica in ((CaptureAge(-3), 1, -3), (CaptureAge(0), 0, 0), (CaptureAge(None), 1, None)):  # o zoom que a pessoa escolheu; opcao desligada; sem valor
    z = ca.programa(voltas)
    z.por(), z.por()
    assert ca.actual == ca.guardado == fica and len(ca.avisos) == 1
ca = CaptureAge(a_frente=False)  # outra janela a frente: tenta no jogo seguinte
z = ca.programa()
z.por()
ca.a_frente = True
z.por()
assert ca.actual == -1

f = Path(tempfile.mkdtemp()) / "x.json"
assert zoom.guardado(f) is None
for texto, valor in ((json.dumps(dict(zoomLevels=dict(one=4, two=-1.5, three=-4))), -1.5), ("{", None), ("[]", None), ('{"zoomLevels": {"two": "a"}}', None)):
    f.write_text(texto, encoding="utf-8")
    assert zoom.guardado(f) == valor
print("ok")
