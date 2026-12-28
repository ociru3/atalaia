"""Testa o assistente de camara com um CaptureAge desenhado: so pode clicar no minimapa, e so quando deve."""
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import assistente
import camara
import ecras
import minimapa
import registo

registo.PASTA = Path(tempfile.mkdtemp())
CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))
CFG["registo"]["gravacoes"] = str(registo.PASTA / "*.aoe2record")


def escrever(img, texto):
    """O relogio do CaptureAge, com as medidas do verdadeiro."""
    d, x = ImageDraw.Draw(img), 1190 + {4: 70, 5: 63}[len(texto)]
    for c in texto:
        if c == ":":
            for y in (18, 27):
                d.rectangle([x, 155 + y, x + 3, 159 + y], fill=(230, 230, 230))
            x += 6
            continue
        for n in range(96):
            if ecras._ALGARISMOS[c] >> (95 - n) & 1:
                d.rectangle([x + n % 8, 169 + n // 8 * 1.6, x + n % 8, 170.6 + n // 8 * 1.6], fill=(230, 230, 230))
        x += 12
    return img


class Mundo:
    """`cena(t)`: jogo, sem relogio, menu, resultado ou timeline; `rato(t)`: ha quanto tempo a pessoa nao mexe."""

    def __init__(self, cena=lambda t: "jogo", rato=lambda t: 99, frente=lambda t: True, recomeca=9999, cores=((0, 0, 255), (255, 0, 0)), pausa=None):
        self.t, self.cena, self.rato, self.recomeca, self.cores = 0.0, cena, rato, recomeca, cores
        self.cliques, self.log = [], []
        self.jan = SimpleNamespace(CAPTUREAGE="c", a_frente=lambda n: frente(self.t), fotografar=self.foto, em_pausa=lambda: bool(pausa and pausa(self.t)),
                                   segundos_sem_mexer=lambda: rato(self.t), segundos_sem_uso=lambda: 9999, clicar_e_voltar=self.clicar)

    def foto(self, _):
        cena, t = self.cena(self.t), self.t % self.recomeca
        img = Image.new("RGB", (2560, 1440), (40, 90, 40))
        d = ImageDraw.Draw(img)
        if cena == "menu":
            return img
        sobe = 42 if cena == "timeline" else 0
        for k, (cor, x) in enumerate(zip(self.cores, (1130, 1330))):
            d.rectangle([x, 1240 - sobe, x + 60, 1290 - sobe], fill=cor)
            for n in range(6):  # unidades a andar
                a, b = x - 50 + 25 * n, 1200 - sobe + int(t * (2 + n) + 40 * k) % 120
                d.rectangle([a, b, a + 7, b + 7], fill=cor)
        for n in range(8):  # ouro, parado
            d.rectangle([1150 + 30 * n, 1330 - sobe, 1162 + 30 * n, 1342 - sobe], fill=(230, 200, 40))
        if sobe:
            d.rectangle([0, .9725 * 1440, 2560, .981 * 1440], fill=(17, 17, 17))
            d.rectangle([0, .9815 * 1440, 2560, 1440], fill=(221, 221, 221))
        if cena != "sem relogio":
            s = int(60 + 2 * t)
            escrever(img, f"{s // 60}:{s % 60:02}")
        if cena == "resultado":
            d.rectangle([.344 * 2560, 0, .656 * 2560, .652 * 1440], fill=(26, 26, 26))
            d.rectangle([.402 * 2560, .607 * 1440, .475 * 2560, .642 * 1440], fill=(204, 180, 105))
        return img

    def clicar(self, _, x, y):
        self.cliques.append((self.t, x, y))
        return True

    def dormir(self, s):
        self.t += s
        if self.t > self.fim:
            raise KeyboardInterrupt

    def correr(self, fim=60):
        self.fim = fim
        assistente.log = camara.log = self.log.append
        self.a = assistente.Assistente(CFG, self.jan, dormir=self.dormir, agora=lambda: self.t)
        try:
            self.a.correr()
        except KeyboardInterrupt:
            pass
        return self

    def entre(self, a, b):
        return [c for c in self.cliques if a <= c[0] < b]


m = Mundo().correr()
assert len(m.cliques) >= 2 and m.a.cores.actuais() == {1, 2}, (m.cliques, m.a.cores.actuais())
z = CFG["minimapa"]
assert all(z["x0"] < x < z["x1"] and z["y0"] < y < z["y1"] for _, x, y in m.cliques)
assert not any(hasattr(m.a, n) for n in ("obs", "recs", "painel", "abrir"))  # nao tem como lhes mexer
assert not list(registo.PASTA.glob("*/jogo.json")) and list(registo.PASTA.glob("_assistente/*/jogo.json"))

# azul-turquesa e roxo, com a cor desbotada que o CaptureAge lhes da
assert Mundo(cores=((90, 225, 205), (190, 60, 240))).correr(40).a.cores.actuais() == {5, 6}
assert minimapa.cor_de(90, 225, 205) == 5 and minimapa.cor_de(96, 210, 30) == 3

# nunca clica com outra janela a frente, num menu, no resultado, em pausa ou com a pessoa a mexer no rato
for nome, kw in dict(frente=dict(frente=lambda t: not 20 <= t < 40), menu=dict(cena=lambda t: "menu" if 20 <= t < 40 else "jogo"),
                     resultado=dict(cena=lambda t: "resultado" if 20 <= t < 40 else "jogo"), pausa=dict(pausa=lambda t: 20 <= t < 40),
                     rato=dict(rato=lambda t: 1 if 20 <= t < 40 else 99)).items():
    m = Mundo(**kw).correr(80)
    assert m.entre(0, 20) and not m.entre(22 if nome == "pausa" else 20, 40) and m.entre(40, 80), (nome, m.cliques, m.log)
assert not Mundo(cena=lambda t: "menu").correr(30).cliques and not Mundo(cena=lambda t: "sem relogio").correr(30).cliques

# o relogio deixa de se ler, mas o minimapa e o mesmo: continua
m = Mundo(cena=lambda t: "jogo" if t < 20 else "sem relogio").correr(80)
assert m.entre(40, 80), m.log

# barra de timeline ligada: o minimapa esta mais acima, e nenhum clique cai na barra nem nos controlos
m, n = Mundo(cena=lambda t: "timeline").correr(), Mundo().correr()
assert m.cliques and max(y for _, _, y in m.cliques) < z["y1"] - assistente.TIMELINE_SOBE
assert all(abs(a[1] - b[1]) < .004 and abs(b[2] - a[2] - 42 / 1440) < .004 for a, b in zip(m.cliques[:2], n.cliques[:2])), (m.cliques, n.cliques)

# outro jogo aberto pela pessoa: recomeca sozinho
m = Mundo(recomeca=100).correr(150)
assert m.log.count("Outro jogo no CaptureAge.") == 1 and m.entre(110, 150), m.log
print("ok")
