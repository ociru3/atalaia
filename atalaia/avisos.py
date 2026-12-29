"""Le os avisos que o CaptureAge escreve a esquerda do ecra: "X's Castle is under attack.", "X's Knight was converted by Y."

O texto tem sempre a mesma letra e as linhas estao sempre a mesma altura. Nao se le a frase toda: conhece-se o desenho
no quadrado de cada aviso (espadas ou cajado) e, nos ataques, procura-se a palavra "Castle".
Os moldes foram tirados de 9 horas de live, gravadas a 1920x1080: e nesse tamanho que tudo se compara.
"""
import base64

from PIL import Image

from ecras import _parecidos

LARGURA, ALTO, LINHAS = 560, 530, 8  # ate onde vai o texto, a altura da primeira linha e quantas cabem
QUADRADO = (48, 61, 62, 47, 49)      # onde comeca o quadrado; mais a direita quando o jogo passa de uma hora
PARECIDO, CASTELO = .85, .78         # nas imagens da live, os outros avisos nunca passaram de .76

# O interior do quadrado, 18 x 18 tons de cinzento
_ESPADAS = base64.b64decode(
    "JyMwJygkJyQoKCUnJycpLS0jJFOzrngpKSYoJiYjKUOuvaQqKWvW4Mh8LCwkIysoVLXa4cMrKlXD4N3JbyskLidivN7d36QqJjB/zeDc0XEtIlS4"
    "4NrfqEclIyczdsjl2NF1LX3V196wSyIqKCglNXjJ3eDKdUeT3K9YKSQkKSUnJDR41Nrf0W9Ed0spKCkmKSglLigycNPe29JzLiUrKSUqJyRAfGBF"
    "P3bH59zEUDB3VyUmKidYzsy8lTx9zN6XPH7PiC0lKiU8veDe3pY6d6A/etzedSgmKCIqndrc3cBHMDmE1uDRZSIrJypXveLe4rxcJn/X29zQhS0j"
    "JTmd4b6mxMyANaLQt53WwlMnIy6Pn0YoNk8yITxELzWMq04jKCcvLigmJSgmKiYnJCgrNignJygnJigmJiUnJiYnJyckKCQp")
_CAJADO = base64.b64decode(
    "JiYmJiYmKCYiKCQvLSkmKSIqJSYmJiYmJyEiKVCRvLq1gCcfKSkpKSkqIConOKXQ1dDRxYEqJiYmJiYmKCYqScjWysDT07QpKScjJyomJisgMZqk"
    "bGnB1bYrJSopJiQkJSglKicsKlPI0L4mJickIyYrIConKSpOc6LI1MEnKCQjJiglKC5NebnHzM3L1IMoKCkpKSorLITKzNTL0NfIkTciKi4lIkRx"
    "ocTS1cK3rMuMOiggKSwgJ2u/zdvMmFtRR1g+IyolJSgnO4PT0cOSNSUmIismKSAoKSI9m83RzYc6JSokIykmJiYmIDeRyNTNfUUlJSYmJysmJiYm"
    "KlS52s6TNiMeIycmIiYmJiYmJEWfvJA6JCslJCglIyMmJiYmJidIVDQpKCgoKSQoLSYmJiYmJSQkLB0pJiQoJSQrKiYmJiYm")
# "'s Castle is", 66 x 20; 255 e o fundo, que muda com o mapa e nao conta
_FRASE = base64.b64decode(
    "////////////////////////////////////////////T1NSVP///1VV/////////////////////1j/////////////////////////////////"
    "//////////////////9RUf//VFb/////UP9Z////////////////UVRW//////////////////9a/////0RAQP//////////////////////////"
    "////ODQ4PD9Z/////////////1RBOzs7Rf////9V//////////9VUv//MzxI/0Y6OP///0xN////////////UElLS0hDPqPSoUdQ////////////"
    "/048k7//OFH/WVZY/////////1r///82arHW2MiOP0H//0tQ//////////9STT1mfEMxN6varDtJ/////////////0dN/9n/RVL/W/9Z/1RT/1P/"
    "/////zVjwdrX0taiPDtGRURGTP////9DQEZHPkn/xv8nMqrarDpG/0v/SP///////002/4pdME5STk1QPEj//0Q+////R0H/2sr/PWNeJSg6SP//"
    "OjE5LTb///86Jv/Dyf//OP/brTo1NUL//0E3R////1QuP1M+Jy06Sf9Nns7Z0p5OT///P//B2qIwK0FAMF6u0NfTolAaT6PT19GYcbjd39itU6rb"
    "ry4ocbvX1a5mN07//09G/9f/MFOo1NjP1tW2v55D////N//L1P8q////O//Fv7nS2JQ3/9bRtr+RbrPZ1a5+R6ndqS9TwNm7xNqr/0Ba/01B/9j/"
    "QprW0rfA2bJPMjc9////N//R1f8t////PTNNMDf/2rZP/9er/zErJf/Wyf8jMavcrDj/1b3//8XO/zlS/0g9/9j/TLHZqUU01tGXVDL///9TOP/R"
    "0v8w////ODRhf4++2bpF/9vOklEqJ//Uyf8kNKvbrUn/2MiTmc/Z/zdMVEk+/9r/QP/ZzI5NrNjYvHQ3////N//N1P8tTf//OIjH2djc3br/U63c"
    "17hnJf/Vyv8oM63brFSu3NvZ2NzV/0BQ/0s+/9n/Lv+y29mzO4jM3blOSP//Of/H2f8sPkk6VMHdq17/174+HUCO0duuQ//Syv8hMv/aq1H/1rVi"
    "UVFTOT9R/0g+/9r//yM//87eKB//1cr/Pv//P0n/2LX/JjlBac/U/zX/3LlBOCIb/9fG///Rx/8gMajdqkL/2bv/GSI3M0b//0Q8/9b/MTklJf/Y"
    "ooWw28FWP////zn/1Ne+srSQc8vZrZrO3LtVlp+Hstq+///R17GKVKrcrDP/y9i4m6Ol/0P//0U8/9j/S5iehbbc19nY1JY9R////zg//8/b29j/"
    "UajY2cuy0bhW/9fX2tGLKv+32Ni3WqzZrf8sjs/X2dq//0JS/0k//9b/T67X2NjQnauofjxA/////0s1On+lrJpZIFadpnpUm5Q1Z56tpXszLDH/"
    "oqmEQ/+uiTYsMnWjrJxtNv////9A/6t/L2yhraR0SEVGR1L///////9ORj86Oj5CQT86Nzc6Ozs8Ozw3Oj9BSEU+NjY7Oj5BQUNFQj02NTk+SP//"
    "//9DP0BDQkRCPUJI//////////////////////9UWFdWU///T01PUFNPUP////////////////////////9Q////////UVFUWFz/////////////"
    "//////////////9aXVhZWf///1L//////////////////////////////////////////////////1z/")
_PONTOS = [(n % 66, n // 66, v) for n, v in enumerate(_FRASE) if v < 255]
_LETRAS = [p for p in _PONTOS if p[2] > 205][::4]    # para passar depressa pelos sitios onde nao pode estar
_CONTORNO = [p for p in _PONTOS if p[2] < 50][::9]


def ler(img):
    """(castelos, conversoes): quantos avisos de castelo atacado e de unidade convertida estao escritos agora."""
    escala = img.width / 1920
    texto = img.crop((0, round(ALTO * escala), round(LARGURA * escala), round((ALTO + 28 * LINHAS + 12) * escala)))
    texto = texto.convert("L").resize((LARGURA, 28 * LINHAS + 12), Image.BICUBIC)
    castelos = conversoes = 0
    for linha in range(LINHAS):
        y = 12 + 28 * linha
        for x in QUADRADO:
            dentro = texto.crop((x + 2, y + 2, x + 20, y + 20)).tobytes()
            if sum(dentro) > 130 * len(dentro):
                continue  # o fundo do quadrado e escuro
            if _parecidos(dentro, _CAJADO) > PARECIDO:
                conversoes += 1
                break
            if _parecidos(dentro, _ESPADAS) > PARECIDO:
                castelos += _castelo(texto, x + 24, y + 1)
                break
    return castelos, conversoes


def _castelo(texto, inicio, y):
    p = texto.load()
    for x in range(inicio, LARGURA - 66):
        if (sum(p[x + i, y + j] > 150 for i, j, _ in _LETRAS) >= .7 * len(_LETRAS)
                and sum(p[x + i, y + j] < 120 for i, j, _ in _CONTORNO) >= .7 * len(_CONTORNO)
                and _parecidos([p[x + i, y + j] for i, j, _ in _PONTOS], [v for _, _, v in _PONTOS]) > CASTELO):
            return True
    return False


class Avisos:
    """Um por partida. Cada aviso fica escrito uns segundos: so conta quando aparece mais um do que na leitura anterior."""

    def __init__(self):
        self.antes = 0, 0

    def ver(self, img):
        """(ha um castelo atacado de novo, ha uma conversao de novo)."""
        agora = ler(img)
        novos = tuple(a > b for a, b in zip(agora, self.antes))
        self.antes = agora
        return novos
