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
from momentos import CASTELO, CASTLE, IMPERIAL, JAVALI, MANGONEL, PARADO, PRIMEIRO, Momentos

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
    momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: list(e)), mangoneis=staticmethod(lambda e: list(mangoneis)), parados=staticmethod(lambda e: [None, None]),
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
    """Um ecra com (comida, ouro, idade) de cada jogador. Sem cor, o brasao e o da idade a caminho: 1.5 e o II apagado."""
    img = Image.new("RGB", (2560, 1440), (34, 34, 34))
    for (comida, ouro, x0), (*numeros, idade) in zip(ecras._RECURSOS, valores):
        for (x, y, *_), texto in zip((comida, ouro), map(str, numeros)):
            for c in texto:
                img.paste(Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((11, 19)), (x + 4, y + 4))
                x += 13
        brasao = Image.frombytes("L", (18, 8), ecras._IDADES[int(idade + .5)]).resize((36, 16), Image.NEAREST)
        img.paste(Image.merge("RGB", (brasao.point([min(255, v + (0 if idade % 1 else 40)) for v in range(256)]), brasao, brasao)), (x0, 13))
    return img



for par in [((45, 393, 3), (34, 445, 3)), ((701, 151, 2), (68, 1207, 4)), ((0, 9, 1), (1444, 786, 2)), ((520, 9, 1.5), (90, 10, 2.5)), ((520, 9, 3.5), (90, 10, 4))]:
    assert ecras.recursos(cima(*par)) == list(par), (par, ecras.recursos(cima(*par)))
assert ecras.recursos(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [(None, None, None)] * 2


def avisos(leituras, inicio=700, passo=4, quase=None):
    """`leituras`: [(esquerda, direita)], cada um (comida, ouro, idade)."""
    m, achados = Momentos(quase), []
    m.castelos.ver = lambda *a: 0
    momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]), parados=staticmethod(lambda e: [None, None]),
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
assert avisos([((c, o, None), pobre) for c, o, _ in sobe]) == avisos([((c, o, 1.5), pobre) for c, o, _ in sobe]) == []  # so em Feudal se clica Castle
assert avisos([(s, (50, 50, 2.5)) for s in sobe]) == []                      # o outro ja clicou
rico = [(n, 720, 3) for n in (820, 880, 940, 1000)]
assert avisos([(r, pobre) for r in rico], inicio=1800) == [(2, IMPERIAL)]
assert avisos([(r, (50, 50, 4)) for r in rico], inicio=1800) == []
assert avisos([((950, 720, 2), (50, 50, 3))] * 4, inicio=1800) == []         # ainda esta em Feudal
assert avisos([((None, 160, 2), pobre) if n == 1 else (s, pobre) for n, s in enumerate(sobe)]) == [(2, CASTLE)]
assert avisos([(s, pobre) for s in sobe], quase={CASTLE: dict(comida=770, ouro=150)}) == [(3, CASTLE)]
# o aviso e para antes do clique
assert avisos([((650, 160, 2), pobre), ((20, 10, 2.5), pobre), ((650, 100, 2.5), pobre), ((720, 160, 2.5), pobre)]) == []
m = Momentos()
assert CASTLE not in m.tarde


# --- Town Center parado: a coluna IDL TC da tabela em baixo
def tabela(*textos):
    img = Image.new("RGB", (2560, 1440), (34, 34, 34))
    for y, texto in zip((1327, 1388), textos):
        x = 2440 - sum(6 if c == ":" else 11 for c in texto)
        for c in texto:
            if c == ":":
                for dy in (5, 14):
                    img.paste((221, 221, 221), (x + 1, y + dy, x + 4, y + dy + 3))
                x += 6
            else:
                img.paste(Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((10, 17)), (x, y))
                x += 11
    return img


assert ecras.parados(tabela("0:03", "13:57")) == [3, 837] and ecras.parados(tabela("2:04", "1:02:33")) == [124, 3753]
assert ecras.parados(tabela("4:78", "257")) == ecras.parados(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [None, None]
assert ecras.parados(tabela("1:19", "0:15").resize((1920, 1080), Image.LANCZOS)) == [79, 15]


def parado(tempo, idade=lambda t: 2, ate=700, passo=6, inicio=200):
    """`tempo(t)`: o que a tabela mostra ao segundo `t` do jogo, para o jogador da direita."""
    m, achados = Momentos(), []
    m.castelos.ver = lambda *a: 0
    for t in range(inicio, ate, passo):
        momentos.ecras = type("E", (), dict(
            contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]), parados=staticmethod(lambda e: [5, tempo(t)]),
            recursos=staticmethod(lambda e: [(100, 100, 2), (None, 100, idade(t))])))
        achados += [(t, a) for a in m.ver(None, None, {}, {1, 2}, t, t) if a == PARADO]
    return achados


f = parado(lambda t: max(0, t - 300))  # para aos 300: passa dos 2 minutos aos 420, e confirma na leitura seguinte
assert len(f) == 1 and 424 <= f[0][0] <= 434, f
assert parado(lambda t: min(t - 200, 120)) == []                       # dois minutos certos ainda nao
assert len(parado(lambda t: 130)) == 1                                 # quem abre o jogo a meio
assert len(parado(lambda t: None if t % 4 else max(0, t - 300))) == 1  # leituras falhadas pelo meio
assert parado(lambda t: 431 if t == 302 else 31) == []                 # um algarismo mal lido
assert len(parado(lambda t: t - 200, idade=lambda t: 2.5)) == 1        # a caminho da Castle Age ainda e antes dela
assert parado(lambda t: t - 200, idade=lambda t: 3) == parado(lambda t: t - 200, idade=lambda t: None) == []


# --- primeiro ataque
def primeiro(px, inicio=300, vezes=3, piscos=((.5, .5, 4),)):
    m = Momentos()
    m.castelos.ver = lambda *a: 0
    return [a for n in range(vezes) for a in m.ver(None, None, px, {1, 2}, inicio + 6 * n, n, piscos) if a == PRIMEIRO]


momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]), parados=staticmethod(lambda e: [None, None]),
                                   recursos=staticmethod(lambda e: [(None, None, None)] * 2)))
m = Momentos()
assert not m.a_cacar                                                         # sem relogio nao se sabe
m.castelos.ver = lambda *a: 0
for relogio, caca in ((300, True), (880, True), (900, False)):
    m.ver(None, None, {}, {1, 2}, relogio, relogio)
    assert m.a_cacar is caca
dele, meu = {(150, 74): 1, (151, 74): 1}, {(156, 76): 2, (156, 77): 2}
assert primeiro(dele | meu) == [PRIMEIRO]                                    # uma vez so
assert primeiro(dele) == primeiro(dele | {(190, 76): 2, (190, 77): 2}) == []  # a cacar
momentos.ecras.contas = staticmethod(lambda e: [(1, 12), (2, 11)])
assert primeiro(dele | meu) == []                                            # so ha batedores
momentos.ecras.contas = staticmethod(lambda e: [(1, 12), (4, 13)])
assert primeiro(dele | meu) == [PRIMEIRO]
momentos.ecras.contas = staticmethod(lambda e: [None, None])
assert primeiro(dele | meu, piscos=()) == primeiro(dele | meu, inicio=900) == []

momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]), parados=staticmethod(lambda e: [None, None]),
                                   recursos=staticmethod(lambda e: list(e))))
m = Momentos()
m.castelos.ver = lambda *a: 0
vistas = []
for n, idade in enumerate((2, 3, 2, 3, None, 3, 3, None, 2)):  # so conta a segunda leitura seguida, e nao volta atras
    m.ver([(9, 9, idade), (9, 9, 2)], None, {}, {1, 2}, 900 + n, n)
    vistas.append(m.idade)
assert vistas == [0, 0, 0, 0, 0, 0, 3, 3, 3], vistas
momentos.ecras = type("E", (), dict(contas=staticmethod(lambda e: [None, None]), mangoneis=staticmethod(lambda e: [False, False]), parados=staticmethod(lambda e: [None, None]),
                                   recursos=staticmethod(lambda e: [(None, None, None)] * 2)))

# sem relogio, ou com ele parado, nao conclui nada
m = Momentos()
m.castelos.ver = lambda *a: 1
assert m.ver(ele, None, {}, {1, 2}, None, 0) == [] and m.lidas == [None, None]
assert m.ver(ele, None, {}, {1, 2}, 900, 0) == [CASTELO] and m.ver(ele, None, {}, {1, 2}, 900, 2) == []


def pausas(relogios, passo=1.75):
    """Os segundos reais em que avisa de uma pausa, com uma leitura do relogio em cada `passo`."""
    p = momentos.Pausa()
    return [round(n * passo) for n, r in enumerate(relogios) if p.ver(r, n * passo)]


andar = list(range(1290, 1320, 6))                                   # 5 leituras
assert pausas(andar + [1320] * 43 + [1326, 1332]) == [18]            # a pausa de 76 s do Hera vs Benanji: uma vez
assert pausas(andar + [1320, None] * 10) == [19]                     # com leituras falhadas
assert pausas(andar + [1320] * 9 + [1328] + [1320] * 20) == [18]     # um algarismo mal lido nao e outra pausa
assert pausas(andar + [1320] * 9 + [1326, 1332, 1338, 1344] + [1350] * 9) == [18, 40]
assert pausas([0] * 30 + andar) == pausas([None] * 30) == []         # a carregar
assert pausas(andar + [1320] * 5 + [1326]) == []                     # um soluco
m = Momentos()
m.castelos.ver = lambda *a: 0
ditos = [m.ver(ele, None, {}, {1, 2}, r, n * 2) for n, r in enumerate(andar + [1320] * 6)]
assert ditos[-2:] == [["pausa"], []] and "pausa" not in m.tarde, ditos
m.ver(ele, None, {}, {1, 2}, 1326, 99)
assert "pausa" in m.tarde                                            # ja recomecou: o cao cala-se
print("ok")
