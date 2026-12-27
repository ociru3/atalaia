"""Reconhece em que ecra esta o Age of Empires II, pelos botoes vermelhos (posicoes em fraccoes do ecra)."""

# ecra: (pontos que tem de ser vermelhos, pontos que nao podem ser, o que fazer para sair)
CONFIRMAR = "confirmar saida"
MENU_JOGO = "menu da partida"
ESTATISTICAS = "estatisticas"
FIM = "fim da partida"
LOBBY = "sala de espera"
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


def sair(img, ecra):
    """Onde clicar para sair deste ecra, ou None para abrir o menu da partida (F10).

    O menu da partida muda de altura quando tem "Invitations". "Quit Current Game" e sempre
    o quinto a contar do fim: Quit, Statistics, Save, Options, Cancel.
    """
    if ecra == MENU_JOGO:
        return .5, _botoes_do_menu(img.convert("RGB"))[-5]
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
    """
    img_ponto = lambda fx, fy: img.getpixel((min(int(fx * img.width), img.width - 1), min(int(fy * img.height), img.height - 1)))[:3]
    for i in range(48):  # a altura do quadro varia com o que la aparece
        y = 0.5 + i * 0.005
        if (all(_dourado(img_ponto(x, y)) for x in (.4045, .4065, .4705, .4725))
                and all(_fundo_do_quadro(img_ponto(x, y)) for x in (.350, .360, .370, .380, .390))
                and any(all(_fundo_do_quadro(img_ponto(.350 + .01 * n, y - acima)) for n in range(30)) for acima in (.015, .02, .025, .03))):
            return True
    return False


VELOCIDADE_2X = (.4515, .986)  # primeira seta a direita do botao de tocar, no CaptureAge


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


def estado(img):
    img = img.convert("RGB")
    for nome, pontos in _VERMELHOS:
        if all(_vermelho(img, *p) for p in pontos):
            return nome
    return MENU_JOGO if len(_botoes_do_menu(img)) >= 5 else OUTRO
