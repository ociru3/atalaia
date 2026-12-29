"""Segue os castelos no minimapa do CaptureAge, para saber quando um e negado.

O CaptureAge desenha o castelo em construcao com contorno branco e o acabado com contorno preto.
Um contorno branco que desaparece sem passar a preto e um castelo que nao chegou a existir.
"""
import colorsys

from PIL import Image, ImageChops

import minimapa

TAMANHO = (614, 302)  # o minimapa num ecra de 2560x1440, onde o molde foi tirado

# O contorno do icone, a contar do canto de cima a esquerda: cada parte e uma lista de pontos.
_PARTES = [
    [(0, y) for y in range(1, 7)], [(x, 0) for x in range(1, 7)], [(7, y) for y in range(1, 5)],
    [(x, 5) for x in range(8, 19)], [(19, y) for y in range(1, 5)], [(x, 0) for x in range(20, 26)],
    [(26, y) for y in range(1, 7)], [(2, y) for y in range(10, 22)], [(24, y) for y in range(10, 22)],
    [(x, 23) for x in range(3, 11)], [(11, y) for y in range(16, 22)], [(15, y) for y in range(16, 22)],
    [(x, 23) for x in range(16, 24)],
]
_PONTOS = [p for parte in _PARTES for p in parte]
_DENTRO = [(x, y) for y in range(8, 14, 2) for x in range(5, 23, 2)] + [(x, y) for y in range(15, 21, 2) for x in (5, 7, 18, 20, 21)]
# Onde nao ha contorno: dentro do icone, entre as torres e ao lado das paredes. Serve para nao o ver em neve,
# em texto, num alerta todo branco ou nos quadrados que o CaptureAge desenha a volta dos ataques.
_VAZIO = _DENTRO + [(x, y) for y in (0, 1, 2) for x in range(9, 18)] + [(x, y) for y in range(13, 22) for x in (-1, 0, 26, 27)]
LARGURA, ALTURA = 27, 24
VE_SE, NAO_SE_VE = .72, .4  # parte do contorno que chega para dizer que o icone esta la, e que ja nao esta


def _engrossar(m):
    """O icone cai entre pixeis do ecra: aceita o contorno um pixel ao lado."""
    for dx, dy in ((1, 0), (0, 1)):
        m = ImageChops.lighter(m, ImageChops.offset(m, dx, dy))
    return m


def _parecenca(canal, limite, minimo=0):
    """Uma imagem que em cada ponto tem quantos pontos do contorno se veem com o canto do icone ai.

    `canal` passa o limite onde ha contorno. Desconta o que passar em `_VAZIO`. None se nenhum ponto chega a `minimo`:
    e o caso mais comum, e percebe-se cedo.
    """
    fina = canal.point([int(v > limite) for v in range(256)])
    grossa, soma = _engrossar(fina), Image.new("L", canal.size)
    for n, (dx, dy) in enumerate(_PONTOS, 1):
        soma = ImageChops.add(soma, ImageChops.offset(grossa, -dx, -dy))
        if minimo and n % 16 == 0 and soma.getextrema()[1] + len(_PONTOS) - n < minimo:
            return None  # mesmo que se vissem todos os que faltam, nao chegava
    if soma.getextrema()[1] < minimo:
        return None
    for dx, dy in _VAZIO:
        soma = ImageChops.subtract(soma, ImageChops.offset(fina, -dx, -dy))
    return soma


def brancos(mapa, minimo=0):
    """A parecenca de cada ponto do minimapa com um castelo em construcao."""
    r, g, b = mapa.convert("RGB").split()
    return _parecenca(ImageChops.darker(ImageChops.darker(r, g), b), 175, minimo)


def pretos(mapa):
    """O mesmo, com um castelo acabado."""
    r, g, b = mapa.convert("RGB").split()
    return _parecenca(ImageChops.invert(ImageChops.lighter(ImageChops.lighter(r, g), b)), 195)


def onde(soma):
    """Os cantos dos icones que se veem, o melhor de cada sitio."""
    minimo, w, dados, achados = VE_SE * len(_PONTOS), soma.width, soma.tobytes(), []
    if soma.getextrema()[1] < minimo:
        return []
    for v, x, y in sorted(((v, i % w, i // w) for i, v in enumerate(dados) if v >= minimo), reverse=True):
        # O minimapa e um losango; os cantos da imagem mostram o jogo por tras dele
        if abs(x + 13 - 307) / 307 + abs(y + 12 - 156) / 153 <= 1 and all(abs(x - a) > 8 or abs(y - b) > 8 for a, b in achados):
            achados.append((x, y))
    return achados


def _aqui(soma, canto):
    x, y = canto
    return max(soma.crop((x - 2, y - 2, x + 3, y + 3)).tobytes()) / len(_PONTOS)


class Castelos:
    """Um por partida. `ver` diz quantos castelos foram negados desde a ultima leitura."""

    def __init__(self, leituras=3, segundos=8):
        self.leituras = leituras  # quantas vezes tem de se ver a obra, e depois quantas seguidas a falta dela
        self.segundos = segundos  # uma obra desfeita antes disto foi so mudada de sitio
        self.obras = []

    def ver(self, mapa, px, cores, agora):
        """`mapa`: o minimapa em tamanho real; `px`: {(x, y): cor} de `minimapa.pixeis`, em metade do tamanho;
        `cores`: as dos jogadores."""
        if mapa.size != TAMANHO:
            mapa = mapa.resize(TAMANHO)
        # Sem nenhuma obra a seguir, basta saber que nao ha outra; e quase sempre assim.
        em_obra = brancos(mapa, 0 if self.obras else VE_SE * len(_PONTOS))
        for canto in onde(em_obra) if em_obra else []:
            if not any(abs(o["canto"][0] - canto[0]) <= 3 and abs(o["canto"][1] - canto[1]) <= 3 for o in self.obras):
                self.obras.append(dict(canto=canto, desde=agora, visto=agora, vezes=0, falta=0, dono=None, cores={}))
        negados, ficam, acabados = 0, [], pretos(mapa) if self.obras else None
        for o in self.obras:
            branco, preto = _aqui(em_obra, o["canto"]), _aqui(acabados, o["canto"])
            for cor in _cores_a_volta(px, o["canto"]):
                o["cores"][cor] = agora
            if preto > branco and preto >= .5:
                continue  # acabado
            if branco > NAO_SE_VE:
                o.update(visto=agora, falta=0, vezes=o["vezes"] + 1, dono=_dono(mapa, o["canto"], cores))
            elif preto < NAO_SE_VE:
                o["falta"] += 1
            if o["falta"] < self.leituras:
                ficam.append(o)
            elif o["vezes"] >= self.leituras and o["visto"] - o["desde"] >= self.segundos:
                # So e negado com o adversario ali; sem ele, foi o dono que desistiu
                negados += any(cor != o["dono"] and agora - quando <= 20 for cor, quando in o["cores"].items())
        self.obras = ficam
        return negados


def _cores_a_volta(px, canto, raio=18):
    x, y = (canto[0] + LARGURA // 2) // 2, (canto[1] + ALTURA // 2) // 2
    perto = {px.get((i, j), minimapa.DESCONHECIDO) for i in range(x - raio, x + raio + 1) for j in range(y - raio, y + raio + 1)}
    return perto - {minimapa.DESCONHECIDO}


def _dono(mapa, canto, cores):
    """De que jogador e o castelo: a cor mais parecida com a do icone, que deixa ver o terreno enquanto cresce."""
    pontos = sorted(mapa.getpixel((min(canto[0] + x, TAMANHO[0] - 1), min(canto[1] + y, TAMANHO[1] - 1))) for x, y in _DENTRO)
    r, g, b = (sorted(p[n] for p in pontos)[len(pontos) // 2] for n in range(3))
    tom, saturacao, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)

    def longe(cor):
        if cor not in minimapa.TONS:
            return 0 if saturacao < .25 else 180  # o cinzento nao tem tom
        a, z = minimapa.TONS[cor]
        meio = (a + (z - a) % 360 / 2) % 360
        return abs((tom * 360 - meio + 180) % 360 - 180)
    return min(sorted(cores), key=longe, default=None)
