"""Testa as contas e a busca do cartao head to head, com um site falso."""
import sys
import tempfile
import threading
import time
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import confronto
from confronto import Confronto, Estilos, abertura, estilo

RELOGIO = lambda s: f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}.000000"


def jogador(numero=1, feudal=530, castle=1270, unidades=(), tecnicas=(), edificios=()):
    ordens = lambda lista: [dict(timestamp=RELOGIO(t), unit=u, amount=n) for t, u, n in lista]
    idades = [dict(age=a, timestamp=RELOGIO(t)) for a, t in (("feudal_age", feudal), ("castle_age", castle)) if t]
    return dict(profileId=numero, uptimes=idades, queuedUnits=ordens([(1, "Villager", 4), *unidades]) + [dict(timestamp=RELOGIO(5))],
                queuedTechs=ordens(tecnicas), queuedBuildings=ordens(edificios))


# as aberturas; os numeros sao parecidos com os de partidas reais
for dados, certo in (
    (dict(unidades=[(560, "Scout Cavalry", 1), (580, "Scout Cavalry", 2), (700, "Archer", 9)]), "scouts"),
    (dict(unidades=[(560, "Scout Cavalry", 1), (600, "Spearman", 4), (640, "Skirmisher", 1), (650, "Archer", 2), (900, "Scout Cavalry", 8)]), "archers"),
    (dict(unidades=[(433, "Militia", 3), (700, "Archer", 9)]), "drush"),
    (dict(unidades=[(433, "Militia", 3), (700, "Archer", 9)], tecnicas=[(545, "Man-at-Arms", 1)]), "maa"),
    (dict(unidades=[(560, "Eagle Scout", 5)]), "eagles"),
    (dict(edificios=[(600, "Watch Tower", 1), (650, "Watch Tower", 1)], unidades=[(800, "Skirmisher", 5)]), "towers"),
    (dict(feudal=630, castle=850), "fast"),
    (dict(feudal=630, castle=850, unidades=[(700, "Scout Cavalry", 3)]), "fast"),
    (dict(feudal=530, castle=1100, unidades=[(600, "Spearman", 2)]), None),
    (dict(unidades=[(300, "Fishing Ship", 5), (700, "Archer", 9)]), None),
):
    assert abertura(jogador(**dados)) == (certo, None if "Fishing" in str(dados) else dados.get("castle", 1270)), (dados, abertura(jogador(**dados)))
assert abertura(jogador(feudal=None, castle=None)) == abertura({}) == (None, None)
assert abertura(jogador(castle=None, unidades=[(560, "Scout Cavalry", 3)])) == ("scouts", None)

assert estilo([("scouts", 1290)] * 4) is None  # poucas partidas
assert estilo([("scouts", 1290)] * 5 + [("archers", 1400)] * 3) == "Scout rusher · Castle 21:30"
assert estilo([("scouts", None)] * 5) == "Scout rusher"
assert estilo([(a, 1000) for a in ("scouts", "archers", "maa", "drush", "fast", "scouts")]) == "All-rounder · Castle 16:40"
assert max(len(f"{n} · Castle 21:30") for n in (*confronto.NOMES.values(), confronto.VARIADO)) <= 28


class Site:
    """Ana (10) e Rui (20). `partidas`: {numero: (ganhou a Ana?, quem jogou contra ela)}."""

    def __init__(self, falha=None, tabela="rm_1v1"):
        self.falha, self.tabela, self.pedidos, self.a_correr, self.maximo, self.tranca = falha or {}, tabela, [], 0, 0, threading.Lock()

    def partida(self, numero, a, b, ganhou):
        lado = lambda n, g, cor: dict(players=[dict(profileId=n, name={10: "Ana", 20: "Rui"}.get(n, "Ze"), won=g, color=cor, colorHex=f"#00000{cor}",
                                                   country={10: "PT", 20: None}.get(n), rating=2000 + n)])
        return dict(matchId=numero, leaderboardId=self.tabela, finished=None if ganhou is None else "x",
                    teams=[lado(a, ganhou, 2), lado(b, None if ganhou is None else not ganhou, 1)])

    def __call__(self, caminho, **p):
        with self.tranca:
            self.pedidos.append(caminho + (f" {p['profile_ids']}" if "profile_ids" in p else ""))
            self.a_correr += 1
            self.maximo = max(self.maximo, self.a_correr)
        try:
            time.sleep(.002)
            return self.responder(caminho, p)
        finally:
            with self.tranca:
                self.a_correr -= 1

    def responder(self, caminho, p):
        for parte, erro in self.falha.items():
            if parte in caminho + (" historial" if "with_profile_ids" in p else ""):
                if isinstance(erro, list):
                    if erro:
                        raise erro.pop()
                else:
                    raise erro
        if caminho.endswith("/analysis"):
            numero = int(caminho.split("/")[1])
            eu = 10 if numero < 2000 else 20
            return dict(players=[jogador(eu, unidades=[(560, "Scout Cavalry" if eu == 10 else "Archer", 5)]), jogador(99)])
        if caminho.startswith("matches/"):
            return self.partida(777, 10, 20, None)
        if caminho.startswith("profiles/"):
            n = int(caminho.split("/")[1])
            return dict(leaderboards=[dict(leaderboardId="dm_1v1", rank=1, rating=1), dict(leaderboardId="rm_1v1", rank=135 if n == 10 else None, rating=1500 + n, wins=60, losses=40)])
        if "with_profile_ids" in p:
            todas = [self.partida(777, 10, 20, None)] + [self.partida(5000 + i, 10, 20, None if i == 7 else i % 3 > 0) for i in range(149)]
            return dict(matches=todas[(p["page"] - 1) * 100:p["page"] * 100])
        n = p["profile_ids"]
        return dict(matches=[self.partida(777, 10, 20, None)] + [self.partida(n * 100 + i, n, 30, i != 0) for i in range(p["per_page"] - 1)])


def correr(site, estilos=None, **k):
    c = Confronto(777, estilos or Estilos(Path(tempfile.mkdtemp())), buscar=site, dormir=lambda s: None, agora=lambda: 0, **k)
    c._correr()
    return c


pasta = Path(tempfile.mkdtemp())
site = Site()
c = correr(site, Estilos(pasta))
d = c.cartao(1)
assert d["b"] == dict(nome="Ana", pais="pt", elo=2010, rank=135, cor="#000002", forma="WWWWL", pct=60, estilo="Scout rusher · Castle 21:10"), d
assert d["a"] == dict(nome="Rui", pais=None, elo=2020, rank=None, cor="#000001", forma="WWWWL", pct=60, estilo="Archer opener · Castle 21:10"), d
assert d["vitorias"] == [50, 98], d  # sem a partida em curso nem a que ficou sem vencedor
assert c.cartao(2)["vitorias"] == [98, 50] and c.cartao(2)["a"]["nome"] == c.cartao()["a"]["nome"] == "Ana"
assert sum("analysis" in p for p in site.pedidos) == 40 and site.maximo <= confronto.AO_MESMO_TEMPO and c.erro is None
assert c.resumo() == "20 de Ana e 20 de Rui", c.resumo()
# na vez seguinte nao descarrega nenhuma outra vez; com outras regras, deita fora o que tinha
site = Site()
assert correr(site, Estilos(pasta)).cartao(1) == d and not any("analysis" in p for p in site.pedidos)
confronto.REGRAS += 1
assert not Estilos(pasta).partidas
confronto.REGRAS -= 1
(pasta / "estilos.json").write_text("{estragado")
assert not Estilos(pasta).partidas
# noutra tabela (Empire Wars), o elo do cartao continua a ser o do 1v1 Random Map
assert correr(Site(tabela="ew_1v1")).cartao(2)["a"]["elo"] == 1510

# o que falha fica de fora, e o resto sai
http = lambda codigo: urllib.error.HTTPError("", codigo, "", None, None)
d = correr(Site({"historial": OSError()})).cartao()
assert "vitorias" not in d and d["a"]["estilo"] and d["a"]["forma"]
d = correr(Site({"profiles": http(500)})).cartao()
assert d["a"]["rank"] is d["a"]["pct"] is None and d["a"]["elo"] == 2010 and d["vitorias"] == [98, 50]
c = correr(Site({"analysis": http(404)}))
assert c.cartao()["a"]["estilo"] is None and len(c.estilos.partidas) == 40  # nao as volta a pedir
c = correr(Site({"analysis": http(500)}))
assert c.cartao()["a"]["estilo"] is None and not c.estilos.partidas and c.erro
c = correr(Site({"matches/777": OSError()}))
assert c.cartao() is None and c.erro and c.resumo() == ""
# um 429 ou um azar: pede outra vez
site = Site({"profiles": [http(429)], "analysis": [OSError()]})
c = correr(site)
assert c.cartao()["a"]["rank"] == 135 and len(c.estilos.partidas) == 40 and c.erro is None
# a meio da busca ja ha cartao, e parar acaba com os pedidos
site = Site()
c = Confronto(777, Estilos(Path(tempfile.mkdtemp())), buscar=site, dormir=lambda s: None, agora=lambda: 0)
responder = site.responder
def ate_sete(caminho, p):
    if sum("analysis" in x for x in site.pedidos) >= 14:
        assert c.cartao()["a"]["nome"] == "Ana"
        c.parar()
    return responder(caminho, p)
site.responder = ate_sete
c.comecar()
for _ in range(500):
    if c.parado.is_set():
        break
    time.sleep(.01)
time.sleep(.1)
assert 14 <= len([p for p in site.pedidos if "analysis" in p]) <= 17, len(site.pedidos)
# um pedido por segundo, no maximo
t, esperas = [0], []
c = Confronto(777, Estilos(Path(tempfile.mkdtemp())), buscar=lambda *a, **k: {}, dormir=lambda s: (esperas.append(s), t.__setitem__(0, t[0] + s)), agora=lambda: t[0])
for _ in range(4):
    c._pedir("x")
assert esperas == [0, 1, 1, 1], esperas
print("ok")
