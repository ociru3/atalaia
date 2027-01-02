"""Reconhece em que ecra esta o Age of Empires II, pelos botoes vermelhos (posicoes em fraccoes do ecra)."""

from typing import NamedTuple, Optional

from PIL import Image, ImageChops, ImageFilter

import minimapa

# ecra: (pontos que tem de ser vermelhos, pontos que nao podem ser, o que fazer para sair)
CONFIRMAR = "confirmar saida"
MENU_JOGO = "menu da partida"
ESTATISTICAS = "estatisticas"
FIM = "fim da partida"
LOBBY = "sala de espera"
AVISO = "aviso de erro"
MENU = "menu principal"
OUTRO = "outro"

_VERMELHOS = [
    (CONFIRMAR, [(.352, .541), (.480, .541), (.508, .541), (.637, .541)]),
    (ESTATISTICAS, [(.151, .8584), (.268, .8584), (.7235, .8584), (.841, .8584)]),
    (FIM, [(.3255, .667), (.472, .667), (.527, .667), (.674, .667)]),
    (LOBBY, [(.151, .8584), (.268, .8584)]),
    (MENU, [(.0995, .37), (.0995, .4261), (.0995, .8278), (.0995, .8828), (.0995, .9389), (.284, .37), (.284, .9389)]),
]
# Onde clicar em cada ecra; None: carregar em F10 para abrir o menu da partida, que se le em `sair`.
SAIR = {CONFIRMAR: (.416, .541), FIM: (.601, .667), ESTATISTICAS: (.2095, .8584), LOBBY: (.2095, .8584), OUTRO: None}


def _vermelho(img, fx, fy):
    """Um botao: a maioria dos pixeis a volta do ponto e vermelho escuro."""
    x, y = int(fx * img.width), int(fy * img.height)
    votos = 0
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2):
            r, g, b = img.getpixel((min(max(x + dx, 0), img.width - 1), min(max(y + dy, 0), img.height - 1)))
            votos += r > 60 and r > 2.5 * max(g, b)
    return votos >= 5


def _botoes_do_menu(img):
    """Alturas dos botoes vermelhos do menu da partida, de cima para baixo."""
    alturas, inicio = [], None
    for i in range(320, 721):
        y = i / 1000
        if _vermelho(img, .4425, y) and _vermelho(img, .5578, y):
            inicio = y if inicio is None else inicio
        elif inicio is not None:
            if y - inicio >= .015:
                alturas.append((inicio + y) / 2)
            inicio = None
    return alturas


def _botao_do_aviso(img):
    """Centro do OK de um aviso do jogo ("Unable to find match. Invalid match ID."), ou None.

    Um aviso e um unico botao vermelho largo, com preto a toda a volta. Procura-o em vez de contar com
    um sitio certo, porque a altura do quadro depende do texto.
    """
    def preto(fx, fy):
        return max(img.getpixel((int(fx * img.width), int(fy * img.height)))) < 45

    linhas, outras = [], 0
    for i in range(80, 161):  # de 0.4 a 0.8 da altura
        y = i / 200
        vermelhos = [x / 100 for x in range(20, 81) if _vermelho(img, x / 100, y)]
        # As letras douradas do OK cortam o vermelho a meio
        if vermelhos and .11 <= vermelhos[-1] - vermelhos[0] <= .18 and len(vermelhos) >= 9:
            linhas.append((y, vermelhos[0], vermelhos[-1]))
        elif vermelhos:
            outras += 1  # a beira do botao da uma ou duas; mais do que isso nao e um aviso
    if not linhas or outras > 4 or not .02 <= linhas[-1][0] - linhas[0][0] <= .06:
        return None
    x0, x1 = min(l[1] for l in linhas), max(l[2] for l in linhas)
    y0, y1 = linhas[0][0], linhas[-1][0]
    volta = [(x0 + (x1 - x0) * n / 4, y) for n in range(5) for y in (y0 - .02, y1 + .02)]
    volta += [(x, (y0 + y1) / 2) for x in (x0 - .03, x1 + .03)]
    return ((x0 + x1) / 2, (y0 + y1) / 2) if all(preto(*p) for p in volta) else None


def sair(img, ecra):
    """Onde clicar para sair deste ecra, ou None para abrir o menu da partida (F10).

    O menu da partida muda de altura quando tem "Invitations". "Quit Current Game" e sempre
    o quinto a contar do fim: Quit, Statistics, Save, Options, Cancel.
    """
    if ecra == MENU_JOGO:
        return .5, _botoes_do_menu(img.convert("RGB"))[-5]
    if ecra == AVISO:
        return _botao_do_aviso(img.convert("RGB"))
    return SAIR[ecra]


def _dourado(cor):
    r, g, b = cor
    return r > 170 and 120 < g < r and b < 0.65 * r


def _fundo_do_quadro(cor):
    """O cinzento liso dos quadros do CaptureAge: (26, 26, 26)."""
    return 12 <= min(cor) and max(cor) <= 45 and max(cor) - min(cor) <= 6


def vitoria(img):
    """O CaptureAge mostra o quadro "Game over", que tem em baixo tres botoes. Devolve a altura deles, ou None.

    O primeiro e "Save recording", dourado, ou "Saved to Vault", cinzento as riscas, quando o CaptureAge ja guardou a
    gravacao sozinho. Os outros sao sempre "Watch More" e "Statistics", num cinzento pouco mais claro do que o quadro.
    A altura varia com o que o quadro mostra. As cores nao chegam: a areia e as sombras do mapa tambem as tem. Por isso
    exige o fundo liso do quadro a esquerda, entre os botoes, a direita e por cima.
    """
    w, h = img.size
    ponto = lambda x, y: img.getpixel((min(max(int(x), 0), w - 1), min(max(int(y), 0), h - 1)))[:3]
    fundo = lambda x, y: _fundo_do_quadro(ponto(x * w, y)) and max(ponto(x * w, y)) <= 32
    faixa = lambda y: sum(fundo(.350 + .01 * n, y) for n in range(30)) >= 27
    for y in range(int(.45 * h), int(.9 * h), max(1, h // 540)):
        if (sum(fundo(x, y) for x in (.350, .360, .370, .380, .390)) >= 4 and (_dourado_inteiro(ponto, w, y) or _cinzentos(ponto, fundo, w, y))
                and any(faixa(y - acima * h) for acima in (.008, .012, .016, .02, .025, .03))):
            return y / h + .016  # o meio dos botoes: y e a beira de cima
    return None


def _dourado_inteiro(ponto, w, y):
    """A beira de cima do "Save recording": uma risca dourada com a largura certa."""
    if not _dourado(ponto(.41 * w, y)):
        return False
    largura = 0
    for passo in (-1, 1):
        x = falhas = 0
        while falhas < 3 and x < .1 * w:
            x += 1
            falhas = 0 if _dourado(ponto(.41 * w + passo * x, y)) else falhas + 1
        largura += x - falhas
    return .066 * w < largura < .080 * w and all(_dourado(ponto(.41 * w, y + d)) for d in (1, 2))


def _cinzentos(ponto, fundo, w, y):
    """As beiras de cima do "Watch More" e do "Statistics", com o quadro entre elas e a direita."""
    for a, b in ((.487, .537), (.555, .592)):
        cores = [ponto((a + (b - a) * n / 9) * w, y) for n in range(10)]
        tons = [v for c in cores for v in c]
        if min(tons) < 33 or max(tons) > 90 or max(tons) - min(tons) > 9:  # com o rato em cima o botao fica mais claro
            return False
    return any(fundo(.541 + .001 * n, y) for n in range(11)) and all(fundo(x, y) for x in (.606, .612, .618))


VELOCIDADE_2X = (.4515, .986)  # primeira seta a direita do botao de tocar, no CaptureAge


BOTAO_TIMELINE = (.610, .928)  # liga e desliga a barra; a posicao e a de quando ela esta ligada


def timeline(img):
    """A barra de timeline do CaptureAge esta ligada, ao fundo da janela.

    Empurra os controlos para cima: onde costuma estar o 2X fica a barra, e um clique ai volta atras no jogo.
    Reconhece-se pela faixa preta lisa entre os controlos e a barra, que atravessa o minimapa. A pagina inicial
    do CaptureAge tambem e preta ai, mas nao tem os controlos por cima da faixa.
    """
    w, h = img.size
    faixa, controlos = ([img.getpixel((int((.385 + .005 * n) * w), int(y * h)))[:3] for y in ys for n in range(46)] for ys in ((.9765, .979), (.97,)))
    return all(max(p) <= 26 and max(p) - min(p) <= 6 for p in faixa) and sum(max(p) > 32 for p in controlos) >= 23


# Algarismos do relogio do jogo, em 8 x 12, tirados de ecras reais do CaptureAge
_ALGARISMOS = {n: int(h, 16) for n, h in zip("0123456789", (
    "187e77e3e3e3e3e3e3637f3e", "073fffe7030f0f0f0f0f0f07", "1cfe470303070e1c3830ffff", "1c7e4703031e3e030303fffe",
    "060e1e1e362666c6ffff0606", "7fffe0e0e0fe7f030303fffe", "0f3f306060eeffe3e3637f3e", "ffff0307070e0e1c1c383870",
    "1c7f6363773e7e63e3e17f3e", "187e77e3e3e37f1103073e7c"))}


def relogio(img, area=(.465, .108, .535, .14)):
    """Segundos no relogio do jogo ("10:45"), ou None se nao se conseguiu ler."""
    w, h = img.size
    if w < 2560:
        return _relogio_ampliado(img, area)
    parte = img.crop((int(area[0] * w), int(area[1] * h), int(area[2] * w), int(area[3] * h))).convert("RGB")
    if parte.size != (179, 46):
        parte = parte.resize((179, 46))
    # O contorno preto das letras separa-as do terreno: neve ou edificios claros so contam nas linhas do texto.
    return _ler_relogio(parte, 200, 22)


def _relogio_ampliado(img, area):
    """O relogio de um ecra de 1920x1080: ampliadas, as letras perdem brilho, e o limite certo depende do terreno."""
    x0, y0 = int(area[0] * 2560), int(area[1] * 1440)
    parte = _ampliar(img, x0, y0, x0 + 179, y0 + 46, Image.BILINEAR).filter(ImageFilter.UnsharpMask(1, 80, 0))
    r, g, b = parte.split()
    tons = ImageChops.darker(ImageChops.darker(r, g), b)
    for limite in (150, 130, 170, 110, 190):
        lido = _ler_relogio(parte, limite, 40, tons)
        if lido is not None:
            return lido
    return None


def _ler_relogio(parte, claro, cinzento, tons=None):
    p = parte.load()
    aceso = [[min(p[x, y]) > claro and max(p[x, y]) - min(p[x, y]) < cinzento and 14 <= y <= (33 if tons else 32) for x in range(179)] for y in range(46)]
    lido = _hora(aceso, 40, 140, tons)
    return _hora(aceso, 59, 119, tons) if lido is None else lido  # sem o que esteja ao lado de "10:45"


def _hora(aceso, inicio, fim, tons=None):
    """`tons`: a mesma imagem em tons de cinzento, para ler um ecra pequeno, onde o preto e branco nao chega."""
    texto, meio = "", 0
    for a, b in _faixas([x for x in range(inicio, fim) if sum(linha[x] for linha in aceso) >= 2], 1):
        ys = [y for y in range(46) if any(aceso[y][a:b + 1])]
        c, d = ys[0], ys[-1]
        if not (12 <= c <= 21 and 29 <= d <= 34):
            continue  # nao e texto do relogio: neve ou edificios claros
        if b - a <= 4:
            texto, meio = texto + ":", meio or a
            continue
        if tons:
            # Num ecra pequeno a beira das letras e incerta: tenta com mais um pixel de cada lado
            volta = [(a - e, c + f, b + 1 + g, d + 1 + h) for e in (0, 1) for f in (0, 1) for g in (0, 1) for h in (0, 1)]
            lido = min(filter(None, (_tom_a_tom(tons.crop(v).resize((8, 12), Image.BOX).tobytes(), True) for v in volta)), default=None)
            if not lido:
                return None
            texto += lido[1]
            continue
        largura, altura, bits = b - a + 1, d - c + 1, 0
        for j in range(12):
            for i in range(8):
                xs = range(a + i * largura // 8, max(a + i * largura // 8 + 1, a + (i + 1) * largura // 8))
                linhas = range(c + j * altura // 12, max(c + j * altura // 12 + 1, c + (j + 1) * altura // 12))
                bits = bits * 2 + (2 * sum(aceso[y][x] for y in linhas for x in xs) >= len(xs) * len(linhas))
        erro, algarismo = min((bin(bits ^ certo).count("1"), n) for n, certo in _ALGARISMOS.items())
        if erro > 14:
            return None
        texto += algarismo
    partes = texto.split(":")
    if len(partes) not in (2, 3) or not partes[0] or any(len(x) != 2 or x > "59" for x in partes[1:]):
        return None
    # O texto esta centrado: os dois pontos ficam mais a direita com dois algarismos de minutos.
    if len(partes) == 2 and not (79 <= meio <= 85 if len(partes[0]) == 1 else 86 <= meio <= 92):
        return None  # perdeu-se um algarismo
    total = 0
    for x in partes:
        total = total * 60 + int(x)
    return total


def avanco_rapido(img):
    """O CaptureAge esta a acelerar para apanhar o directo ("9.5X").

    O texto da velocidade tem dois caracteres em "1X" e "2X" e quatro em "9.5X": basta ver se
    ha letras claras onde so o texto comprido chega.
    """
    img = img.convert("L")
    w, h = img.size
    acesas = 0
    for x in range(int(.4150 * w), int(.4185 * w)):
        acesas += sum(img.getpixel((x, y)) > 190 for y in range(int(.982 * h), int(.9945 * h))) >= 3
    return acesas >= .0012 * w


# Os mesmos algarismos com os tons de cinzento, em 8 x 12: os numeros pequenos do topo do CaptureAge nao aguentam preto e branco
_TONS = {n: bytes(17 * int(c, 16) for c in h) for n, h in zip("0123456789", (
    "27cddc724cddddd88dc52cdccdb119ddcda119dddd9118dddd9118ddcda019ddbda11adc9dc55cda4dddddc837cddb72",
    "5249addd18ddddddbddcbdddcda44cdd57245cdd76255ddd87256ddd87266ddd87256ddd87256ddd77256ddd87366ddd",
    "49dddb52ddddddd66a426dda55422cdb77514dd97721bdc4734cdc3243cdd73519dda2676dc93345dddddddddddddddd",
    "6bdddc62cdddddd857325ddb67522cdb64238dc548dddb3147bcddd665313cdc77641bdc84224cdcddddddd7adddda52",
    "8639dd92853cdd91739ddd9154ccdd9138d9cd912cd6cd91bd73cd91dd88ddb7dddddddd7778ddb76653cd917874cd92",
    "4dddddd75dddddd76dc534547dc325778dc876339dddddb422016ddc77631bdd77641bdd85235cdccdddddc79cdddb52",
    "538bddd919ddddd93cda52449db12567bd847753cdadddd9cdd60bddcda018ddbda118dd9dc51bdd4cddddda27cddc73",
    "cdddddddcddddddd54432bdb77624dd877419dc37724cd81751bdc23746dda1562bdd73754ddd45737ddc3673add8378",
    "28cddc847ddccddbadb20addadc20bdc3cdc9dc615dddc215ddbadd9bda21addcd7117ddcda119dd9ddddddc29dddc84",
    "27cddb527dddddd7bdb33cdbcd9009dddd9019ddcdc43cdd5ddddbdd357759dd66531bdc44248dd75ddddd914dddc724"))}


def _tom_a_tom(visto, ampliado=False):
    """(erro, algarismo) do que mais se parece com `visto` (8 x 12 tons), ou None se ha duvida.

    Num ecra de 1920x1080 as letras sao desenhadas com menos pixeis e mais cinzento: conta a forma, e nao o brilho.
    """
    if ampliado:
        (erro, n), (outro, _) = sorted((1 - _parecidos(visto, certo), n) for n, certo in _TONS.items())[:2]
        return (erro, n) if erro <= .4 and outro - erro >= .06 else None
    (erro, n), (outro, _) = sorted((sum(abs(i - j) for i, j in zip(visto, certo)) / 96, n) for n, certo in _TONS.items())[:2]
    return (erro, n) if erro <= 52 and outro - erro >= 8 else None


def _algarismos(parte, a, b, ampliado=False):
    """(erro, texto) do que esta entre as colunas `a` e `b`; dois algarismos encostados separam-se onde ambos se leem melhor."""
    if b - a > 40:
        return None  # e terreno claro, nao um numero
    if b - a > 12:
        cortes = [(_algarismos(parte, a, x - 1, ampliado), _algarismos(parte, x, b, ampliado)) for x in range(a + 6, min(a + 13, b - 4))]
        return min(((max(um[0], resto[0]), um[1] + resto[1]) for um, resto in cortes if um and resto), default=None)
    p, h = parte.load(), parte.height
    ys = [y for y in range(h) if max(p[x, y] for x in range(a, b + 1)) > 125]
    if not ys or not 15 <= ys[-1] - ys[0] + 1 <= 19 or not 6 <= b - a + 1 <= 12:
        return None
    return _tom_a_tom(parte.crop((a, ys[0], b + 1, ys[-1] + 1)).resize((8, 12), Image.BOX).tobytes(), ampliado)


def _ampliar(img, x0, y0, x1, y1, filtro=Image.LANCZOS):
    """Um rectangulo de um ecra mais pequeno, com o tamanho que teria a 2560x1440. Corta em fraccoes de pixel, para nada fugir do sitio."""
    ex, ey = img.width / 2560, img.height / 1440
    img = img if img.mode in ("RGB", "L") else img.convert("RGB")
    return img.resize((x1 - x0, y1 - y0), filtro, box=(x0 * ex, y0 * ey, x1 * ex, y1 * ey))


def _cinzento(img, x0, y0, x1, y1):
    """Um rectangulo em tons de cinzento, do tamanho que tem numa janela de 2560x1440."""
    if img.width < 2560:
        return _ampliar(img, x0, y0, x1, y1).convert("L")
    ex, ey = img.width / 2560, img.height / 1440
    parte = img.crop((round(x0 * ex), round(y0 * ey), round(x1 * ex), round(y1 * ey))).convert("L")
    return parte if parte.size == (x1 - x0, y1 - y0) else parte.resize((x1 - x0, y1 - y0))


def _numero(img, x0, y0, x1, y1, milhares=False, apagado=False):
    """O numero claro sobre escuro num rectangulo (pixeis de uma janela de 2560x1440), ou None.

    `milhares`: aceita tambem "1234" e "2.7k", que e como o CaptureAge escreve os numeros grandes.
    `apagado`: escrito a cinzento, em vez de quase branco.
    """
    parte = _cinzento(img, x0, y0, x1, y1)
    if apagado:
        parte = parte.point([min(255, int(1.45 * v)) for v in range(256)])
    w, h = parte.size
    p, texto = parte.load(), ""
    colunas = _faixas([x for x in range(w) if max(p[x, y] for y in range(h)) > 125], 1)
    for a, b in colunas:
        if milhares and texto and b - a <= 5 and max(p[x, y] for x in range(a, b + 1) for y in range(h // 2)) <= 125:
            texto += "."
        elif "." in texto[:-1] and [a, b] == colunas[-1]:
            return round(float(texto) * 1000) if texto.count(".") == 1 else None  # o ultimo sinal e o "k"
        else:
            lido = _algarismos(parte, a, b, img.width < 2560)
            if not lido:
                return None
            texto += lido[1]
    return int(texto) if texto.isdigit() and len(texto) <= (4 if milhares else 3) else None


# Topo do CaptureAge, jogador da esquerda e da direita: populacao, tropas (espadas) e aldeoes (ferramentas)
_CONTAS = [((903, 96, 955, 119), (1097, 94, 1147, 119), (1097, 124, 1147, 149)),
           ((1603, 96, 1655, 119), (1408, 94, 1460, 119), (1408, 124, 1460, 149))]


def contas(img):
    """[(tropas, aldeoes)] do jogador da esquerda e do da direita; None em vez do par que nao se leu bem.

    A populacao e a soma dos dois: um algarismo mal lido nao bate certo e deita-se fora.
    """
    lidas = []
    for caixas in _CONTAS:
        populacao, tropas, aldeoes = (_numero(img, *c) for c in caixas)
        certo = None not in (populacao, tropas, aldeoes) and populacao == tropas + aldeoes
        lidas.append((tropas, aldeoes) if certo else None)
    return lidas


_ELO = [(880, 66, 960, 84), (1600, 66, 1680, 84)]  # os quadradinhos com o elo, na cor do jogador


def tropas(img, cores):
    """{cor: tropas no jogo todo} dos dois jogadores, ou None se nao se leu bem. `cores`: as dos dois, sem se saber de quem."""
    lidas = contas(img)
    lados = lados_de(img, cores)
    return None if not lados or None in lidas else {cor: lida[0] for cor, lida in zip(lados, lidas)}


def lados_de(img, cores):
    """(cor do jogador da esquerda, cor do da direita), ou None se nao se sabem as duas."""
    if len(cores or ()) != 2 or None in cores:
        return None
    lados = []
    ex, ey = img.width / 2560, img.height / 1440
    for x0, y0, x1, y1 in _ELO:
        dados = img.crop((round(x0 * ex), round(y0 * ey), round(x1 * ex), round(y1 * ey))).convert("RGB").tobytes()
        px = sorted((dados[k:k + 3] for k in range(0, len(dados), 3)), key=lambda p: max(p) - min(p))
        px = px[len(px) // 2:]  # os outros sao os algarismos, brancos
        lados.append([sum(p[c] for p in px) / len(px) for c in range(3)])
    a, b = cores
    direito = minimapa.longe_da_cor(lados[0], a) + minimapa.longe_da_cor(lados[1], b)
    trocado = minimapa.longe_da_cor(lados[0], b) + minimapa.longe_da_cor(lados[1], a)
    if direito > trocado:
        a, b = b, a
    return a, b


# Fila de cima, por jogador: comida, ouro e o brasao com a idade em numeracao romana
_RECURSOS = [((432, 1, 500, 28), (558, 1, 626, 28), 787), ((1977, 1, 2045, 28), (2103, 1, 2171, 28), 1739)]


# Os numerais do brasao, em 18 x 8 tons de cinzento, tirados de partidas reais. O da Imperial muda de desenho quando la se chega
_IDADES = {
    1: bytes.fromhex("1f1e6069736a44374a493b3529284928191d134366737751437c9d6555583f2b204e132216744f714b343949f28b49443e3a35482321206b533628343f6bf1876f4524453c2d351f24321e4253385361ee985d402c38401c3a1c20561c3b3055486ce9a24e3728373f1d3d1f13631224382c6158e9964134493b2a32341e15564549473e4a3edf7a3142254819501c1d"),
    2: bytes.fromhex("203f583d483edc624f3d93b3463f1d232220212d7331565fda65533994b54a4a171a202221215d343044de5e503a91af1835272221211f253b4a4353df57514394b1192f2d22221e241f23632b40df5f474194a51b2d2c1f212020211d4c2f43de5d434a97b2243026211f222020212c6f6573724e6064655a3e1f1f1f202020201e4f294327342a2b17232a201e1f20"),
    3: bytes.fromhex("30241928547e5f5e80744d58827e88844d353027181e39e1623abf923836e576717c4a383126191d36e3633cbf8e2f3de274526b4e3a31271a1c33e3603ac392414fe57c62724835362d191c34e35c28be914340e87f5a4738343c2c181a34e55b24bc993c41e58c592a2d303c341c1a30e15f20bb923e4ae5682a272b2c265e19244ee76e39c59b4a6be474362e2d26"),
    4: bytes.fromhex("271916283789ab9ca9977769ab8c5f22211e1f18131a1f3fae36aa661f1bb451552024211f1718130e45ad4e7c832b5692364d2e201f1d151e1e224da5455ca44b9a642b2c381f1d1f212c262e44943528a47abc413c4b39252221070e1619438e1c0d86a797546654483f1e201720211f439e210a5bc87d65524f473d1f1f2724252c6d8c5d4669a084717661573922"),
}

_IMPERIAL = bytes.fromhex("2228323038354135253331303a41391b101b1f1c111a31353524171c1f110f25443c0617220f192f1f3239241d032d1e181959580219202528271b142f2226152b2102045d65231e1f203436210d16172900000002173f0f182023081c2e3b62686e65626257514b641a1e1e1e180c252e6acf65c3824025d876671f1e1f1d10130f0d50cd3da18e1d39b54d5f281d1d")


def _idade(img, x0):
    """A idade no brasao que comeca em `x0`: 1 (Dark) a 4 (Imperial); None se nao se percebe.

    Mal alguem clica a idade seguinte, o brasao passa a ser o dela, sem cor ate la chegar: 2.5 e estar em Feudal a caminho de Castle.
    """
    ex, ey = img.width / 2560, img.height / 1440
    parte = img.crop((round(x0 * ex), round(13 * ey), round((x0 + 36) * ex), round(29 * ey))).convert("RGB")
    r, g, b = parte.split()
    menor, maior = ImageChops.darker(ImageChops.darker(r, g), b), ImageChops.lighter(ImageChops.lighter(r, g), b)
    visto = menor.resize((18, 8), Image.BOX).tobytes()
    if _parecidos(visto, _IMPERIAL) > .8:
        return 4
    parecenca, idade = max((_parecidos(visto, molde), n) for n, molde in _IDADES.items())
    if parecenca < .8:
        return None
    cor = sum(ImageChops.subtract(maior, menor).tobytes()) / (parte.width * parte.height)
    return idade if cor > 12 else idade - .5


def _parecidos(a, b):
    """Correlacao entre duas imagens do mesmo tamanho: 1 e igual, 0 nada tem a ver."""
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    variacao = sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / variacao ** .5 if variacao else 0


def recursos(img):
    """[(comida, ouro, idade)] do jogador da esquerda e do da direita; None em cada numero que nao se leu."""
    return [(_numero(img, *comida, True), _numero(img, *ouro, True), _idade(img, x0)) for comida, ouro, x0 in _RECURSOS]


def madeiras(img):
    """A madeira do jogador da esquerda e a do da direita, 126 pixeis antes da comida; None onde nao se leu."""
    return [_numero(img, x0 - 126, y0, x1 - 126, y1, True) for (x0, y0, x1, y1), *_ in _RECURSOS]


def parados(img):
    """Segundos que o Town Center de cada jogador ja esteve parado: a coluna IDL TC da tabela em baixo. None se nao se leu."""
    return [_minutos(_cinzento(img, 2350, y, 2446, y + 26), img.width < 2560) for y in (1323, 1384)]  # a linha de cima e a do jogador da esquerda


class Baixas(NamedTuple):
    """O que a tabela em baixo diz de um jogador. Os totais incluem os aldeoes."""
    mortes: int
    matou: int
    aldeoes_mortos: int
    aldeoes_que_matou: int
    valor: Optional[int]  # quanto custou o exercito que tem


def baixas(img):
    """As colunas K/D, ECO K/D e VAL do jogador da esquerda e do da direita; None em vez das que nao se leram."""
    lidas = []
    for y in (1323, 1384):
        matou, eco = (_numero(img, x0, y, x1, y + 26) for x0, x1 in ((1812, 1888), (1925, 1998)))
        mortes, aldeoes = (_numero(img, x0, y + 27, x1, y + 51, apagado=True) for x0, x1 in ((1812, 1888), (1925, 1998)))
        certo = None not in (mortes, matou, aldeoes, eco) and mortes >= aldeoes
        lidas.append(Baixas(mortes, matou, aldeoes, eco, _numero(img, 2136, y, 2232, y + 26, True)) if certo else None)
    return lidas


def _minutos(parte, ampliado=False):
    """Os segundos de um texto como "1:19" ou "1:02:33", claro sobre escuro, ou None."""
    p, texto = parte.load(), ""
    for a, b in _faixas([x for x in range(parte.width) if max(p[x, y] for y in range(parte.height)) > 125], 1):
        lido = (0, ":") if b - a <= 4 else _algarismos(parte, a, b, ampliado)
        if not lido:
            return None
        texto += lido[1]
    partes = texto.split(":")
    if len(partes) not in (2, 3) or not partes[0] or any(len(x) != 2 or x > "59" for x in partes[1:]):
        return None
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(partes)))


# Desenhos nos quadrados das unidades, em 9 x 9 tons de cinzento
_MANGONEL = bytes.fromhex("440d000000001c1d0030915754480963400043485687846c53000055543e4b7866853b35473a26424c4167827a4570674f6c36684b654a73749163572508c0113d60645b1a0259a815bc64521b00002b8f")
_TREB_ABERTA = bytes.fromhex("595c5f4761476a1e031d325b5053564828052b854b5b435a4a5b6d5a714c53426f583e5d2d494752486f6d3a031304272c465d59476f1202261052526a537a1307360f463368639d2b1e625e564b6b6ba8")
_SEM_NUMERO = [n for n in range(81) if not (n // 9 >= 5 and n % 9 >= 4)]  # a quantidade tapa o canto
_SEM_NUMEROS = [n for n in _SEM_NUMERO if n // 9 > 3 or n % 9 > 2]  # nem o outro, onde estao as que se estao a fazer


def _unidades(img):
    """[esquerda, direita]: os quadrados das unidades de cada jogador, no topo do CaptureAge."""
    ex, ey = img.width / 2560, img.height / 1440
    return [[img.crop((round(x * ex), round(y * ey), round((x + 45) * ex), round((y + 45) * ey))).convert("L").resize((9, 9), Image.BOX).tobytes()
             for y in (80, 149) for x in range(inicio, inicio + 56 * 13, 56)] for inicio in (259, 1808)]


def _ha(quadros, desenho, onde, limite):
    return any(sum(abs(q[n] - desenho[n]) for n in onde) / len(onde) < limite for q in quadros)


def mangoneis(img):
    """[esquerda, direita]: se cada jogador tem mangoneis."""
    return [_ha(quadros, _MANGONEL, _SEM_NUMERO, 22) for quadros in _unidades(img)]


def trebs_abertas(img):
    """[esquerda, direita]: se cada jogador tem trebuchets a abrir ou abertos. Fechados, o CaptureAge mostra uma carroca.

    Na live de 29/12 o desenho certo ficou sempre abaixo de 9 e tudo o resto acima de 20.
    """
    return [_ha(quadros, _TREB_ABERTA, _SEM_NUMEROS, 15) for quadros in _unidades(img)]


BOTAO_ESTATISTICAS = .5735  # "Statistics", na fila de "Save recording" que `vitoria` encontra
# Separadores das estatisticas do CaptureAge, da esquerda para a direita, e a largura de cada palavra
_SEPARADORES = {"Score": 53, "Military": 79, "Economy": 90, "Technology": 112, "Society": 71, "APM": 46}


def _faixas(ha_texto, folga):
    """Junta posicoes seguidas com texto; um intervalo maior do que `folga` separa duas faixas."""
    faixas = []
    for i in ha_texto:
        if faixas and i - faixas[-1][1] <= folga:
            faixas[-1][1] = i
        else:
            faixas.append([i, i])
    return faixas


def _letras(img, x0, y0, x1, y1):
    """Pixeis de letras brancas ou cinzentas claras num rectangulo (fraccoes da janela)."""
    w, h = img.size
    canto = int(x0 * w), int(y0 * h)
    parte = img.crop((*canto, int(x1 * w), int(y1 * h))).convert("RGB")
    dados = parte.tobytes()
    return [(canto[0] + i % parte.width, canto[1] + i // parte.width) for i in range(parte.width * parte.height)
            if min(dados[3 * i:3 * i + 3]) > 165 and max(dados[3 * i:3 * i + 3]) - min(dados[3 * i:3 * i + 3]) < 25]


def separadores(img):
    """{nome: (x, y)} dos separadores das estatisticas do CaptureAge, ou None se nao estao no ecra.

    Reconhece-os pelas seis palavras do canto superior direito, com as larguras certas entre si.
    A volta do quadro ve-se o mapa, que pode ser tao claro como as letras: por isso podem sobrar faixas.
    """
    w, h = img.size
    letras = _letras(img, .6, .03, 1, .056)
    todas = _faixas(sorted({x for x, _ in letras}), .005 * w)
    for i in range(len(todas) - len(_SEPARADORES) + 1):
        colunas = todas[i:i + len(_SEPARADORES)]
        larguras = [b - a + 1 for a, b in colunas]
        escala = sum(larguras) / sum(_SEPARADORES.values())
        if all(abs(l / escala - certa) <= .15 * certa for l, certa in zip(larguras, _SEPARADORES.values())):
            alturas = sorted(y for x, y in letras if colunas[0][0] <= x <= colunas[-1][1])
            return {nome: ((a + b) / 2 / w, alturas[len(alturas) // 2] / h) for nome, (a, b) in zip(_SEPARADORES, colunas)}
    return None


def voltar_ao_mapa(img):
    """Onde esta "Return to Map", no canto inferior direito, ou None. Conhece-se pela largura: por baixo do quadro ve-se o mapa."""
    w, h = img.size
    letras = _letras(img, .9, .92, .984, 1)
    for a, b in _faixas(sorted({y for _, y in letras}), .004 * h):
        x = [x for x, y in letras if a <= y <= b]
        if .056 * w < max(x) - min(x) < .065 * w and .008 * h < b - a < .02 * h:
            return (min(x) + max(x)) / 2 / w, (a + b) / 2 / h
    return None


def estado(img):
    img = img.convert("RGB")
    for nome, pontos in _VERMELHOS:
        if all(_vermelho(img, *p) for p in pontos):
            return nome
    if len(_botoes_do_menu(img)) >= 5:
        return MENU_JOGO
    return AVISO if _botao_do_aviso(img) else OUTRO
