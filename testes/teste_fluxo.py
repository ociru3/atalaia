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

# normal: portugues, depois maior Elo, depois sem jogos
m = Mundo(lambda t: [ELO, PT] if t < 600 else [ELO] if t < 1500 else []).correr()
assert m.abertos == ["pt", "elo"], m.abertos
assert m.reaccoes.count("fim_jogo") == 2 and m.reaccoes[-1] == "fim_jogo", m.reaccoes  # GG, um por partida
# as frases do cao, lidas do ficheiro ao lado da pagina que o OBS mostra, e contadas
(registo.PASTA / "falas.js").write_text('const PENSAMENTOS = {\n  ao_acaso: [\n    ["Um", "One"],\n  ],\n};\nconst REACOES = {\n  fim_jogo: { falas: [\n    ["GG", "GG"],\n  ]},\n};\n', encoding="utf-8")
c = Mundo(lambda t: [PT] if t < 300 else [], duracao=900)
c.pagina_do_cao = lambda: str(registo.PASTA / "index.html")
c.correr()
assert "comenta" in c.reaccoes and (registo.PASTA / "frases.csv").exists() and any("1 pensamentos (de 1 sorteados)" in l for l in c.log), (c.reaccoes, c.log)
assert set(m.repousos) == {"normal"}  # a cara do cao; estes ecras falsos nao tem brasao
assert m.accoes == [INICIO, "INICIAR", CENA, CENA] + FIM, m.accoes
linhas = m.texto.splitlines()
assert linhas[0].startswith("#mozofempires") and linhas[3] == "0:00 Greed vs X (Arabia)" and "Hera vs Lie" in linhas[4]
assert all(.38 < x < .62 and .78 < y < 1 for _, x, y in m.cliques) and m.cliques

# o relogio parado sem internet nao e uma pausa
def pausa(internet):
    r = type("R", (), dict(cfg=dict(registo=dict(relogio=None)), ecra=None, mapa_inteiro=lambda s: None, agora=lambda s: 0))()
    momentos = type("M", (), dict(avisou=True, ver=lambda s, *a: ["pausa"]))()
    notas = type("N", (), dict(momento=lambda s, *a: None))()
    antes = autostream.tem_internet, ecras.relogio
    autostream.tem_internet, ecras.relogio = lambda: internet, lambda *a: 1320
    try:
        return autostream.Realizador.ver_momentos(r, momentos, {}, set(), False, notas, autostream.minimapa.Ataques())
    finally:
        autostream.tem_internet, ecras.relogio = antes


assert pausa(True) == ["pausa"] and pausa(False) == []

# desforra: os mesmos jogadores continuam na lista com outro inicio
d1, d2 = dict(PT, id="pt1"), dict(PT, id="pt2")
m = Mundo(lambda t: [d1] if t < 700 else [d2] if t < 1900 else []).correr()
assert m.abertos == ["pt1", "pt2"] and m.accoes[-3:] == FIM, m.abertos

# atraso: sai da lista muito antes de acabar no ecra; ve-se ate ao fim
m = Mundo(lambda t: [PT] if t < 300 else [], duracao=3000).correr()
assert 3000 < m.t < 3600, m.t
assert not any("grandes momentos" in l for l in m.log)

# lista presa: o jogo acabou mas o site continua a mostra-lo
m = Mundo(lambda t: [PT]).correr()
assert m.abertos == ["pt"] and m.accoes[-3:] == FIM and m.t < 2000, (m.abertos, m.t)

# ainda em espera: nao conta como falta de jogos
m = Mundo(lambda t: [dict(PT, espera=True)] if t < 600 else [PT] if t < 900 else []).correr()
assert m.abertos == ["pt"], m.abertos

# um brasileiro acabado de comecar vale a espera, mas nao mais de 3 minutos; um de outro pais nao
m = Mundo(lambda t: [ELO, dict(BR, espera=t < 120)] if t < 600 else []).correr()
assert m.abertos[0] == "br", m.abertos
m = Mundo(lambda t: [ELO, dict(BR, espera=True)] if t < 600 else []).correr()
assert m.abertos == ["elo"] and any("quase a abrir" in l for l in m.log), m.abertos
m = Mundo(lambda t: [BR, dict(ELO, espera=True)] if t < 600 else []).correr()
assert m.abertos == ["br"] and not any("quase a abrir" in l for l in m.log[:3]), m.log[:5]
# com um brasileiro pronto, nao espera por outro brasileiro
m = Mundo(lambda t: [BR, dict(FALCAO, espera=True)] if t < 600 else []).correr()
assert m.abertos[0] == "br", m.abertos

# os dois jogadores em stream: so se nao houver mais nada, nem quase a abrir
m = Mundo(lambda t: [STREAM, ELO] if t < 600 else [STREAM] if t < 1500 else []).correr()
assert m.abertos == ["elo", "stream"], m.abertos
m = Mundo(lambda t: [STREAM, dict(ELO, espera=t < 120)] if t < 600 else []).correr()
assert m.abertos == ["elo"], m.abertos


# cla: ciclo de 2 jogos do cla e 1 da lista
class ClaFalso:
    """`plano(t)` da os ids dos jogos do cla; "?x" ainda nao abriu; None: o site nao respondeu."""
    def __init__(self, m, plano): self.m, self.plano = m, plano

    def jogos(self):
        nomes = self.plano(self.m.t)
        return None if nomes is None else [
            (dict(G("cla " + n.strip("?"), dict(J(n.strip("?"), "", 900, 1), cla=True), J("Alto" + n.strip("?"), "pt", 2000, 2)), espera=n[0] == "?"),
             "aoe2de://1/" + n.strip("?")) for n in nomes]


def com_cla(plano, plano_cla, fim=9000):
    m = Mundo(lambda t: plano(t) if t < fim else [])
    return m.correr(cla=ClaFalso(m, lambda t: plano_cla(t) if t < fim else []))


varios = [dict(ELO, id=f"e{i}") for i in range(20)]
m = com_cla(lambda t: varios, lambda t: ["c1", "c2", "c3", "c4", "c5"], 12000)
assert m.abertos[:7] == ["c1", "c2", "e0", "c3", "c4", "e1", "c5"], m.abertos
assert m.abertos[7:9] == ["e2", "e3"], m.abertos  # o cla ficou sem jogos: segue a lista
assert "c1 vs Altoc1" in m.texto, m.texto  # segue o membro do cla, mesmo com um portugues do outro lado
# a lista esta vazia na vez dela: continua com o cla
m = com_cla(lambda t: [], lambda t: ["c1", "c2", "c3"])
assert m.abertos == ["c1", "c2", "c3"] and m.accoes[-3:] == FIM, m.abertos
# um jogo do cla quase a abrir vale a espera, mas nao mais de 3 minutos
m = com_cla(lambda t: [ELO], lambda t: ["?c1"] if t < 100 else ["c1"])
assert m.abertos == ["c1", "elo"], m.abertos
m = com_cla(lambda t: [ELO], lambda t: ["?c1"])
assert m.abertos == ["elo"], m.abertos
# um jogo do cla que nao abre: passa a outro; o site do cla em baixo: segue a lista e avisa uma vez
m = Mundo(lambda t: [ELO] if t < 3000 else [], abre=("elo",))
m.correr(cla=ClaFalso(m, lambda t: ["c1"] if t < 3000 else []))
assert m.abertos == ["c1", "elo"], m.abertos
m = com_cla(lambda t: varios[:3], lambda t: None)
assert m.abertos == ["e0", "e1", "e2"] and sum("jogos do cla" in l for l in m.log) <= 2, (m.abertos, m.log)

# favoritos: passam a frente do cla e da lista, sem mexer no ciclo do cla
m = Mundo(lambda t: varios if t < 9000 else [])
m.correr(cla=ClaFalso(m, lambda t: ["c1", "c2", "c3", "c4"] if t < 9000 else []),
         favoritos=ClaFalso(m, lambda t: ["f1"] if 500 < t < 9000 else []))
assert m.abertos[:6] == ["c1", "f1", "c2", "e0", "c3", "c4"], m.abertos
m = Mundo(lambda t: varios[:1] if t < 3000 else [])
m.correr(favoritos=ClaFalso(m, lambda t: None))  # sem resposta do site: segue a lista
assert m.abertos == ["e0"], m.abertos

# cartao de apoio: aparece com o jogo no ar, sai aos 8 minutos do relogio e volta quando o jogo termina
ler = ecras.relogio
for minuto, acaba, vezes in ((3.5, 900, 3), (12, 900, 1), (None, 900, 1), (3.5, 60, 3)):
    m = Mundo(lambda t: [PT] if t < 600 else [], duracao=acaba)
    ecras.relogio = lambda img, area: None if minuto is None else int(minuto * 60 + 2 * (m.t - m.desde))
    m.correr(apoio="Apoio QR")
    ecras.relogio = ler
    assert [v for v, _ in m.cartao] == [True, False, True][:vezes] and m.accoes[-3:] == FIM, (m.cartao, m.log)
    assert m.rodapes == [t for v, t in m.cartao if v], (m.rodapes, m.cartao)  # corre cada vez que o cartao aparece, e so ai
    if vezes == 3:
        assert abs(m.cartao[1][1] - m.desde - 135) < 15, (m.cartao, m.desde)
# entre dois jogos fica no ecra; se o seguinte ja vai a meio, ou nao se le o relogio dele, sai
for segundo, cartao in ((210, [True, False, True, False, True]), (900, [True, False, True, False, True]), (None, [True, False, True, False, True])):
    m = Mundo(lambda t: [PT] if t < 600 else [ELO] if t < 1800 else [])
    ecras.relogio = lambda img, area: (None if segundo is None and m.jogo == 2 else int((segundo if m.jogo == 2 else 210) + 2 * (m.t - m.desde)))
    m.correr(apoio="Apoio QR")
    ecras.relogio = ler
    assert m.abertos == ["pt", "elo"] and [v for v, _ in m.cartao] == cartao, (segundo, m.cartao, m.log)
    if segundo != 210:
        assert m.cartao[3][1] - m.desde < 95, (segundo, m.cartao, m.desde)
# o cartao head to head: aos 5 minutos do relogio, uma vez por jogo, com o de apoio fora do ecra; a fala do cao vai com ele
class Busca:
    """Os numeros chegam `demora` segundos depois de o jogo ser escolhido."""
    todas, demora, erro = [], 20, None
    def __init__(self, partida, estilos, jogos):
        assert jogos == 20
        self.partida, self.parada, self.desde = partida, False, None
        Busca.todas.append(self)
    def comecar(self):
        self.desde = m.t
        return self
    def parar(self): self.parada = True
    def cores(self): return [1, 2]
    def resumo(self): return "20 de A e 20 de B"
    def cartao(self, esquerda):
        if self.erro == "estraga":
            raise ValueError("estragado")
        p = lambda n: dict(nome=n, estilo=None)
        return dict(a=p("A"), b=p("B"), vitorias=[3, 2]) if m.t - self.desde >= self.demora else None
verdadeiro, autostream.confronto.Confronto = autostream.confronto.Confronto, Busca
for demora, comeca, fonte, erro, quando in ((20, 0, True, None, 90), (200, 0, True, None, 140), (9999, 0, True, None, None), (20, 900, True, None, None),
                                             (20, 0, False, None, 90), (20, 0, True, "estraga", None)):
    Busca.todas, Busca.demora, Busca.erro = [], demora, erro
    jogos = ["pt", "elo"] if demora == 20 and quando and fonte else ["pt"]  # dois jogos so no caso normal: demora
    m = Mundo(lambda t: [PT, ELO][:len(jogos)] if t < 750 * len(jogos) else [])
    m.tem_h2h = fonte
    ecras.relogio = lambda img, area: int(comeca + 2 * (m.t - m.desde))
    m.correr(apoio="Apoio QR", estilos=object())
    ecras.relogio = ler
    assert m.abertos == jogos and m.accoes[-3:] == FIM and [b.partida for b in Busca.todas] == jogos and all(b.parada for b in Busca.todas), (demora, comeca, m.abertos, m.accoes[-4:], [b.partida for b in Busca.todas], m.log[:25])
    assert len(m.confrontos) == (len(jogos) if quando else 0), (m.confrontos, m.log)
    vezes = m.reaccoes.count("head_to_head")
    assert vezes == (len(jogos) if quando and fonte else 0), m.reaccoes
    assert sum("ead to head" in l for l in m.log) == len(jogos), m.log
    if quando:
        t = m.confrontos[0][0]
        assert abs(t - m.cartao[0][1] - quando) < 30 and t <= m.cartao[1][1] + 1, (t, m.cartao)  # aos 5 minutos a 2X, ou quando os numeros chegam
        assert [v for v, _ in m.cartao[:4]] == [True, False, True, False] and (11 <= m.cartao[2][1] - t < 25 or not fonte), (t, m.cartao)
        assert m.rodapes == [x for v, x in m.cartao if v]
# sem o cartao de apoio, sem o cao e com a busca a rebentar
Busca.todas, Busca.demora, Busca.erro = [], 20, None
m = Mundo(lambda t: [PT] if t < 600 else [])
ecras.relogio = lambda img, area: int(2 * (m.t - m.desde))
m.correr(estilos=object())
assert len(m.confrontos) == 1 and not m.cartao
autostream.confronto.Confronto = None
m = Mundo(lambda t: [PT] if t < 600 else [])
m.correr(estilos=object())
ecras.relogio = ler
assert m.abertos == ["pt"] and not m.confrontos and any("Nao consegui procurar os numeros" in l for l in m.log) and m.accoes[-3:] == FIM
autostream.confronto.Confronto = verdadeiro
# o OBS recusa mostrar o cartao: a live continua sem ele
m = Mundo(lambda t: [PT, ELO] if t < 1800 else [])
def recusa(*a): raise RuntimeError("fonte apagada")
m.mostrar_apoio = recusa
ecras.relogio = lambda img, area: int(210 + 2 * (m.t - m.desde))
m.correr(apoio="Apoio QR")
ecras.relogio = ler
assert m.abertos == ["pt", "elo"] and sum("cartao" in l for l in m.log) == 1 and not m.rodapes, m.log
# sem o rodape no OBS, o cartao aparece e sai na mesma
m = Mundo(lambda t: [PT, ELO] if t < 1800 else [])
m.correr_rodape = recusa
ecras.relogio = lambda img, area: int(210 + 2 * (m.t - m.desde))
m.correr(apoio="Apoio QR")
ecras.relogio = ler
assert m.abertos == ["pt", "elo"] and len(m.cartao) > 2 and sum("rodape" in l for l in m.log) == 1, (m.cartao, m.log)


def com_relogio(texto):
    """O relogio do CaptureAge, com as medidas do verdadeiro."""
    img = Image.new("RGB", (2560, 1440), (120, 110, 70))
    x = 1190 + {4: 70, 5: 63}[len(texto)]
    for c in texto:
        if c == ":":
            for y in (18, 27):
                ImageDraw.Draw(img).rectangle([x, 155 + y, x + 3, 159 + y], fill=(230, 230, 230))
            x += 6
            continue
        for n in range(96):
            if ecras._ALGARISMOS[c] >> (95 - n) & 1:
                ImageDraw.Draw(img).rectangle([x + n % 8, 155 + 14 + n // 8 * 1.6, x + n % 8, 155 + 14 + n // 8 * 1.6 + 1.6], fill=(230, 230, 230))
        x += 12
    return img


for texto, segundos in (("3:46", 226), ("7:59", 479), ("12:08", 728)):
    assert ecras.relogio(com_relogio(texto)) == segundos, texto
    assert ecras.relogio(com_relogio(texto).resize((1920, 1080), Image.LANCZOS)) == segundos, texto
assert ecras.relogio(Image.new("RGB", (2560, 1440), AREIA)) is ecras.relogio(Image.new("RGB", (1920, 1080), AREIA)) is None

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

# o OBS deixa de responder a meio de um jogo: nao se larga o jogo por isso
m = Mundo(lambda t: [PT, ELO] if t < 2000 else [], duracao=1000)
def sem_resposta():
    if 400 < m.t < 600:
        raise RuntimeError("OBS fechado")
    return Mundo.em_directo(m)
m.em_directo = sem_resposta
m.correr()
assert m.abertos == ["pt", "elo"] and not any("Erro (" in l for l in m.log), m.log
assert sum("O OBS nao respondeu" in l for l in m.log) == sum("ja responde" in l for l in m.log) == 1, m.log

# a primeira comparacao do ecra com o OBS falha: volta a tentar, em vez de ler o jogo todo pelo OBS
m = Mundo(lambda t: [PT] if t < 900 else [])
fotografa, comeco = m.jan.fotografar, []
def outra_imagem(n):
    img = fotografa(n)
    if n == "c" and CENA in m.accoes:
        comeco.append(m.t)
        if m.t < comeco[0] + 10:
            return Image.new("RGB", (1280, 720), (40, 90, 40))
    return img
m.jan.fotografar = outra_imagem
m.correr()
assert [l for l in m.log if "Minimapa lido" in l] == ["Minimapa lido pelo OBS.", "Minimapa lido do ecra."] and m.do_ecra > 100, m.log

# outra janela tapa o CaptureAge: volta a frente em segundos, mesmo com alguem ao PC
m = Mundo(lambda t: [PT] if t < 900 else [])
trazidos, tapado = [], []
def sempre_atras(n):
    if n == "c" and 400 < m.t and not tapado:
        tapado.append(m.t)
        m.frente = False
    return m.frente
def trazer(n):
    trazidos.append(m.t)
    return Mundo.trazer(m, n)
m.jan.a_frente, m.jan.trazer = sempre_atras, trazer
m.correr()
assert tapado and any(0 <= t - tapado[0] < 10 for t in trazidos), (tapado, trazidos)
assert m.do_ecra > 100, "devia ler o minimapa do ecra"

# o Windows recusa sempre: regista a falha, nao para o programa
m = Mundo(lambda t: [PT] if t < 900 else [])
m.jan.a_frente = lambda n: False
m.jan.trazer = lambda n: n == "j"
m.correr()
assert any("Nao consegui trazer" in l for l in m.log) and m.accoes[-1] == "PARAR"

# pausa (Ctrl+Alt+P): nao clica nem traz janelas; retoma pela tecla ou ao fim de 10 min sem uso
for fim_pausa in (600, None):
    m = Mundo(lambda t: [PT] if t < 3000 else [], duracao=2500)
    m.uso = 400
    m.pausado = lambda m=m, f=fim_pausa: 400 < m.t < (f or 1e9)
    trazer_base, trazidos = m.jan.trazer, []
    m.jan.trazer = lambda n, m=m, b=trazer_base, l=trazidos: l.append(m.t) or b(n)
    m.correr()
    acaba = fim_pausa or 1000
    assert not [t for t, _, _ in m.cliques if 402 < t < acaba] and not [t for t in trazidos if 402 < t < acaba]
    assert any(t > acaba for t, _, _ in m.cliques) and any("Retomado" in l for l in m.log)

# o jogo pisca um ecra que nao e o menu: nao conta como partida aberta; uma leitura falhada nao a desfaz
m = Mundo(lambda t: [PT] if t < 600 else [])
leituras = []
def fotografar(n):
    if n == "j" and m.abertos:
        leituras.append(1)
        if len(leituras) == 1:
            raise OSError("ecra a mudar")
    return Mundo.fotografar(m, n)
m.jan.fotografar = fotografar
m.correr()
assert m.abertos == ["pt"], m.abertos

# so ha jogos que nao servem: conta como falta de jogos
m = Mundo(lambda t: [PT_FFA]).correr()
assert m.abertos == [] and "INICIAR" not in m.accoes and "PARAR" not in m.accoes, m.accoes

# CaptureAge fechado: o programa abre-o uma vez e tra-lo para a frente
m = Mundo(lambda t: [PT] if t < 600 else [])
m.ca_aberto = m.frente = False
m.correr()
assert len(m.programas) == 1 and m.programas[0].endswith("CaptureAge.exe") and m.abertos == ["pt"] and m.trazidos

# o CaptureAge fecha-se enquanto se espera pela partida: volta a abri-lo
m = Mundo(lambda t: [PT] if t < 600 else [])
m.imagem = lambda m=m: Mundo.imagem(m) if m.ca_aberto else Image.new("RGB", (1280, 720))
trazer_ca, fechou = m.jan.trazer, []
def fecha_se(n):
    if n == "c" and m.abertos and not fechou:
        fechou.append(m.t)
        m.ca_aberto = False
    return m.ca_aberto and trazer_ca(n) if n == "c" else trazer_ca(n)
m.jan.trazer = fecha_se
m.correr()
assert fechou and len(m.programas) == 1 and m.abertos == ["pt"] and CENA in m.accoes, (m.programas, m.abertos, m.log)

# a partida nao aparece em 10 s: refresh e nova tentativa; a terceira falha passa a outro jogo (jogo fechado ou no menu)
for aberto in (False, True):
    for falhas, esperado in ((2, ["pt"] * 3), (3, ["pt"] * 3 + ["elo"])):
        m = Mundo(lambda t: [PT, ELO] if t < 600 else [])
        m.jogo_aberto, m.ignora = aberto, falhas
        m.correr()
        assert m.abertos[:len(esperado)] == esperado and sum("nao apareceu" in l for l in m.log) == falhas, (m.abertos, m.log)

# comeca a meio de outra partida: sai dela ate ao menu principal antes de abrir o link
m = Mundo(lambda t: [PT] if t < 600 else [])
m.ecra = ecras.OUTRO
m.correr()
assert m.abertos == ["pt"], m.abertos
# a partida anterior acabou: "The game is over"
m = Mundo(lambda t: [PT] if t < 600 else [])
m.ecra = ecras.FIM
m.correr()
assert m.abertos == ["pt"], m.abertos
# a partida ja acabou: "Unable to find match", logo ou depois de procurar. Fecha o aviso e passa a outra em segundos
for demora in (0, 12):
    m = Mundo(lambda t: [PT, ELO] if t < 900 else [])
    m.mortas, m.demora = ("pt",), demora
    m.correr()
    assert m.abertos[:3] == ["pt", "pt", "elo"] and m.abertos.count("pt") <= 4 and m.accoes[-3:] == FIM, (m.abertos, m.log)
    assert m.desde < 120, m.desde
# muitas partidas acabadas de seguida nao fecham a live
acabadas = [G(f"x{i}", J(f"X{i}", "", 2900 - i, 1), J(f"Y{i}", "", 2000, 2)) for i in range(7)]
m = Mundo(lambda t: acabadas + [G("viva", J("V", "", 1500, 1), J("W", "", 1400, 2))] if t < 1200 else [])
m.mortas = tuple(j["id"] for j in acabadas)
m.correr()
assert "viva" in m.abertos and "DESCRICAO" in m.accoes, (m.abertos, m.log)
# so ha partidas acabadas: a live fecha em vez de ficar as voltas
m = Mundo(lambda t: acabadas[:2])
m.mortas = ("x0", "x1")
m.correr()
assert m.accoes[-1] == "PARAR" and len(m.abertos) == 8, (m.abertos, m.accoes)

# o CaptureAge mostra o resultado: 5 s em cada ecra das estatisticas, volta ao mapa e passa ao jogo seguinte.
# As estatisticas deixam ligada a barra de timeline, que se desliga antes do jogo seguinte.
# `acaba`: pediu para terminar no fim deste jogo; as estatisticas passam na mesma e nao ha jogo seguinte
# `abre`: em que clique o botao Statistics funciona, ou 0 se nunca; `fecha`: quantos cliques em "Return to Map" se perdem
for abre, perdidos, acaba in ((1, 0, False), (2, 1, False), (1, 4, False), (0, 0, False), (1, 0, True)):
    m = Mundo(lambda t: [PT, ELO] if t < 1500 else [], duracao=5000)
    if acaba:
        pedir_no_fim(m, 300)
    imagem, clicar, visto, aberto, falhas, barra = m.imagem, m.clicar, [], [], [perdidos], []
    def com_resultado(*a, **k):
        img = imagem(*a, **k)
        if aberto:
            return estatisticas(img)
        img = resultado(img) if len(m.abertos) == 1 and m.t > 500 else img
        return timeline(img) if barra else img
    def nos_botoes(n, x, y):
        assert (x, y) != ecras.VELOCIDADE_2X  # com a barra ligada, voltava atras no jogo
        if n == "c" and (x, y) == ecras.BOTAO_TIMELINE:
            barra.clear() if barra else barra.append(1)
            return True
        if n == "c" and aberto:
            visto.append((onde(x, y), m.t))
            if visto[-1][0] == "mapa":
                falhas[0] -= 1
                if falhas[0] < 0:
                    aberto.clear()
        elif n == "c" and x == ecras.BOTAO_ESTATISTICAS:
            assert .607 < y < .642
            visto.append(("Statistics", m.t))
            if abre == len(visto):
                aberto.append(1)
                barra.append(1)
        return clicar(n, x, y)
    m.imagem, m.jan.clicar = com_resultado, nos_botoes
    m.correr()
    nomes = [n for n, _ in visto]
    assert (m.abertos == ["pt"] and m.accoes[-3:] == FIM if acaba else m.abertos[:2] == ["pt", "elo"]) and any("resultado" in l for l in m.log), (m.abertos, m.log)
    assert nomes == (["Statistics"] * abre + ["APM", "Society", "Military"] + ["mapa"] * (perdidos + 1) if abre else ["Statistics"] * 3), nomes
    assert not barra and sum("timeline" in l for l in m.log) == bool(abre), m.log
    assert not aberto and any("nao apareceram" in l for l in m.log) is not bool(abre)
    if abre:
        tempos = [t for _, t in visto[:5]]
        assert all(5 <= b - a < 6.5 for a, b in zip(tempos, tempos[1:])), tempos
# a barra de timeline ligada a meio de um jogo: desliga-a; se nao conseguir, segue sem carregar no 2X
for funciona in (True, False):
    m = Mundo(lambda t: [PT] if t < 600 else [])
    imagem, clicar, barra, cliques = m.imagem, m.clicar, [1], []
    def com_barra(*a, **k):
        img = imagem(*a, **k)
        return timeline(img) if barra and m.t > 200 else img
    def desligar(n, x, y):
        assert (x, y) != ecras.VELOCIDADE_2X
        if (x, y) == ecras.BOTAO_TIMELINE:
            cliques.append(m.t)
            if funciona:
                barra.clear()
            return True
        return clicar(n, x, y)
    m.imagem, m.jan.clicar = com_barra, desligar
    m.correr()
    assert len(cliques) == (1 if funciona else 3) and m.abertos == ["pt"] and m.accoes[-3:] == FIM, (cliques, m.abertos, m.log)
# o ecra deixa de se poder ler a meio das estatisticas: segue para o jogo seguinte
m = Mundo(lambda t: [PT, ELO] if t < 1500 else [], duracao=5000)
imagem, clicar, partido = m.imagem, m.clicar, []
def parte_se(*a, **k):
    if partido and m.t < partido[0] + 20:
        raise RuntimeError("sem ecra")
    img = imagem(*a, **k)
    return resultado(img) if len(m.abertos) == 1 and m.t > 500 else img
def abrir_e_partir(n, x, y):
    if n == "c" and x == ecras.BOTAO_ESTATISTICAS:
        partido.append(m.t)
    return clicar(n, x, y)
m.imagem, m.jan.clicar = parte_se, abrir_e_partir
m.correr()
assert m.abertos[:2] == ["pt", "elo"] and any("interrompidas" in l for l in m.log), (m.abertos, m.log)
# o CaptureAge arranca a 9.5X: carrega em 2X uma vez e segue
m = Mundo(lambda t: [PT] if t < 900 else [])
imagem, clicar, travou = m.imagem, m.clicar, []
def a_acelerar(*a, **k):
    img = imagem(*a, **k)
    if not travou:
        d, (w, h) = ImageDraw.Draw(img), img.size
        d.rectangle([.4152 * w, .983 * h, .428 * w, .993 * h], fill=(230, 230, 230))
    return img
def travar(n, x, y):
    if (x, y) == ecras.VELOCIDADE_2X:
        travou.append(m.t)
        antes_da_cena.append(CENA not in m.accoes)
    return clicar(n, x, y)
antes_da_cena = []
m.imagem, m.jan.clicar = a_acelerar, travar
m.correr()
assert len(travou) == 1 and antes_da_cena == [True] and m.accoes[-3:] == FIM, travou
# nao consegue sair: desiste sem clicar as cegas e sem comecar a live
m = Mundo(lambda t: [PT, ELO])
m.ecra, m.preso, m.fecha = ecras.OUTRO, True, False
m.correr()
assert len(m.fechos) == 1, m.fechos  # nao anda a tentar fecha-lo em ciclo
assert m.abertos == [] and CENA not in m.accoes and m.accoes[-1] == "PARAR" and any("menu principal" in l for l in m.log), m.log

# o jogo fica preso a meio da live (caiu a internet a 30/12): fecha-o, abre-o de novo e a live continua
def prender(arranca):
    m = Mundo(lambda t: [PT] if t < 600 else [ELO] if t < 2600 else [], duracao=700)
    m.arranca, passo = arranca, m.dormir
    def dormir(s):
        passo(s)
        if m.t > 500 and not m.fechos:
            m.ecra, m.preso = ecras.OUTRO, True
    m.dormir = dormir
    return m.correr()
m = prender(ecras.MENU)
assert len(m.fechos) == 1 and m.abertos == ["pt", "elo", "elo"] and m.accoes[-3:] == FIM, (m.abertos, m.log[-12:])
assert any("voltou ao menu principal" in l for l in m.log) and m.jogo == 2
m = prender(ecras.OUTRO)  # parado na apresentacao: o Esc tira-o de la
assert len(m.fechos) == 1 and m.jogo == 2 and m.accoes[-3:] == FIM, m.log[-12:]

# terminar.bat ou Ctrl+Alt+T: fecha a live com cena, descricao e so depois para; a meio de um jogo, sem jogos ou em pausa
def pedir(m, quando, vezes=(0,)):
    """Faz o pedido aos `quando` segundos, e outra vez `vezes` segundos depois."""
    faltam, dormir = [quando + v for v in vezes], m.dormir
    def espera(s):
        dormir(s)
        if faltam and m.t >= faltam[0]:
            faltam.pop(0)
            camara.TERMINAR.write_text("")
    m.dormir = espera
    return m
for plano, pausado, vezes in ((lambda t: [PT], False, (0, 5)), (lambda t: [PT] if t < 10 else [], False, (0,)), (lambda t: [PT], True, (0,))):
    m = pedir(Mundo(plano, duracao=900 if plano(99) else 60), 300, vezes)
    if pausado:
        m.uso, m.pausado = 1e9, lambda m=m: m.t > 200
    horas = {}
    m.cena = lambda n, m=m, h=horas: (h.setdefault(n, m.t), Mundo.cena(m, n))
    m.correr()
    assert m.accoes[-3:] == FIM and m.abertos == ["pt"] and horas["Stream Ended"] - 300 < 5, (m.accoes, horas, m.log[-6:])
    assert "Greed vs X" in m.texto and not m.pausado() and m.log[-1] == "Live terminada.", m.log[-6:]
    camara.TERMINAR.unlink(missing_ok=True)
# antes de a live comecar, ou num ensaio: nada se inicia, nada se publica
m = pedir(Mundo(lambda t: []), 30).correr()
assert not {"INICIAR", "DESCRICAO", "PARAR"} & set(m.accoes), m.accoes
m = pedir(Mundo(lambda t: [PT]), 300).correr(ensaio=True)
assert m.accoes[-2:] == ["Stream Ended", "PREENCHER"], m.accoes

# terminar-no-fim.bat ou Ctrl+Alt+F: o jogo em curso acaba, passam as estatisticas, e so entao fecha, sem outro jogo
for quando in ((300,), (300, 320, 500)):
    m = pedir_no_fim(Mundo(lambda t: [PT] if t < 600 else [ELO], duracao=900), *quando)
    horas = {}
    m.cena = lambda n, m=m, h=horas: (h.setdefault(n, m.t), Mundo.cena(m, n))
    m.correr()
    assert m.abertos == ["pt"] and m.accoes[-3:] == FIM and horas["Stream Ended"] > 900, (m.abertos, m.accoes, horas)
    assert sum("Pedido recebido" in l for l in m.log) == 1 and m.log[-1] == "Live terminada.", m.log[-8:]
    assert not autostream.ACABAR.exists()
# sem jogo em curso (a espera de jogos): fecha logo
m = pedir_no_fim(Mundo(lambda t: [PT] if t < 10 else [], duracao=60), 200)
horas = {}
m.cena = lambda n: (horas.setdefault(n, m.t), Mundo.cena(m, n))
m.correr()
assert m.accoes[-3:] == FIM and horas["Stream Ended"] - 200 < 5, (horas, m.log[-6:])
# pediu no fim e depois quis fechar ja
m = pedir(pedir_no_fim(Mundo(lambda t: [PT], duracao=900), 200), 300)
horas = {}
m.cena = lambda n: (horas.setdefault(n, m.t), Mundo.cena(m, n))
m.correr()
assert m.accoes[-3:] == FIM and horas["Stream Ended"] - 300 < 5 and not autostream.ACABAR.exists(), horas
# antes de a live comecar: nao a inicia
m = pedir_no_fim(Mundo(lambda t: []), 30).correr()
assert not {"INICIAR", "DESCRICAO", "PARAR"} & set(m.accoes), m.accoes
# num ensaio
m = pedir_no_fim(Mundo(lambda t: [PT] if t < 600 else [ELO], duracao=900), 300).correr(ensaio=True)
assert m.abertos == ["pt"] and m.accoes[-2:] == ["Stream Ended", "PREENCHER"], m.accoes
# o .bat: sem programa nao pede nada; com ele, espera pela resposta; sem resposta, retira o pedido
class Janelas:
    def __init__(self, sozinho): self.unico = lambda: sozinho
for sozinho, resposta, espera in ((True, None, 0), (False, "visto", 4), (False, "fecha", 4), (False, None, 90)):
    passados, tempo = [], autostream.time.sleep
    def dormir(s):
        passados.append(s)
        if len(passados) == 4 and resposta:
            autostream.ACABAR.write_text("visto") if resposta == "visto" else autostream.ACABAR.unlink()
    autostream.time.sleep = dormir
    try:
        autostream.acabar_por_fora(Janelas(sozinho))
    finally:
        autostream.time.sleep = tempo
    assert len(passados) == espera and autostream.ACABAR.exists() == (resposta == "visto"), (resposta, passados)
    autostream.ACABAR.unlink(missing_ok=True)

# terminar.bat com o programa a correr: so deixa o pedido; sem ele, fecha a live a partir dos registos
class Outro:
    def __init__(self, m): self.m, self.passos = m, []
    def OBS(self, cfg): return self.m
def por_fora(sozinho, vivo, responde=True):
    m, tempo = Mundo(lambda t: []), autostream.time.sleep
    m.vivo, m.jan.unico, passos = vivo, lambda: sozinho, []
    m.silenciar, m.repor_som = lambda: passos.append("mudo"), lambda: passos.append("som")
    def dormir(s):
        m.t += s
        if not sozinho and responde and m.t > 3:
            camara.TERMINAR.unlink(missing_ok=True)
    painel, realizador, em_curso = autostream.restream.Painel, autostream.Realizador, registo.desde
    autostream.time.sleep, autostream.restream.Painel = dormir, lambda *a, **k: m
    autostream.Realizador = lambda *a, **k: realizador(*a, dormir=dormir, agora=lambda: m.t, **k)
    registo.desde = lambda *a: [(autostream.time.time(), "x", PT, True)]
    autostream.log = camara.log = m.log.append
    try:
        cfg = autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))
        autostream.terminar_por_fora(cfg, m.jan, Outro(m))
    finally:
        autostream.time.sleep, autostream.restream.Painel, autostream.Realizador, registo.desde = tempo, painel, realizador, em_curso
    assert not camara.TERMINAR.exists()
    return m, passos
m, passos = por_fora(True, True)
assert m.accoes == FIM and "Greed vs X" in m.texto and passos == ["mudo", "som"] and m.log[-1] == "Live terminada.", (m.accoes, m.log)
m, passos = por_fora(True, False)
assert m.accoes == passos == [] and m.log == ["Nao ha nenhuma live no ar."], m.log
for responde in (True, False):
    m, passos = por_fora(False, True, responde)
    assert m.accoes == passos == [] and (m.t < 6 if responde else m.t == 90), m.t

# ensaio: nunca inicia nem para a live
m = Mundo(lambda t: [PT] if t < 600 else []).correr(ensaio=True)
assert m.accoes == [INICIO, CENA, "Stream Ended", "PREENCHER"], m.accoes

# a ligacao cai mesmo antes do fim: espera que volte antes de parar
m = Mundo(lambda t: [PT] if t < 600 else [])
paragens, parar = [], m.parar
m.a_religar = lambda: "Stream Ended" in m.accoes and m.t < fim_da_queda[0]
fim_da_queda = [0]
def cena(n):
    if n == "Stream Ended":
        fim_da_queda[0] = m.t + 40
    m.accoes.append(n)
    m.no_obs = n
def ao_parar():
    paragens.append(m.t)
    parar()
m.cena, m.parar = cena, ao_parar
m.correr()
# a queda deita fora o atraso: o publico precisa de mais 20 s ate voltar a ver, e depois 30 s de cena de fim
assert len(paragens) == 1 and paragens[0] >= fim_da_queda[0] + 49 and m.log[-1] == "Live terminada.", (paragens, m.log[-3:])
# com e sem atraso no OBS, o publico ve "Stream Ended" pelo menos 30 s antes de a live parar
for atraso in (0, 20):
    m = Mundo(lambda t: [PT] if t < 600 else [])
    horas = {}
    m.atraso = lambda a=atraso: a
    m.cena = lambda n, m=m, h=horas: (h.setdefault(n, m.t), Mundo.cena(m, n))
    m.parar = lambda m=m, h=horas: (h.setdefault("PARAR", m.t), Mundo.parar(m))
    m.correr()
    assert 30 <= horas["PARAR"] - horas["Stream Ended"] - atraso <= 35, horas
# a ligacao nunca volta: nao fica preso para sempre
m = Mundo(lambda t: [PT] if t < 600 else [])
m.a_religar = lambda: "Stream Ended" in m.accoes
m.correr()
assert m.accoes[-1] == "PARAR" and any("nao estabilizou" in l for l in m.log), m.log[-3:]
# o OBS diz que ja nao ha live (501), mas continua a mostra-la activa: nao insiste
m = Mundo(lambda t: [PT] if t < 600 else [])
class Erro501(Exception):
    code = 501
pedidos = []
def recusa():
    pedidos.append(m.t)
    if len(pedidos) > 1:
        raise Erro501("Request StopStream returned code 501.")
m.parar = recusa
m.correr()
assert len(pedidos) == 2 and "reinicie-o" in m.log[-1], m.log[-3:]

# maximo de jogos: para depois desse, mesmo havendo mais
m = Mundo(lambda t: [PT, ELO])
m.maximo = 1
m.correr()
assert m.abertos == ["pt"] and m.accoes[-3:] == FIM, (m.abertos, m.accoes)

# o OBS muda de cena sozinho (Automatic Scene Switcher): "Starting soon" e "Stream Ended" sao repostas logo
m = Mundo(lambda t: [PT] if t < 600 else [])
abrir, religar, trocas = m.abrir, m.a_religar, []
def abrir_e_trocar(alvo):
    abrir(alvo)
    trocas.append(m.no_obs)
    m.no_obs = "AoE2DE NO CAM"
def religar_e_trocar():
    if m.no_obs == "Stream Ended" and len(trocas) == 1:
        trocas.append(m.no_obs)
        m.no_obs = CENA
        return True
    return False
m.abrir, m.a_religar = abrir_e_trocar, religar_e_trocar
m.correr()
assert trocas == [INICIO, "Stream Ended"] and m.accoes[:4] == [INICIO, "INICIAR", INICIO, CENA], m.accoes
assert m.no_obs == "Stream Ended" and sum("repus" in l for l in m.log) == 2, m.log

# a ligacao cai duas vezes a meio de um jogo: conta-as uma vez cada e continua
m = Mundo(lambda t: [PT] if t < 900 else [])
m.a_religar = lambda: 300 < m.t < 330 or 500 < m.t < 520
m.correr()
assert any("caiu 2 vezes" in l for l in m.log) and m.abertos == ["pt"] and m.accoes[-3:] == FIM, m.log

# cada escolha fica registada com todos os jogos que o site mostrava
escolhas = [autostream.json.loads(l) for l in (registo.PASTA / "escolhas.jsonl").read_text(encoding="utf-8").splitlines()]
assert escolhas[0]["escolhido"] == "pt" and [j["id"] for j in escolhas[0]["lista"]] == ["elo", "pt"]
assert escolhas[1]["escolhido"] == "elo"

# o programa parou a meio e volta a pegar na mesma live: os jogos anteriores continuam na descricao
antes = Path(tempfile.mkdtemp())
def ja_visto(hora, jogo, endereco, modo):
    r = registo.Registo(jogo, endereco, autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8")), antes, lambda: hora)
    r.decisao(modo, None, None, [], [], {}, lambda: Image.new("RGB", (9, 9)))
ja_visto(900_000, KASVA, "aoe2de://1/velho", "fim do jogo")   # antes desta live: fica de fora
ja_visto(1_000_100, MONOZ, "aoe2de://1/monoz", "fim do jogo")
ja_visto(1_001_000, FALCAO, "aoe2de://1/falcao", "ataque")    # interrompido a meio
(antes / "2099-01-01_000000_estragado").mkdir()
(antes / "2099-01-01_000000_estragado" / "jogo.json").write_text("{", encoding="utf-8")
m = Mundo(lambda t: [])
m.segundos_no_ar = lambda: 2000
autostream.log = camara.log = m.log.append
r = autostream.Realizador(autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8")), m, m, m.jan, m.abrir, m)
r.retomar_live(antes, lambda: 1_002_000)
assert r.historico == [(100, "Monoz vs Chart", "Arabia"), (1000, "Falcao vs ChossMx", "Arabia")], (r.historico, m.log)
assert r.feitos == {"aoe2de://1/monoz"}  # o interrompido ainda pode voltar a ser mostrado
assert round(r.segundos_na_live()) == 2000 and r.cla_seguidos == 0
# o OBS volta a contar do zero depois de uma queda: vale a hora guardada quando a live comecou
m.segundos_no_ar = lambda: 5
registo._guardar_live(dict(inicio=1_000_000, visto=1_001_000))
r2 = autostream.Realizador(r.cfg, m, m, m.jan, m.abrir, m, agora=lambda: 50)
r2.retomar_live(antes, lambda: 1_002_000)
assert r2.historico == r.historico and r2.segundos_na_live() == 2000, r2.historico
assert registo.live_em_curso(1_020_000) is None  # registo antigo: nao e esta live
registo.live_acabou()
assert registo.live_em_curso(1_002_000) is None

# uma live de 60 jogos em 20 horas: os registos dela ficam todos; so se apagam os de antes
muitos, cfg = Path(tempfile.mkdtemp()), autostream.json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))
agora = 1_798_000_000
for n in range(-30, 60):
    registo.Registo(PT, f"aoe2de://1/{n}", cfg, muitos, lambda: agora + n * 1200)
ficaram = registo.desde(0, muitos)
assert len(registo.desde(agora, muitos)) == 60 and 60 <= len(ficaram) <= 75, len(ficaram)

# config.json de uma versao antiga: o que falta vem do exemplo, o que la esta fica
camara.CONFIG = muitos / "config.json"
camara.CONFIG.write_text('{"cla": {"nome": ""}, "paises_prioritarios": ["ao"], "limites": {"jogos_maximos": 3}}', encoding="utf-8")
lida = camara.ler_config()
assert lida["cla"] == dict(cfg["cla"], nome="") and lida["paises_prioritarios"] == ["ao"] and lida["limites"] == dict(cfg["limites"], jogos_maximos=3)
assert lida["fim_do_jogo"] == cfg["fim_do_jogo"]
r.registar(FALCAO, "aoe2de://1/falcao")
r.registar(PT, "aoe2de://1/pt")
assert [n for _, n, _ in r.historico] == ["Monoz vs Chart", "Falcao vs ChossMx", "Greed vs X"], r.historico
print("ok")
