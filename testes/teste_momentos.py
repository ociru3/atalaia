"""Testa o reconhecimento dos grandes momentos da partida."""
import sys
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import avisos
import castelos
import ecras
import edificios
import minimapa
import momentos
from castelos import Castelos
from ecras import Baixas
from momentos import ATACADO, CASTELO, CASTLE, CONVERSAO, EDIFICIO, IMPERIAL, JAVALI, LUTA, MANGONEL, PARADO, PERDAS, PRIMEIRO, Momentos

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
    assert ecras.contas(topo(*par).resize((1920, 1080), Image.LANCZOS)) == list(par), par
errado = topo((9, 47), (15, 44))
errado.paste((26, 26, 26), ecras._CONTAS[0][2])
TINTAS = {1: (100, 118, 200), 2: (152, 50, 48), 4: (208, 200, 95), 7: (175, 175, 177), 8: (190, 128, 50)}
for (a, b), cores in (((1, 2), {1, 2}), ((2, 1), {1, 2}), ((4, 1), {1, 4}), ((2, 7), {2, 7}), ((7, 1), {1, 7}), ((8, 2), {2, 8})):
    img = topo((20, 60), (18, 70))
    for x, cor in ((880, a), (1600, b)):
        img.paste(TINTAS[cor], (x, 66, x + 80, 84))
        img.paste((230, 230, 230), (x + 20, 70, x + 50, 80))
    for ecra in (img, img.resize((1920, 1080), Image.LANCZOS)):
        assert ecras.tropas(ecra, cores) == {a: 20, b: 18}, (a, b)
assert ecras.tropas(img, None) is ecras.tropas(img, {1}) is ecras.tropas(errado, {1, 2}) is None
assert ecras.contas(errado) == [None, (15, 44)]
assert ecras.contas(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [None, None]
assert ecras.mangoneis(errado) == ecras.trebs_abertas(errado) == [False, False]


# --- as trebs: o CaptureAge muda o desenho quando abrem
def quadro(desenho, x, y, numeros=False):
    img = topo((9, 47), (15, 44))
    img.paste(Image.frombytes("L", (9, 9), desenho).resize((45, 45), 0), (x, y))
    if numeros:  # quantas ha, e quantas se estao a fazer
        img.paste((235, 235, 235), (x + 25, y + 27, x + 45, y + 45))
        img.paste((235, 235, 235), (x, y, x + 13, y + 18))
    return img


for x, y, certo in ((259, 80, [True, False]), (259 + 56 * 4, 149, [True, False]), (1808 + 56 * 7, 80, [False, True])):
    assert ecras.trebs_abertas(quadro(ecras._TREB_ABERTA, x, y)) == ecras.trebs_abertas(quadro(ecras._TREB_ABERTA, x, y, True)) == certo
    assert ecras.mangoneis(quadro(ecras._TREB_ABERTA, x, y)) == ecras.trebs_abertas(quadro(ecras._MANGONEL, x, y)) == [False, False]
CARROCA = bytes.fromhex("8c3402151f196d6d8fbe4653a7946d6f4868be8cab7d5c6f7d715e6890836846946d7253809c654e51705c57586850425153776c517459576a786072597e96181a53617c5981847d261414197969574db7")
assert ecras.trebs_abertas(quadro(CARROCA, 259, 80)) == [False, False]


def fingir(**leituras):
    """O que `Momentos` le do ecra: nada, menos o que se der aqui."""
    nada = dict(contas=lambda e: [None, None], baixas=lambda e: [None, None], mangoneis=lambda e: [False, False], trebs_abertas=lambda e: [False, False],
                parados=lambda e: [None, None], recursos=lambda e: [(None, None, None)] * 2, madeiras=lambda e: [None, None])
    momentos.ecras = SimpleNamespace(**{**nada, **leituras})


def partida(quase=None):
    m = Momentos(quase)
    m.castelos.ver = lambda *a: 0
    m.avisos.ver = lambda e: (False, False)
    return m


# --- a tabela de baixas, em baixo a direita
def tabela_kd(*jogadores):
    """`jogadores`: (matou, mortes, aldeoes que matou, aldeoes mortos, valor), da esquerda e da direita."""
    img = Image.new("RGB", (2560, 1440), (30, 30, 30))
    for y, (matou, mortes, eco, aldeoes, valor) in zip((1326, 1387), jogadores):
        for x1, dy, v, apagado in ((1886, 0, matou, 0), (1886, 27, mortes, 1), (1996, 0, eco, 0), (1996, 27, aldeoes, 1), (2230, 0, valor, 0)):
            for n, c in enumerate(reversed(str(v))):
                tom = Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((9, 17))
                img.paste(tom.point([int(v / 1.45) for v in range(256)]) if apagado else tom, (x1 - 10 - 11 * n, y + dy))
    return img


assert ecras.baixas(tabela_kd((157, 129, 3, 42, 1725), (129, 157, 42, 3, 980))) == [(129, 157, 42, 3, 1725), (157, 129, 3, 42, 980)]
assert ecras.baixas(tabela_kd((157, 129, 3, 42, 1725), (129, 157, 42, 3, 980)).resize((1920, 1080), Image.LANCZOS)) == [(129, 157, 42, 3, 1725), (157, 129, 3, 42, 980)]
assert ecras.baixas(tabela_kd((0, 1, 0, 1, 80), (0, 0, 0, 0, 80))) == [(1, 0, 1, 0, 80), (0, 0, 0, 0, 80)]
assert ecras.baixas(tabela_kd((3, 2, 0, 9, 80), (0, 0, 0, 0, 80)))[0] is None  # mais aldeoes mortos do que mortes
assert ecras.baixas(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [None, None]


# --- mortes ao longo do jogo
def jogar(leituras, mangoneis=(False, False), passo=4, inicio=1000, exercito=False):
    """`leituras`: [(esquerda, direita)], cada um (tropas mortas, aldeoes mortos, valor) ou None. Mata sempre o outro."""
    m, achados = partida(), []
    for n, par in enumerate(leituras):
        lidas = []
        for eu, ele in (par, par[::-1]):
            lidas.append(eu and Baixas(eu[0] + eu[1], ele[0] + ele[1] - (len(ele) > 3) if ele else 0, eu[1], ele[1] - (len(ele) > 3) if ele else 0, eu[2]))
        fingir(baixas=lambda e: lidas, mangoneis=lambda e: list(mangoneis))
        achados += [(n, a) for a in m.ver(None, None, {}, {1, 2}, inicio + passo * n, 2 * n)]
    return [a for a in achados if (a[1] == "exercito_perdido") is exercito], m.perdidas


dele = (6, 3, 1700)
tiro = [((5, 0, 2900), dele), ((11, 0, 2700), dele), ((11, 0, 2700), dele)]
assert jogar(tiro, (False, True)) == ([(1, MANGONEL)], 6)
assert jogar(tiro) == jogar(tiro, (True, False)) == ([(1, PERDAS)], 0)          # sem mangoneis do outro lado
assert jogar(tiro, (False, True), passo=19) == ([], 0)                          # o CaptureAge a acelerar
assert jogar([tiro[0], ((11, 0, 2700), (9, 3, 1500))], (False, True))[0] == [(1, LUTA)]  # morreram dos dois lados
elefantes = [((5, 0, 2940), dele), ((8, 0, 2340), dele), ((11, 1, 1740), dele)]  # o jogo do Red Phosphorus na live de 29/12
assert jogar(elefantes, (False, True)) == ([(1, MANGONEL), (2, MANGONEL)], 3)
assert jogar([elefantes[0], ((5, 0, None), dele), elefantes[1]], (False, True)) == ([(2, MANGONEL)], 3)
assert jogar([elefantes[0], ((8, 0, 2700), dele)], (False, True))[0] == [(1, LUTA)]       # tres unidades baratas
assert jogar([elefantes[0], ((6, 0, 2340), dele)], (False, True))[0] == []
assert jogar([((5, 0, 2900), dele), ((10, 0, 2700), dele)])[0] == []            # "mais de 5": cinco nao chegam
assert jogar([((5, 0, 2900), dele), ((5, 9, 2900), dele)])[0] == []             # so aldeoes
assert jogar([((5, 0, 2900), dele), ((95, 0, 2700), dele)])[0] == []            # um algarismo mal lido
assert jogar([((5, 0, 2900), dele), (None, dele), ((11, 0, 2700), dele)])[0] == [(2, PERDAS)]

SEIS, CINCO = tiro[:2], [((5, 0, 2900), dele), ((10, 0, 2700), dele)]
assert jogar(SEIS, exercito=True)[0] == jogar(CINCO, exercito=True)[0] == [(1, "exercito_perdido")]
assert jogar(SEIS, (False, True), exercito=True)[0] == []                       # um tiro de mangonel tem a sua frase
assert jogar([((5, 0, 2900), dele), ((9, 0, 2700), dele)], exercito=True)[0] == []
cedo, vivo, morto = dict(inicio=300), (0, 0, 80), (0, 1, 80, "javali")
assert jogar([(vivo, vivo), (morto, vivo), (morto, vivo), (morto, vivo)], **cedo)[0] == [(2, JAVALI)]
assert jogar([(vivo, vivo), (morto, vivo), (vivo, vivo)], **cedo)[0] == []       # um algarismo mal lido
assert jogar([(vivo, vivo)] + [((0, 1, 80), vivo)] * 3, **cedo)[0] == []         # matou-o o adversario
assert jogar([(morto, vivo)] * 3, **cedo)[0] == []                               # quem abre o jogo a meio
assert jogar([(vivo, vivo)] + [(morto, vivo)] * 3)[0] == []                      # ja nao e inicio do jogo


# --- avisos escritos do CaptureAge
def avisos_escritos(*linhas):
    """`linhas`: "castelo", "outro" ou "conversao", no tamanho em que os moldes foram tirados."""
    img = Image.new("RGB", (1920, 1080), (60, 90, 50))
    for n, tipo in enumerate(linhas):
        y = 542 + 28 * n
        img.paste((34, 34, 34), (48, y, 71, y + 23))
        img.paste(Image.frombytes("L", (18, 18), avisos._CAJADO if tipo == "conversao" else avisos._ESPADAS), (50, y + 2))
        if tipo == "castelo":
            for x, dy, v in avisos._PONTOS:
                img.putpixel((150 + x, y + 1 + dy), (v, v, v))
    return img


assert avisos.ler(avisos_escritos()) == (0, 0)
assert avisos.ler(avisos_escritos("castelo", "conversao", "outro", "castelo")) == (2, 1)
assert avisos.ler(avisos_escritos("castelo", "conversao").resize((2560, 1440), Image.BICUBIC)) == (1, 1)
assert avisos.ler(Image.new("RGB", (2560, 1440), (230, 220, 210))) == (0, 0)
a = avisos.Avisos()
visto = [a.ver(avisos_escritos(*linhas)) for linhas in ((), ("castelo",), ("outro", "castelo"), ("castelo", "castelo"), ("conversao",), (), ("conversao",))]
assert visto == [(False, False), (True, False), (False, False), (True, False), (False, True), (False, False), (False, True)], visto


# --- edificios destruidos no minimapa
def cair(brancos=1., depois=None, lado=(5, 4), faltam=9, antes=30):
    """Um edificio que esteve la `antes` leituras, piscou e deixou de se ver. Devolve em que leituras caiu."""
    e, sitio, quedas = edificios.Edificios(), [(100 + x, 50 + y) for x in range(lado[0]) for y in range(lado[1])], []
    for n in range(antes + faltam):
        px = dict.fromkeys(sitio, 1) if n < antes else dict.fromkeys(sitio, depois) if depois else {}
        if e.ver(px, sitio[:round(brancos * len(sitio))] if n == antes - 1 else (), 2 * n):
            quedas.append(n - antes)
    return quedas


assert cair() == [2]                          # tres leituras sem ele
assert cair(brancos=.5) == cair(brancos=0) == []  # tropas que se foram embora
assert cair(faltam=2) == cair(antes=9) == []
assert cair(depois=2) == cair(depois=minimapa.DESCONHECIDO) == []  # tapado por tropas do outro, ou a piscar
assert cair(lado=(3, 3)) == cair(lado=(20, 2)) == []  # uma casa, uma parede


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


def em_breve(leituras, inicio=700, passo=4, quase=None):
    """`leituras`: [(esquerda, direita)], cada um (comida, ouro, idade)."""
    m, achados = partida(quase), []
    fingir(recursos=lambda e: list(e))
    for n, par in enumerate(leituras):
        achados += [(n, a) for a in m.ver(par, None, {}, {1, 2}, inicio + passo * n, 2 * n)]
    return achados


pobre = (100, 100, 2)
sobe = [(n, 160, 2) for n in (600, 660, 720, 780, 20, 90, 700, 750)]
assert em_breve([(s, pobre) for s in sobe]) == em_breve([(pobre, s) for s in sobe]) == [(2, CASTLE)]  # uma vez so
assert em_breve([(s, s) for s in sobe]) == [(2, CASTLE)]                       # e so para o primeiro
assert em_breve([((700, 150, 2), pobre)] * 5) == em_breve([((900, 100, 2), pobre)] * 5) == []  # mais de 700 e de 150
assert em_breve([(pobre, pobre), ((720, 160, 2), pobre), (pobre, pobre)]) == []  # um algarismo mal lido
assert em_breve([(s, (50, 50, 3)) for s in sobe]) == em_breve([(pobre, pobre)] + [(s, (50, 50, 3)) for s in sobe[2:4]]) == []                        # o outro ja la esta
assert em_breve([((c, o, None), pobre) for c, o, _ in sobe]) == em_breve([((c, o, 1.5), pobre) for c, o, _ in sobe]) == []  # so em Feudal se clica Castle
assert em_breve([(s, (50, 50, 2.5)) for s in sobe]) == []                      # o outro ja clicou
rico = [(n, 720, 3) for n in (820, 880, 940, 1000)]
assert em_breve([(r, pobre) for r in rico], inicio=1800) == [(2, IMPERIAL)]
assert em_breve([(r, (50, 50, 4)) for r in rico], inicio=1800) == []
assert em_breve([((950, 720, 2), (50, 50, 3))] * 4, inicio=1800) == []         # ainda esta em Feudal
assert em_breve([((None, 160, 2), pobre) if n == 1 else (s, pobre) for n, s in enumerate(sobe)]) == [(2, CASTLE)]
assert em_breve([(s, pobre) for s in sobe], quase={CASTLE: dict(comida=770, ouro=150)}) == [(3, CASTLE)]
# mais de 1000 de ouro, em duas leituras seguidas, uma vez por jogador e em qualquer idade
OURO = [(100, n, None) for n in (900, 1000, 1001, 1040, 300, 1500, 1500)]
nada = (None, None, 3)
assert em_breve([(o, nada) for o in OURO]) == em_breve([(nada, o) for o in OURO]) == [(3, "muito_ouro")]
assert em_breve([(o, o) for o in OURO]) == [(3, "muito_ouro")] * 2
assert em_breve([((None, 1200, 3), nada)] * 3) == [(1, "muito_ouro")]
assert em_breve([((100, n, 3), nada) for n in (200, 9000, 210, 220)]) == []    # um algarismo mal lido
assert em_breve([((n, 0, None), nada) for n in (1400, 1501, 1500, 1600, 1700)]) == [(4, "muita_comida")]


def pela_hora(inicio, idades=(2, 2), tropas=(20, 20), leituras=40, passo=4, madeiras=(0, 0)):
    m, achados = partida(), []
    fingir(recursos=lambda e: [(0, 0, i) for i in idades], contas=lambda e: [t if t is None else (t, 30) for t in tropas], madeiras=lambda e: list(madeiras))
    for n in range(leituras):
        achados += [(inicio + passo * n, a) for a in m.ver(None, None, {}, {1, 2}, inicio + passo * n, 2 * n)]
    return achados


assert pela_hora(700, (1, 1.5)) == [(784, "feudal_tarde")]
assert pela_hora(700, (1, 2)) == pela_hora(700, (1, None)) == pela_hora(900, (1, 1)) == []  # um ja la esta; nao se leu; ja passou a hora
assert pela_hora(1100, tropas=(9, 40)) == [(1204, "poucas_tropas")]
assert pela_hora(1100, tropas=(10, 40)) == pela_hora(1100, tropas=(9, None)) == pela_hora(1300, tropas=(2, 2)) == []
assert pela_hora(3500) == [(3604, "jogo_longo")] and pela_hora(3700) == pela_hora(2000) == []
assert pela_hora(2000, madeiras=(1001, 1000)) == [(2004, "muita_madeira")]
fingir()
topo_ = cima((45, 393, 3), (34, 445, 3))
for x0, texto in ((306, "1204"), (1851, "87")):
    for n, c in enumerate(texto):
        topo_.paste(Image.frombytes("L", (8, 12), ecras._TONS[c]).resize((11, 19)), (x0 + 4 + 13 * n, 5))
assert ecras.madeiras(topo_) == [1204, 87] and ecras.madeiras(Image.new("RGB", (2560, 1440), (200, 180, 90))) == [None, None]
# o aviso e para antes do clique
assert em_breve([((650, 160, 2), pobre), ((20, 10, 2.5), pobre), ((650, 100, 2.5), pobre), ((720, 160, 2.5), pobre)]) == []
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
    m, achados = partida(), []
    for t in range(inicio, ate, passo):
        fingir(parados=lambda e: [5, tempo(t)], recursos=lambda e: [(100, 100, 2), (None, 100, idade(t))])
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
    m = partida()
    return [a for n in range(vezes) for a in m.ver(None, None, px, {1, 2}, inicio + 6 * n, n, piscos) if a == PRIMEIRO]


fingir()
m = partida()
assert not m.a_cacar                                                         # sem relogio nao se sabe
for relogio, caca in ((300, True), (880, True), (900, False)):
    m.ver(None, None, {}, {1, 2}, relogio, relogio)
    assert m.a_cacar is caca
dele, meu = {(150, 74): 1, (151, 74): 1}, {(156, 76): 2, (156, 77): 2}
assert primeiro(dele | meu) == [PRIMEIRO]                                    # uma vez so
assert primeiro(dele) == primeiro(dele | {(190, 76): 2, (190, 77): 2}) == []  # a cacar
momentos.ecras.contas = lambda e: [(1, 12), (2, 11)]
assert primeiro(dele | meu) == []                                            # so ha batedores
momentos.ecras.contas = lambda e: [(1, 12), (4, 13)]
assert primeiro(dele | meu) == [PRIMEIRO]
momentos.ecras.contas = lambda e: [None, None]
assert primeiro(dele | meu, piscos=()) == primeiro(dele | meu, inicio=900) == []

fingir(recursos=lambda e: list(e))
m = partida()
vistas = []
for n, idade in enumerate((2, 3, 2, 3, None, 3, 3, None, 2)):  # so conta a segunda leitura seguida, e nao volta atras
    m.ver([(9, 9, idade), (9, 9, 2)], None, {}, {1, 2}, 900 + n, n)
    vistas.append(m.idade)
assert vistas == [0, 0, 0, 0, 0, 0, 3, 3, 3], vistas
fingir()

# sem relogio, ou com ele parado, nao conclui nada
m = partida()
m.castelos.ver = lambda *a: 1
assert m.ver(None, None, {}, {1, 2}, None, 0) == [] and m.lidas == [None, None]
assert m.ver(None, None, {}, {1, 2}, 900, 0) == [CASTELO] and m.ver(None, None, {}, {1, 2}, 900, 2) == []


m = partida()
m.avisos.ver, m.edificios.ver = lambda e: (True, True), lambda *a: True
assert m.ver(None, None, {}, {1, 2}, 900, 0) == [ATACADO, CONVERSAO, EDIFICIO]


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
m = partida()
ditos = [m.ver(None, None, {}, {1, 2}, r, n * 2) for n, r in enumerate(andar + [1320] * 6)]
assert ditos[-2:] == [["pausa"], []] and "pausa" not in m.tarde, ditos
m.ver(None, None, {}, {1, 2}, 1326, 99)
assert "pausa" in m.tarde                                            # ja recomecou: o cao cala-se
print("ok")

# as trebs dizem-se quando abrem, nao enquanto estao abertas; as do outro jogador tambem contam
abertas, m = [[False, False], [True, False], [True, False], [True, True], [False, False], [True, False]], partida()
vistos = []
for n, a in enumerate(abertas):
    fingir(trebs_abertas=lambda e: a)
    vistos.append(momentos.TREBS in m.ver(None, None, {}, {1, 2}, 2000 + 4 * n, 2 * n))
assert vistos == [False, True, False, True, False, True], vistos
print("ok")
