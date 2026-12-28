"""Testa o reconhecimento dos grandes momentos: castelo negado, tiro de mangonel, aldeao morto pelo javali."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import castelos
import ecras
import momentos
from castelos import Castelos
from momentos import CASTELO, CASTLE, IMPERIAL, JAVALI, MANGONEL, Momentos

TERRENO, VERMELHO, AZUL = (92, 142, 70), (170, 35, 0), (40, 40, 160)


# --- castelos no minimapa
def mapa(contorno=None, canto=(300, 140), dentro=VERMELHO, quadrado=False):
    img = Image.new("RGB", castelos.TAMANHO, TERRENO)
    d = ImageDraw.Draw(img)
    x, y = canto
    if contorno:
        d.rectangle((x + 2, y + 6, x + 24, y + 22), fill=dentro)
        d.point([(x + a, y + b) for a, b in castelos._PONTOS], fill=contorno)
    if quadrado:  # o CaptureAge marca assim um ataque
        for n in range(0, 12, 4):
            d.rectangle((x + n, y + n, x + 26 - n, y + 23 - n), outline="white")
    return img


BRANCO, PRETO = (255, 255, 255), (0, 0, 0)
INIMIGO = {(160, 80): 1, (161, 80): 1}


def seguir(plano, px=INIMIGO):
    """`plano`: [(quantas leituras, minimapa)], de 2 em 2 segundos. Devolve em que leituras houve um castelo negado."""
    c, n, negados = Castelos(), 0, []
    for vezes, img in plano:
        for _ in range(vezes):
            if c.ver(img, px, {1, 2}, 2 * n):
                negados.append(n)
            n += 1
    return negados


obra, pronto, nada = mapa(BRANCO), mapa(PRETO), mapa()
assert seguir([(3, nada), (10, obra), (10, nada)]) == [15]          # tres leituras sem ele
assert seguir([(10, obra), (20, pronto), (10, nada)]) == []         # ficou pronto; cair depois e outra coisa
assert seguir([(10, obra), (2, nada), (5, obra), (5, pronto)]) == []  # tapado por instantes
assert seguir([(3, obra), (10, nada)]) == []                        # mudou-o logo de sitio
assert seguir([(10, obra), (10, nada)], px={}) == []                # ninguem ali: desistiu sozinho
assert seguir([(10, obra), (10, nada)], px={(160, 80): 2}) == []    # so os aldeoes do dono
assert seguir([(10, mapa(BRANCO, dentro=AZUL)), (10, nada)], px={(160, 80): 2}) == [12]
assert seguir([(10, mapa(quadrado=True)), (10, nada)]) == []
assert seguir([(10, Image.new("RGB", castelos.TAMANHO, BRANCO)), (10, nada)]) == []


# --- os numeros do topo
def topo(*valores):
    """Um ecra com (tropas, aldeoes) de cada jogador, escritos com os moldes dos algarismos."""
    img = Image.new("RGB", (2560, 1440), (26, 26, 26))
    for caixas, (tropas, aldeoes) in zip(ecras._CONTAS, valores):
        for (x0, y0, x1, _), v in zip(caixas, (tropas + aldeoes, tropas, aldeoes)):
            for n, c in enumerate(reversed(str(v))):
                img.paste(Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((9, 17)), (x1 - 12 - 11 * n, y0 + 4))
    return img


for par in [((0, 3), (1, 26)), ((9, 47), (15, 44)), ((38, 82), (100, 88)), ((67, 105), (24, 139))]:
    assert ecras.contas(topo(*par)) == list(par), (par, ecras.contas(topo(*par)))
errado = topo((9, 47), (15, 44))
errado.paste((26, 26, 26), ecras._CONTAS[0][2])
assert ecras.contas(errado) == [None, (15, 44)]
assert ecras.contas(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [None, None]
assert ecras.mangoneis(errado) == [False, False]


# --- tropas e aldeoes ao longo do jogo
def jogar(leituras, mangoneis=(False, False), passo=4, inicio=1000):
    """`leituras`: [(esquerda, direita)], cada um (tropas, aldeoes) ou None."""
    m, achados = Momentos(), []
    m.castelos.ver = lambda *a: 0
    momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: list(e)), mangoneis=staticmethod(lambda e: list(mangoneis)),
                                   recursos=staticmethod(lambda e: [(0, 0, None)] * 2)))
    for n, par in enumerate(leituras):
        achados += [(n, a) for a in m.ver(par, None, {}, {1, 2}, inicio + passo * n, 2 * n)]
    return achados


dele = (20, 60)
tiro = [((25, 60), dele), ((17, 60), dele), ((17, 60), dele), ((17, 60), dele)]
assert jogar(tiro, (False, True)) == [(2, MANGONEL)]
assert jogar(tiro) == jogar(tiro, (True, False)) == []              # sem mangoneis do outro lado
assert jogar(tiro, (False, True), passo=19) == []                   # o CaptureAge a acelerar
assert jogar([tiro[0], ((17, 60), (12, 60))] + tiro[2:], (False, True)) == []  # morreram dos dois lados: e uma batalha
assert jogar([tiro[0], tiro[1], tiro[0], tiro[0]], (False, True)) == []        # voltaram: estavam escondidos ou leu-se mal
assert jogar([tiro[0], (None, dele), tiro[1], tiro[2]], (False, True)) == [(3, MANGONEL)]  # uma leitura falhada

cedo = dict(inicio=200)
ele, menos, mais = ((1, 14), (1, 15)), ((1, 13), (1, 15)), ((1, 15), (1, 15))
assert jogar([ele, ele] + [menos] * 6, **cedo) == [(5, JAVALI)]
assert jogar([ele, ele, menos, menos, ele, ele, ele], **cedo) == []  # escondeu-se no Town Center
assert jogar([ele, ele, menos, menos, mais, mais], **cedo) == []
assert jogar([ele, ele] + [menos] * 6) == []                         # ja nao e inicio do jogo
assert jogar([((1, 14), (4, 15))] * 2 + [((1, 13), (4, 15))] * 6, **cedo) == []  # ha soldados: nao foi o javali
assert jogar([ele, ele] + [((1, 12), (1, 15))] * 6, **cedo) == []


# --- comida, ouro e idade
def cima(*valores):
    """Um ecra com (comida, ouro, tracos do brasao) de cada jogador. O V de IV sao dois tracos que se juntam em baixo."""
    img = Image.new("RGB", (2560, 1440), (34, 34, 34))
    d = ImageDraw.Draw(img)
    for (comida, ouro, x0), (*numeros, idade) in zip(ecras._RECURSOS, valores):
        for (x, y, *_), texto in zip((comida, ouro), map(str, numeros)):
            for c in texto:
                img.paste(Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((11, 19)), (x + 4, y + 4))
                x += 13
        for n in range(1 if idade == 4 else idade):
            d.rectangle((x0 + 10 + 7 * n, 14, x0 + 11 + 7 * n, 28), fill="white")
        if idade == 4:
            for lado in (-1, 1):
                d.line((x0 + 23 + 6 * lado, 14, x0 + 23, 28), fill="white", width=2)
    return img



for par in [((45, 393, 3), (34, 445, 3)), ((701, 151, 2), (68, 1207, 4)), ((0, 9, 1), (1444, 786, 2))]:
    assert ecras.recursos(cima(*par)) == list(par), (par, ecras.recursos(cima(*par)))
assert ecras.recursos(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [(None, None, None)] * 2


def avisos(leituras, inicio=700, passo=4, quase=None):
    """`leituras`: [(esquerda, direita)], cada um (comida, ouro, idade)."""
    m, achados = Momentos(quase), []
    m.castelos.ver = lambda *a: 0
    momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]),
                                       recursos=staticmethod(lambda e: list(e))))
    for n, par in enumerate(leituras):
        achados += [(n, a) for a in m.ver(par, None, {}, {1, 2}, inicio + passo * n, 2 * n)]
    return achados


pobre = (100, 100, 2)
sobe = [(n, 160, 2) for n in (600, 660, 720, 780, 20, 90, 700, 750)]
assert avisos([(s, pobre) for s in sobe]) == avisos([(pobre, s) for s in sobe]) == [(2, CASTLE)]  # uma vez so
assert avisos([(s, s) for s in sobe]) == [(2, CASTLE)]                       # e so para o primeiro
assert avisos([((700, 150, 2), pobre)] * 5) == avisos([((900, 100, 2), pobre)] * 5) == []  # mais de 700 e de 150
assert avisos([(pobre, pobre), ((720, 160, 2), pobre), (pobre, pobre)]) == []  # um algarismo mal lido
assert avisos([(s, (50, 50, 3)) for s in sobe]) == avisos([(pobre, pobre)] + [(s, (50, 50, 3)) for s in sobe[2:4]]) == []                        # o outro ja la esta
assert avisos([((c, o, None), pobre) for c, o, _ in sobe]) == [(2, CASTLE)]  # brasao por ler, ainda cedo
assert avisos([((c, o, None), pobre) for c, o, _ in sobe], inicio=1500) == []
rico = [(n, 720, 3) for n in (820, 880, 940, 1000)]
assert avisos([(r, pobre) for r in rico], inicio=1800) == [(2, IMPERIAL)]
assert avisos([(r, (50, 50, 4)) for r in rico], inicio=1800) == []
assert avisos([((950, 720, 2), (50, 50, 3))] * 4, inicio=1800) == []         # ainda esta em Feudal
assert avisos([((None, 160, 2), pobre) if n == 1 else (s, pobre) for n, s in enumerate(sobe)]) == [(2, CASTLE)]
assert avisos([(s, pobre) for s in sobe], quase={CASTLE: dict(comida=770, ouro=150)}) == [(3, CASTLE)]
m = Momentos()
m.castelos.ver = lambda *a: 0
vistas = []
for n, idade in enumerate((2, 3, 2, 3, None, 3, 3, None, 2)):  # so conta a segunda leitura seguida, e nao volta atras
    m.ver([(9, 9, idade), (9, 9, 2)], None, {}, {1, 2}, 900 + n, n)
    vistas.append(m.idade)
assert vistas == [0, 0, 0, 0, 0, 0, 3, 3, 3], vistas
momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]),
                                   recursos=staticmethod(lambda e: [(None, None, None)] * 2)))

# sem relogio, ou com ele parado, nao conclui nada
m = Momentos()
m.castelos.ver = lambda *a: 1
assert m.ver(ele, None, {}, {1, 2}, None, 0) == [] and m.lidas == [None, None]
assert m.ver(ele, None, {}, {1, 2}, 900, 0) == [CASTELO] and m.ver(ele, None, {}, {1, 2}, 900, 2) == []
print("ok")
