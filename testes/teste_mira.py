"""Testa se a camara acompanha uma luta que se desloca e se corrige um clique que cai sempre ao lado."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import camara
import minimapa

registo = []
camara.log = registo.append
CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))


def mapa(centro, medida=(461, 227), lado=(.2, .23)):
    img = Image.new("RGB", medida, (75, 146, 66))
    w, h = medida
    (x, y), (a, b) = centro, lado
    ImageDraw.Draw(img).rectangle([(x - a / 2) * w, (y - b / 2) * h, (x + a / 2) * w, (y + b / 2) * h], outline=(240, 240, 240))
    return img


for medida in ((461, 227), (614, 302)):
    for c in ((.5, .5), (.41, .62)):
        lido = minimapa.moldura(mapa(c, medida))
        assert max(abs(lido[0] - c[0]), abs(lido[1] - c[1])) < .005, (c, lido)
assert minimapa.moldura(Image.new("RGB", (461, 227), (75, 146, 66))) is None


def cliques(desvio, quantos=30, falso=lambda n: (0, 0)):
    m, t, erros = camara.Mira(), 0, []
    for n in range(quantos):
        alvo = (.42 + n % 5 * .03, .45 + n % 3 * .04)
        foi = m.apontar(alvo, t)
        onde = tuple(p + d + f for p, d, f in zip(foi, desvio, falso(n)))
        m.ver(lambda: mapa(onde), t + .3)  # cedo de mais: ainda nao se mexeu
        m.ver(lambda: mapa(onde), t + 2)
        t += 5
        erros.append(max(abs(onde[0] - alvo[0]), abs(onde[1] - alvo[1])))
    return m.acerto, erros


assert cliques((0, 0))[0] == (0, 0) and len(registo) == 1          # certo: nao mexe
acerto, erros = cliques((.02, -.015))
assert abs(erros[0] - .02) < .001 and max(erros[10:]) < .008 and len(registo) == 2, (acerto, erros)
assert cliques((0, 0), falso=lambda n: (.03 * (n % 3 - 1), 0))[0] == (0, 0)  # desvios ao acaso: a pessoa mexeu na camara
assert cliques((.2, 0))[0] == (0, 0)                          # grande de mais para ser a mira


# --- uma luta que anda: a camara vai atras sem esperar 30 s, e sem tremer se ela estiver parada
def luta(passo, segundos=40):
    t, feitos = [0.0], []
    c = camara.Camara(CFG, lambda: t[0], lambda p: feitos.append((t[0], p)) or True)
    longe = []
    while t[0] < segundos:
        x = 120 + passo * t[0]
        imagens = []
        for n in range(5):
            img = Image.new("RGB", (307, 151), (75, 146, 66))
            for k in range(6):
                a, b = int(x) + 5 * k, 70 + 4 * (k % 2)
                ImageDraw.Draw(img).rectangle([a, b, a + 2, b + 2], fill=(255, 255, 255) if n % 2 and k < 4 else (230, 20, 20) if k % 2 else (20, 20, 230))
            imagens.append(img)
        c.passo(imagens, minimapa.pixeis(imagens[0], {1, 2}), {1, 2}, {1: 40, 2: 40})
        if feitos and t[0] > 5:
            longe.append(abs(feitos[-1][1][0] - (x + 8.5) / 307))
        t[0] += 1.5
    return feitos, max(longe)


parada, _ = luta(0)
assert len(parada) <= 3, parada
anda, longe = luta(1.5)
assert longe < .035 and all(b[0] - a[0] >= 3 for a, b in zip(anda, anda[1:])), (longe, anda)
print("ok")
