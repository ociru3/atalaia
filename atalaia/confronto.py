"""Os numeros do cartao head to head: quem ganhou mais vezes, a forma, a posicao na tabela e como cada um costuma jogar.

Vem da API publica do aoe2companion.com (gratuita, sem chave). A busca corre a parte, enquanto o jogo abre e comeca: a camara
nunca espera por ela, e o que nao chegar a tempo fica de fora do cartao. O estilo sai de regras simples, sem IA, a partir das
ordens gravadas em cada partida.

registos/estilos.json guarda o que ja se tirou de cada partida, para nao a descarregar outra vez.
"""
import gzip
import json
import os
import statistics
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from http.client import HTTPException
from itertools import zip_longest

from camara import VERSAO
from registo import PASTA

EVENTO = "moe-h2h"    # o que a pagina do cartao ouve
API = "https://data.aoe2companion.com/api/"
TABELA = "rm_1v1"
PASSO = 1.0           # segundos entre dois pedidos: o site pede uso moderado, e aceita 16 em 10 segundos
AO_MESMO_TEMPO = 3    # cada analise demora uns 3 segundos a chegar
MINIMO = 5            # partidas analisadas para se falar do estilo de alguem
REGRAS = 1            # mudar quando `abertura` mudar: deita fora o que se guardou com as antigas
GUARDADAS = 20000
ERROS = (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration)

# So se diz quando e mesmo habito: pelo menos 40% das partidas. Com o tempo da Castle cabe em 28 letras.
HABITO = .4
NOMES = dict(scouts="Scout rusher", archers="Archer opener", eagles="Eagle rusher", drush="Drush opener", maa="Men-at-arms",
             towers="Tower rusher", fast="Fast castler")
VARIADO = "All-rounder"
GRUPOS = {"Scout Cavalry": "scouts", "Camel Scout": "scouts", "Archer": "archers", "Skirmisher": "archers", "Slinger": "archers",
          "Eagle Scout": "eagles", "Champi Scout": "eagles"}
NAVAIS = {"Fishing Ship", "Galley", "Hulk", "Fire Galley", "Demolition Raft", "Transport Ship"}


def _segundos(tempo):
    h, m, s = tempo.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _ordens(jogador, lista):
    """[(segundos de jogo, nome)], uma por unidade, por ordem. Ha ordens sem nome: nao contam."""
    return sorted((_segundos(o["timestamp"]), o["unit"]) for o in jogador.get(lista) or [] if o.get("unit") for _ in range(min(o.get("amount") or 1, 50)))


def abertura(jogador):
    """(abertura, segundos ate a Castle) de um jogador numa partida; None no que nao se sabe. So contam ordens dadas: nem todas as unidades chegam a sair."""
    idades = {i["age"]: _segundos(i["timestamp"]) for i in jogador.get("uptimes") or []}
    feudal, castle = idades.get("feudal_age"), idades.get("castle_age")
    if feudal is None:
        return None, None  # acabou antes de haver abertura
    ate = castle or float("inf")
    unidades = [(t, u) for t, u in _ordens(jogador, "queuedUnits") if u != "Villager" and t < ate]
    if sum(u in NAVAIS for _, u in unidades) >= 3:
        return None, None  # num mapa de agua quem manda e o mapa
    cedo = sum(t < feudal and u == "Militia" for t, u in unidades)
    na_feudal = [(t, u) for t, u in unidades if t >= feudal]
    if castle and castle - feudal <= 390 and len(na_feudal) <= 3 and cedo < 2:
        return "fast", castle
    if cedo >= 2:
        maa = any(u == "Man-at-Arms" and t < feudal + 180 for t, u in _ordens(jogador, "queuedTechs"))
        return "maa" if maa else "drush", castle
    if sum(u == "Watch Tower" and t < feudal + 180 for t, u in _ordens(jogador, "queuedBuildings")) >= 2:
        return "towers", castle
    vistos = Counter()
    for _, u in unidades:  # a primeira de que pediu tres; os lanceiros sao defesa e nao contam
        grupo = GRUPOS.get(u)
        vistos[grupo] += 1
        if grupo and vistos[grupo] == 3:
            return grupo, castle
    return None, castle


def estilo(partidas):
    """"Scout rusher · Castle 21:30", de [(abertura, castle)], ou None se sao poucas."""
    aberturas, castles = [a for a, _ in partidas if a], [c for _, c in partidas if c]
    if len(aberturas) < MINIMO:
        return None
    nome, vezes = Counter(aberturas).most_common(1)[0]
    partes = [NOMES[nome] if vezes >= HABITO * len(aberturas) else VARIADO]
    if len(castles) >= MINIMO:
        meio = round(statistics.median(castles))
        partes.append(f"Castle {meio // 60}:{meio % 60:02}")
    return " · ".join(partes)


def buscar(caminho, **parametros):
    pedido = urllib.request.Request(API + caminho + ("?" + urllib.parse.urlencode(parametros) if parametros else ""),
                                    headers={"User-Agent": f"Atalaia/{VERSAO}", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(pedido, timeout=25) as r:
        dados = r.read()
    return json.loads(gzip.decompress(dados) if dados[:2] == b"\x1f\x8b" else dados)


class Estilos:
    """{partida: {jogador: [abertura, castle]}}, em disco. Uma partida sem analise fica vazia."""

    def __init__(self, pasta=PASTA):
        self.ficheiro, self.tranca = pasta / "estilos.json", threading.Lock()
        try:
            tudo = json.loads(self.ficheiro.read_text(encoding="utf-8"))
            self.partidas = tudo["partidas"] if tudo["regras"] == REGRAS and isinstance(tudo["partidas"], dict) else {}
        except (OSError, ValueError, KeyError, TypeError):
            self.partidas = {}

    def ler(self, partida):
        return self.partidas.get(str(partida))

    def juntar(self, partida, jogadores):
        with self.tranca:
            self.partidas[str(partida)] = jogadores

    def guardar(self):
        try:
            with self.tranca:
                for velha in list(self.partidas)[:-GUARDADAS]:
                    del self.partidas[velha]
                texto = json.dumps(dict(regras=REGRAS, partidas=self.partidas))
                self.ficheiro.parent.mkdir(parents=True, exist_ok=True)
                novo = self.ficheiro.with_suffix(".novo")
                novo.write_text(texto, encoding="utf-8")
                os.replace(novo, self.ficheiro)
        except OSError:
            pass


class Confronto:
    """Os numeros de uma partida. `comecar` volta logo; `cartao` da o que ja houver."""

    def __init__(self, partida, estilos, jogos=20, buscar=buscar, dormir=time.sleep, agora=time.monotonic):
        self.partida, self.estilos, self.jogos, self._buscar = int(partida), estilos, jogos, buscar
        self.dormir, self.agora = dormir, agora
        self.parado, self.tranca, self.proximo = threading.Event(), threading.Lock(), 0
        self.jogadores = []    # os dois: numero, cor e o que vai no cartao
        self.vitorias = None   # {numero: vitorias sobre o outro}; None enquanto nao se sabe
        self.recentes = {}     # {numero: [partidas]}, da mais nova para a mais velha
        self.erro = None

    def comecar(self):
        threading.Thread(target=self._correr, daemon=True).start()
        return self

    def parar(self):
        """O jogo acabou ou nao abriu: nao faz mais pedidos."""
        self.parado.set()

    def cores(self):
        return [j["cor"] for j in self.jogadores]

    def cartao(self, esquerda=None):
        """Os dados para a pagina do cartao, ou None se ainda nao ha nenhuns. `esquerda`: a cor do jogador que o CaptureAge mostra a esquerda."""
        if len(self.jogadores) != 2:
            return None
        a, b = sorted(self.jogadores, key=lambda j: j["cor"] != esquerda)
        dados = {k: dict(j["cartao"], estilo=estilo(self._lidas(j["numero"]))) for k, j in (("a", a), ("b", b))}
        if self.vitorias is not None:
            dados["vitorias"] = [self.vitorias[j["numero"]] for j in (a, b)]
        return dados

    def resumo(self):
        """Quantas partidas de cada um ja estao analisadas."""
        return " e ".join(f"{len(self._lidas(j['numero']))} de {j['cartao']['nome']}" for j in self.jogadores)

    def _lidas(self, numero):
        vistas = [self.estilos.ler(p) for p in self.recentes.get(numero, [])]
        return [v[str(numero)] for v in vistas if v and str(numero) in v]

    def _pedir(self, caminho, **parametros):
        """Um pedido de cada vez na fila, e dois se o primeiro falhar por pressa ou por azar."""
        for tentativa in range(2):
            with self.tranca:
                espera = max(0, self.proximo - self.agora())
                self.proximo = self.agora() + espera + PASSO
            self.dormir(espera)
            if self.parado.is_set():
                raise InterruptedError
            try:
                return self._buscar(caminho, **parametros)
            except urllib.error.HTTPError as e:
                if e.code != 429 and e.code < 500 or tentativa:
                    raise
                with self.tranca:
                    self.proximo = self.agora() + 10
            except (OSError, HTTPException):
                if tentativa:
                    raise

    def _correr(self):
        try:
            jogo = self._pedir(f"matches/{self.partida}")
            pessoas = [p for t in jogo["teams"] for p in t["players"]]
            if len(pessoas) != 2:
                return
            ids = [p["profileId"] for p in pessoas]
            prontos, na_tabela = {}, jogo.get("leaderboardId") == TABELA
            tarefas = [lambda p=p: prontos.update({p["profileId"]: self._jogador(p, na_tabela)}) for p in pessoas]
            self._em_paralelo([*tarefas, lambda: self._contar_vitorias(*ids)])
            self.jogadores = [prontos[i] for i in ids]
            # Uma de cada jogador, das mais novas para as mais velhas: se o tempo faltar, falta por igual.
            fila = dict.fromkeys(p for par in zip_longest(*(self.recentes[i] for i in ids)) for p in par if p)
            self._em_paralelo([lambda p=p: self._analisar(p) for p in fila])
        except ERROS as e:
            self.erro = e
        finally:
            self.estilos.guardar()

    def _em_paralelo(self, tarefas):
        """Ao contrario de um ThreadPoolExecutor, nao prende o programa quando a pessoa o fecha."""
        por_fazer = iter(tarefas)

        def trabalhar():
            while True:
                with self.tranca:
                    tarefa = next(por_fazer, None)
                if not tarefa or self.parado.is_set():
                    return
                try:
                    tarefa()
                except ERROS as e:
                    self.erro = e
        equipa = [threading.Thread(target=trabalhar, daemon=True) for _ in range(AO_MESMO_TEMPO)]
        for t in equipa:
            t.start()
        for t in equipa:
            t.join()

    def _jogador(self, p, na_tabela):
        """O que vai no cartao. Sem o perfil ou sem os jogos, vai o que houver."""
        numero = p["profileId"]
        tabela, forma = {}, []
        try:
            tabelas = self._pedir(f"profiles/{numero}", extend="stats").get("leaderboards") or []
            tabela = next((t for t in tabelas if t.get("leaderboardId") == TABELA), {})
        except ERROS as e:
            self.erro = e
        try:
            jogos = self._pedir("matches", profile_ids=numero, leaderboard_ids=TABELA, per_page=self.jogos + 5, page=1)["matches"]
            jogos = [(j["matchId"], self._ganhou(j, numero)) for j in jogos if j["matchId"] != self.partida and j.get("finished")]
            jogos = [j for j in jogos if j[1] is not None][:self.jogos]
            self.recentes[numero], forma = [j[0] for j in jogos], [j[1] for j in jogos[:5]]
        except ERROS as e:
            self.erro = e
        self.recentes.setdefault(numero, [])
        ganhos, perdidos = tabela.get("wins") or 0, tabela.get("losses") or 0
        return dict(numero=numero, cor=p.get("color"), cartao=dict(
            nome=p["name"], pais=(p.get("country") or "").lower() or None, elo=(p.get("rating") if na_tabela else None) or tabela.get("rating"),
            rank=tabela.get("rank"), cor=p.get("colorHex") or "#D5A62E", forma="".join("W" if g else "L" for g in reversed(forma)),
            pct=round(100 * ganhos / (ganhos + perdidos)) if ganhos + perdidos else None))

    @staticmethod
    def _ganhou(jogo, numero):
        return next((p.get("won") for t in jogo["teams"] for p in t["players"] if p["profileId"] == numero), None)

    def _contar_vitorias(self, a, b):
        """Todas as partidas ranked entre os dois. Um erro a meio deita fora a conta toda: o cartao sai sem ela."""
        vitorias = {a: 0, b: 0}
        for pagina in range(1, 11):
            jogos = self._pedir("matches", profile_ids=a, with_profile_ids=b, leaderboard_ids=TABELA, per_page=100, page=pagina)["matches"]
            for j in jogos:
                for numero in (a, b):
                    vitorias[numero] += j["matchId"] != self.partida and self._ganhou(j, numero) is True
            if len(jogos) < 100:
                break
        self.vitorias = vitorias

    def _analisar(self, partida):
        if self.parado.is_set() or self.estilos.ler(partida) is not None:
            return
        try:
            jogadores = self._pedir(f"matches/{partida}/analysis")["players"]
            self.estilos.juntar(partida, {str(p["profileId"]): abertura(p) for p in jogadores if p.get("profileId")})
        except ERROS as e:
            if getattr(e, "code", None) == 404:
                self.estilos.juntar(partida, {})  # as mais antigas nao tem analise
            else:
                self.erro = e
