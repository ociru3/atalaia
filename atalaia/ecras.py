"""Reconhece em que ecra esta o Age of Empires II, pelos botoes vermelhos (posicoes em fraccoes do ecra)."""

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
    """O CaptureAge mostra o quadro "Game over": o botao dourado "Save recording" dentro de um quadro liso.

    O dourado e escuro a volta nao chegam: a areia e as sombras do mapa tambem os tem. So o quadro
    tem uma faixa lisa a toda a largura logo por cima dos botoes, e o mesmo fundo a esquerda deles.
    Devolve a altura da fila de botoes, ou None.
    """
    img_ponto = lambda fx, fy: img.getpixel((min(int(fx * img.width), img.width - 1), min(int(fy * img.height), img.height - 1)))[:3]
    for i in range(48):  # a altura do quadro varia com o que la aparece
        y = 0.5 + i * 0.005
        if (all(_dourado(img_ponto(x, y)) for x in (.4045, .4065, .4705, .4725))
                and all(_fundo_do_quadro(img_ponto(x, y)) for x in (.350, .360, .370, .380, .390))
                and any(all(_fundo_do_quadro(img_ponto(.350 + .01 * n, y - acima)) for n in range(30)) for acima in (.015, .02, .025, .03))):
            return y + .012  # o primeiro acerto e a beira de cima do botao
    return None


VELOCIDADE_2X = (.4515, .986)  # primeira seta a direita do botao de tocar, no CaptureAge


BOTAO_TIMELINE = (.610, .928)  # liga e desliga a barra; a posicao e a de quando ela esta ligada


def timeline(img):
    """A barra de timeline do CaptureAge esta ligada, ao fundo da janela.

    Empurra os controlos para cima: onde costuma estar o 2X fica a barra, e um clique ai volta atras no jogo.
    Reconhece-se pela faixa preta lisa entre os controlos e a barra, que atravessa o minimapa.
    """
    w, h = img.size
    pontos = [img.getpixel((int((.385 + .005 * n) * w), int(y * h)))[:3] for y in (.9765, .979) for n in range(46)]
    return all(max(p) <= 26 and max(p) - min(p) <= 6 for p in pontos)


# Algarismos do relogio do jogo, em 8 x 12, tirados de ecras reais do CaptureAge
_ALGARISMOS = {n: int(h, 16) for n, h in zip("0123456789", (
    "183e67e3e3e3e3e3e3e37e3e", "0f1fffe7030f0f0f0f070707", "187e470303070e1c1830feff", "1c7e4703031e1e030303fffe",
    "060e0e1e162666c6ffff0606", "7fffe0e0c0feff030303fffe", "0e3e306060eeffe3e3637f1e", "ffff0307060e0e1c1c383870",
    "1c3e6363663e3663e3e1631c", "1c7e73e3e3e37f1103073e3c"))}


def relogio(img, area=(.465, .108, .535, .14)):
    """Segundos no relogio do jogo ("10:45"), ou None se nao se conseguiu ler."""
    w, h = img.size
    parte = img.crop((int(area[0] * w), int(area[1] * h), int(area[2] * w), int(area[3] * h))).convert("RGB")
    if parte.size != (179, 46):
        parte = parte.resize((179, 46))
    p = parte.load()
    aceso = [[min(p[x, y]) > 200 and max(p[x, y]) - min(p[x, y]) < 22 for x in range(179)] for y in range(46)]
    texto, meio = "", 0
    for a, b in _faixas([x for x in range(40, 140) if sum(linha[x] for linha in aceso) >= 2], 1):
        ys = [y for y in range(46) if any(aceso[y][a:b + 1])]
        c, d = ys[0], ys[-1]
        if not (12 <= c <= 21 and 29 <= d <= 34):
            continue  # nao e texto do relogio: neve ou edificios claros
        if b - a <= 4:
            texto, meio = texto + ":", meio or a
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
    """
    w, h = img.size
    letras = _letras(img, .6, 0, 1, .056)
    colunas = _faixas(sorted({x for x, _ in letras}), .007 * w)
    if len(colunas) != len(_SEPARADORES):
        return None
    larguras = [b - a + 1 for a, b in colunas]
    escala = sum(larguras) / sum(_SEPARADORES.values())
    if any(abs(l / escala - certa) > .15 * certa for l, certa in zip(larguras, _SEPARADORES.values())):
        return None
    y = sorted(y for _, y in letras)[len(letras) // 2]
    return {nome: ((a + b) / 2 / w, y / h) for nome, (a, b) in zip(_SEPARADORES, colunas)}


def voltar_ao_mapa(img):
    """Onde esta "Return to Map", a ultima linha de texto do canto inferior direito, ou None."""
    w, h = img.size
    letras = _letras(img, .9, .92, 1, 1)
    linhas = _faixas(sorted({y for _, y in letras}), .004 * h)
    if not linhas:
        return None
    a, b = linhas[-1]
    x = [x for x, y in letras if a <= y <= b]
    return (min(x) + max(x)) / 2 / w, (a + b) / 2 / h


def estado(img):
    img = img.convert("RGB")
    for nome, pontos in _VERMELHOS:
        if all(_vermelho(img, *p) for p in pontos):
            return nome
    if len(_botoes_do_menu(img)) >= 5:
        return MENU_JOGO
    return AVISO if _botao_do_aviso(img) else OUTRO
