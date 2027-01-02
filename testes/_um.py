"""Simula o fluxo completo e os casos problematicos, sem OBS, jogo nem browser."""
import copy
import datetime
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageChops, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import autostream
import camara
import ecras
import escolha
import nome_live
import registo

registo.PASTA = Path(tempfile.mkdtemp())
camara.TERMINAR = autostream.TERMINAR = registo.PASTA / "terminar.txt"
camara.ACABAR = autostream.ACABAR = registo.PASTA / "terminar-no-fim.txt"
registo.Registo.__init__.__defaults__ = (registo.PASTA,) + registo.Registo.__init__.__defaults__[1:]

P = ["pt", "br"]
J = lambda n, p, e, c, s=False: dict(nome=n, pais=p, elo=e, cor=c, stream=s)


def G(id, *jogadores, espera=False, ranked=True):
    return dict(id=id, mapa="Arabia", jogadores=list(jogadores), espera=espera, ranked_1v1=ranked)


ELO = G("elo", J("Hera", "", 2900, 1), J("Lie", "", 2850, 2))
BR = G("br", J("Falcao", "br", 2501, 1), J("Jub", "", 2334, 2))
PT = G("pt", J("X", "", 2700, 1), J("Greed", "pt", 2364, 2))
PT_FFA = G("pt_ffa", J("Greed", "pt", 2368, 1), J("Z", "", 2000, 2), ranked=False)

# Falcao ganha, com o adversario em stream; Monoz e o maior Elo offline
FALCAO = G("falcao", J("Falcao", "br", 2501, 1), J("ChossMx", "", 2271, 6, True))
MONOZ = G("monoz", J("Monoz", "", 2788, 1), J("Chart", "", 2691, 2))
KASVA = G("kasva", J("Kasva", "", 2741, 2), J("FreakinAndy", "", 2863, 3, True))
STREAM = G("stream", J("A", "pt", 2900, 1, True), J("B", "br", 2800, 2, True))
ids = lambda l: [j["id"] for j in escolha.ordenar(l, P)]
assert ids([KASVA, PT_FFA, STREAM, MONOZ, FALCAO]) == ["falcao", "monoz", "kasva", "stream"]  # os dois em stream: so no fim
assert ids([ELO, BR, PT]) == ["pt", "br", "elo"]
assert escolha.jogador_a_seguir(KASVA, P)["nome"] == "Kasva"
assert escolha.jogador_a_seguir(PT, P)["nome"] == "Greed"
assert escolha.jogador_a_seguir(STREAM, P)["nome"] == "A"

hoje = datetime.date(2026, 12, 27)
nomes = [nome_live.citacao(hoje + datetime.timedelta(i)) for i in range(len(nome_live.CITACOES))]
assert len(set(n.split("”")[0] for n in nomes)) == len(nomes) and max(map(len, nomes)) <= 100
assert nomes[0].endswith("Sun Tzu | 27/12/2026")
cfg = autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))
assert nome_live.preparar(cfg) == cfg["nome_da_live"] == "Age of Empires 2 LIVE ALL DAY | Non-Stop 1v1 Matches with Wolobob"
base = cfg["restream"]["descricao_base"]
assert base == "#mozofempires #ageofempires2\n\n" + nome_live.citacao(), base
assert autostream.restream.descricao(base, [(0, "A vs B", "Arena")], 5000).startswith(base + "\n\n" + autostream.restream.CABECALHO)
cfg = {"nome_da_live": "", "restream": {"descricao_base": "#x"}}
assert nome_live.preparar(cfg) == nome_live.citacao() and cfg["restream"]["descricao_base"] == "#x"
cfg = {"nome_da_live": "a" * 130, "restream": {"descricao_base": "#x"}}
assert len(nome_live.preparar(cfg)) == 100


def desenhar(nome):
    """Ecra do jogo so com os botoes vermelhos que o identificam."""
    img = Image.new("RGB", (1456, 819), (20, 20, 20))
    for fx, fy in dict(ecras._VERMELHOS).get(nome, []):
        ImageDraw.Draw(img).rectangle([fx * 1456 - 5, fy * 819 - 5, fx * 1456 + 5, fy * 819 + 5], fill=(120, 5, 10))
    if nome == ecras.AVISO:  # "Unable to find match. Invalid match ID.", com as medidas do verdadeiro
        ImageDraw.Draw(img).rectangle([.4275 * 1456, .607 * 819, .5725 * 1456, .652 * 819], fill=(100, 3, 8))
        ImageDraw.Draw(img).rectangle([.489 * 1456, .62 * 819, .514 * 1456, .64 * 819], fill=(230, 180, 80))
    if nome == ecras.MENU_JOGO:
        menu_da_partida(img, MENU_NORMAL)
    return img


# alturas dos botoes medidas em ecras reais; com "Invitations" o menu fica mais abaixo
MENU_NORMAL = (.443, .481, .52, .56, .599)
MENU_CONVITES = (.411, .47, .508, .548, .588, .627)


def menu_da_partida(img, alturas):
    for y in alturas:
        ImageDraw.Draw(img).rectangle([.437 * 1456, (y - .0125) * 819, .563 * 1456, (y + .0125) * 819], fill=(120, 5, 10))
    return img


ECRAS = {n: desenhar(n) for n in (ecras.CONFIRMAR, ecras.MENU_JOGO, ecras.ESTATISTICAS, ecras.FIM, ecras.LOBBY, ecras.MENU, ecras.AVISO, ecras.OUTRO)}
assert all(ecras.estado(i) == n for n, i in ECRAS.items())
for alturas, quit_ in ((MENU_NORMAL, .443), (MENU_CONVITES, .47)):
    img = menu_da_partida(Image.new("RGB", (1456, 819), (20, 20, 20)), alturas)
    assert ecras.estado(img) == ecras.MENU_JOGO and abs(ecras.sair(img, ecras.MENU_JOGO)[1] - quit_) < .004


def resultado(img, fundo=(26, 26, 26), no_cofre=False):
    """O quadro "Game over" do CaptureAge, com as medidas do verdadeiro."""
    d, (w, h) = ImageDraw.Draw(img), img.size
    d.rectangle([.344 * w, 0, .656 * w, .652 * h], fill=fundo)
    d.rectangle([.402 * w, .607 * h, .475 * w, .642 * h], fill=(35, 35, 35) if no_cofre else (204, 180, 105))
    if no_cofre:  # "Saved to Vault", as riscas
        for n in range(6):
            d.line([(.402 + .013 * n) * w, .642 * h, (.41 + .013 * n) * w, .607 * h], fill=(54, 54, 54), width=8)
    for a, b in ((.4805, .5432), (.549, .598)):
        d.rectangle([a * w, .607 * h, b * w, .642 * h], fill=(38, 38, 38))
    return img


AREIA = (215, 175, 115)
assert ecras.vitoria(resultado(Image.new("RGB", (2560, 1440), AREIA)))
for medida, no_cofre in (((2560, 1440), False), ((1920, 1080), False), ((2560, 1440), True), ((1920, 1080), True)):  # a altura do quadro varia, e a 1920x1080 o botao pode cair uns pixeis ao lado
    quadro = resultado(Image.new("RGB", medida, AREIA), no_cofre=no_cofre)
    for dx in (-6, 0, 6):
        for dy in range(-60, 100, 7):
            y = ecras.vitoria(ImageChops.offset(quadro, dx, dy))
            assert y and abs(y - (.6245 + dy / medida[1])) < .012, (medida, dx, dy, y)
# areia com sombras escuras nos sitios do quadro: foi dado como fim em 5 dos 20 jogos de 27/12
img = Image.new("RGB", (2560, 1440), AREIA)
for x in (.355, .39):
    ImageDraw.Draw(img).rectangle([(x - .004) * 2560, 700, (x + .004) * 2560, 1000], fill=(30, 26, 20))
assert not ecras.vitoria(img)
ImageDraw.Draw(img).rectangle([.344 * 2560, 700, .395 * 2560, 1000], fill=(26, 26, 26))  # nem com uma sombra lisa
assert not ecras.vitoria(img)


def estatisticas(img):
    """O ecra "Statistics" do CaptureAge, com as posicoes medidas no verdadeiro (janela de 2494 x 1384)."""
    d, (w, h) = ImageDraw.Draw(img), img.size
    d.rectangle([0, 0, w, h], fill=(41, 41, 41))
    for a, b in ((1739, 1803), (1839, 1934), (1969, 2078), (2112, 2250), (2285, 2370), (2405, 2458)):
        d.rectangle([a / 2494 * w, .036 * h, b / 2494 * w, .048 * h], fill=(230, 230, 230))
    d.rectangle([.922 * w, .972 * h, .984 * w, .984 * h], fill=(230, 230, 230))
    return img


def timeline(img):
    """A barra de timeline ligada, com as cores e medidas da verdadeira."""
    d, (w, h) = ImageDraw.Draw(img), img.size
    d.rectangle([0, .9725 * h, w, .981 * h], fill=(17, 17, 17))
    d.rectangle([0, .9815 * h, w, h], fill=(221, 221, 221))
    return img


assert ecras.timeline(timeline(Image.new("RGB", (2560, 1440), AREIA))) and not ecras.timeline(Image.new("RGB", (2560, 1440), AREIA))
# a pagina inicial do CaptureAge tem um padrao preto onde estaria a barra: um clique ai nao era em nenhum botao dele
casa = Image.new("RGB", (2560, 1440), (17, 17, 17))
ImageDraw.Draw(casa).rectangle([200, 120, 2345, 1318], fill=(60, 60, 60))
assert not ecras.timeline(casa)


def onde(x, y):
    """Que botao das estatisticas esta em (x, y)."""
    if y > .9:
        return "mapa" if .92 < x < .985 and .97 < y < .986 else "?"
    nome = min(ecras.separadores(ESTATISTICAS).items(), key=lambda s: abs(s[1][0] - x))[0]
    return nome if .03 < y < .055 else "?"


ESTATISTICAS = estatisticas(Image.new("RGB", (2560, 1440)))
assert list(ecras.separadores(ESTATISTICAS)) == ["Score", "Military", "Economy", "Technology", "Society", "APM"]
assert all(ecras.separadores(estatisticas(Image.new("RGB", t))) for t in ((1920, 1080), (1280, 720)))
assert not ecras.separadores(resultado(Image.new("RGB", (2560, 1440), AREIA))) and not ecras.separadores(Image.new("RGB", (2560, 1440), (230, 230, 230)))


class Mundo:
    """`plano(t)` da a lista do site; `duracao` e quanto tempo cada jogo mexe no ecra."""

    def __init__(self, plano, duracao=900, abre=True, frente=True, live_cai=None, erro_obs=None):
        self.t, self.plano, self.duracao, self.abre = 0.0, plano, duracao, abre
        self.frente, self.live_cai, self.erro_obs = frente, live_cai, erro_obs
        self.vivo, self.accoes, self.abertos, self.cliques, self.log = False, [], [], [], []
        self.a_parar, self.inicio_live, self.maximo = None, 0, 0
        self.jogo, self.desde, self.trazidos, self.ca_aberto, self.programas = 0, 0, 0, True, []
        self.ecra, self.preso, self.a_arrancar = ecras.MENU, False, False
        self.jogo_aberto, self.ignora = True, 0  # ignora: quantas vezes o link nao faz nada
        self.mortas, self.demora = (), 0  # partidas que ja acabaram, e quanto o jogo demora a dizer
        self.avisa_em = None
        self.no_obs = None
        self.jan = SimpleNamespace(programa_da_frente=lambda: "outro.exe", CAPTUREAGE="c", JOGO="j", procurar=lambda n: self.ca_aberto if n == "c" else self.jogo_aberto,
                                   jogo_a_correr=lambda: self.jogo_aberto, fechar_jogo=self.fechar_jogo, tecla=self.tecla, atalho=lambda *a: True, rodar=lambda *a: True,
                                   fotografar=self.fotografar, a_frente=lambda n: self.frente if n == "c" else not self.frente,
                                   em_pausa=lambda: self.pausado(), retomar=self.retomar, trazer=self.trazer,
                                   clicar=self.clicar, segundos_sem_uso=lambda: self.t - self.uso)
        self.adiantados, self.reaccoes, self.repousos = 0, [], []
        self.rodapes, self.fechos, self.fecha, self.arranca = [], [], True, ecras.MENU
        self.confrontos, self.tem_h2h = [], True  # quando passou o cartao head to head
        self.cartao = []  # quando o cartao de apoio foi mostrado e escondido
        self.pausado, self.uso, self.do_ecra = lambda: False, 0, 0

    def fotografar(self, n):
        if n == "j":
            if self.avisa_em is not None and self.t >= self.avisa_em:
                self.ecra, self.avisa_em = ecras.AVISO, None
            return ECRAS[self.ecra]
        self.do_ecra += 1
        return self.imagem()

    def retomar(self): self.pausado = lambda: False

    # site
    def adiantar(self): self.adiantados += 1
    def cao(self, dados):
        if "repouso" in dados:
            return self.repousos.append(dados["repouso"])
        self.reaccoes.append(dados.get("evento") or dados["estado"])

    def jogos(self, recarregar=False, insistir=True): return copy.deepcopy(self.plano(self.t))
    def endereco(self, j): return None if j.get("sem_link") else "aoe2de://1/" + j["id"]

    # jogo e janelas
    def abrir(self, alvo):
        if not alvo.startswith("aoe2de:"):
            self.programas.append(alvo)
            self.ca_aberto = True
            return
        self.abertos.append(alvo[11:])
        if self.a_arrancar:  # o link so abriu o programa
            self.jogo_aberto, self.ecra, self.a_arrancar = True, self.arranca, False
            return
        if self.ignora:
            self.ignora -= 1
            return
        if self.jogo_aberto and self.ecra != ecras.MENU:
            return  # na versao Xbox o link so funciona no menu principal
        self.jogo_aberto, self.ecra = True, ecras.OUTRO
        if alvo[11:] in self.mortas:
            self.avisa_em = self.t + self.demora
            return
        if self.abre is True or alvo[11:] in (self.abre or ()):
            self.jogo, self.desde = self.jogo + 1, self.t

    def trazer(self, n):
        self.trazidos += n == "c"
        self.frente = n == "c"  # so uma janela pode estar a frente
        return True

    def fechar_jogo(self):
        self.fechos.append(self.t)
        if self.fecha:
            self.jogo_aberto, self.preso, self.a_arrancar = False, False, True
        return self.fecha

    def tecla(self, codigo):
        if self.ecra == ecras.OUTRO and not self.preso:
            self.ecra = ecras.MENU_JOGO

    def clicar(self, n, x, y):
        if n == "j":
            assert (x, y) == ecras.sair(ECRAS[self.ecra], self.ecra)
            self.ecra = {ecras.MENU_JOGO: ecras.CONFIRMAR, ecras.FIM: ecras.ESTATISTICAS, ecras.CONFIRMAR: ecras.ESTATISTICAS}.get(self.ecra, ecras.MENU)
            return True
        if self.frente and n == "c":
            self.cliques.append((self.t, x, y))
        return self.frente

    # painel do Restream
    def actualizar(self, titulo, texto, carregar=True):
        self.accoes.append("DESCRICAO" if carregar else "PREENCHER")
        self.texto = texto
        return True

    # OBS
    def segundos_no_ar(self): return self.t - self.inicio_live
    def em_directo(self):
        if self.a_parar and self.t > self.a_parar + 20:  # atraso de 20 s, como no OBS dele
            self.vivo = False
        if self.live_cai and self.t > self.live_cai:
            self.vivo = False
        return self.vivo

    def mostrar_apoio(self, nome, visivel):
        assert nome == "Apoio QR"
        self.cartao.append((visivel, self.t))

    def correr_rodape(self, nome):
        assert nome == "MOE Rodape"
        self.rodapes.append(self.t)

    def confronto(self, fonte, dados):
        assert fonte == "MOE H2H" and not (self.cartao and self.cartao[-1][0])  # nunca com o cartao de apoio no ecra
        self.confrontos.append((self.t, dados))
        return self.tem_h2h

    def a_religar(self): return False
    def atraso(self): return 20
    def cena(self, n): self.accoes.append(n); self.no_obs = n
    def cena_actual(self): return self.no_obs
    def iniciar(self): self.vivo, self.inicio_live = True, self.t; self.accoes.append("INICIAR")
    def parar(self): self.a_parar = self.t; self.accoes.append("PARAR")

    def imagem(self):
        if self.erro_obs and self.erro_obs(self.t):
            raise RuntimeError("sem OBS")
        img = Image.new("RGB", (1280, 720), (40, 90, 40))
        if self.jogo:
            d = ImageDraw.Draw(img)
            passo = int(min(self.t - self.desde, self.duracao) / 5)
            x = 560 + 45 * (self.jogo % 3) + passo % 12
            d.rectangle([x, 640, x + 9, 649], fill=(0, 0, 255))
            d.rectangle([700, 625 + 20 * (self.jogo % 3), 712, 637 + 20 * (self.jogo % 3)], fill=(255, 0, 0))
            # a moldura da camara anda mesmo depois do fim e nao pode contar como movimento
            k = int(self.t / 18) % 5 * 9
            d.rectangle([590 + k, 620, 640 + k, 660], outline=(230, 230, 230), width=2)
        return img

    def correr(self, **kw):
        cfg = autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))
        cfg["intervalo_camara"], cfg["ataques"]["imagens"] = 6, 1  # chega para o fluxo e e mais rapido
        cfg["limites"]["jogos_maximos"] = self.maximo
        autostream.log = camara.log = self.log.append
        r = autostream.Realizador(cfg, self, self, self.jan, self.abrir, self, dormir=self.dormir, agora=lambda: self.t, **kw)
        r.correr()
        return self

    def dormir(self, s):
        self.t += s
        assert self.t < 40000, ("nunca termina", self.log[-8:])


FIM = ["Stream Ended", "DESCRICAO", "PARAR"]
CENA, INICIO = "Main Scene NO CAM", "Starting soon"

def pedir_no_fim(m, *quando):
    """Carrega em Ctrl+Alt+F nesses segundos."""
    faltam, dormir = list(quando), m.dormir
    def espera(s):
        dormir(s)
        if faltam and m.t >= faltam[0]:
            faltam.pop(0)
            autostream.pedir_para_acabar()
    m.dormir = espera
    return m

# um jogo que nao abre: tenta os outros primeiro e nao fica preso nele
m = Mundo(lambda t: [PT, ELO] if t < 2500 else [], abre=("elo",)).correr()
assert m.abertos[:2] == ["pt", "elo"] and m.abertos.count("pt") <= 2 and m.accoes[-3:] == FIM, m.abertos

# nenhum abre: desiste em vez de ficar parado; o publico so ve a cena de inicio e a do fim
m = Mundo(lambda t: [PT, ELO], abre=False).correr()
assert m.abertos == ["pt", "elo"] * 2 and m.accoes == [INICIO, "INICIAR", "Stream Ended", "PARAR"], (m.abertos, m.accoes)

# site em baixo durante pouco tempo nao acaba a live; em baixo muito tempo acaba
m = Mundo(lambda t: [PT] if t < 300 else None if t < 1500 else [ELO] if t < 1800 else []).correr()
assert m.abertos == ["pt", "elo"], m.abertos
m = Mundo(lambda t: [PT] if t < 300 else None).correr()
assert m.accoes[-3:] == FIM

# live parada a mao: o programa nao a volta a ligar
m = Mundo(lambda t: [PT, ELO], live_cai=500).correr()
assert m.accoes.count("INICIAR") == 1 and "DESCRICAO" not in m.accoes and "Stream Ended" not in m.accoes, m.accoes

# CaptureAge sem imagem a meio: passa a outro jogo
m = Mundo(lambda t: [PT, ELO] if t < 900 else [], duracao=5000, erro_obs=lambda t: 400 < t < 600).correr()
assert m.abertos == ["pt", "elo"], m.abertos
