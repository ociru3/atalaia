"""Testa a leitura dos jogos do cla com respostas falsas do aoe2companion."""
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import cla

AGORA = datetime.fromisoformat("2026-12-28T10:00:00+00:00").timestamp()
CFG = dict(nome="MZEmp", seguidos=2, segundos_ate_abrir=150, minutos_maximos=120)
pedidos = []


def P(i, nome, elo=1000): return dict(profileId=i, name=nome, rating=elo, color=i % 8 + 1, country="mz")


def M(i, hora, *pessoas, fim=None, tipo="rm_1v1", **k):
    return dict(matchId=i, started=f"2026-12-28T{hora}.000Z", finished=fim, leaderboardId=tipo, mapName="Arabia",
                teams=[dict(teamId=n, players=[p]) for n, p in enumerate(pessoas)], **k)


ANA, RUI, ZE, FORA = P(1, "Ana"), P(2, "Rui", None), P(3, "Ze"), P(99, "Fora", 1500)
partidas = [
    M(10, "09:40:00", FORA, ANA),
    M(11, "09:59:00", RUI, FORA),                       # comecou ha 1 minuto
    M(12, "09:10:00", ANA, FORA),                       # sem fim, mas a Ana ja joga outra
    M(13, "09:30:00", ZE, FORA, fim="2026-12-28T09:50:00.000Z"),
    M(14, "09:00:00", ZE, FORA),                        # antiga
]


def buscar(caminho, parametros):
    pedidos.append(caminho)
    if caminho == "profiles":
        pagina = parametros["page"]
        return dict(profiles=[dict(profileId=pagina, clan="MZEmp"), dict(profileId=50 + pagina, clan="mzemp2")], hasMore=pagina < 3)
    assert parametros["profile_ids"] == "1,2,3"
    return dict(matches=partidas)


c = cla.Cla(CFG, buscar, lambda: AGORA)
jogos = c.jogos()
assert sorted(e for _, e in jogos) == ["aoe2de://1/10", "aoe2de://1/11"], jogos
por = {e[-2:]: j for j, e in jogos}
assert not por["10"]["espera"] and por["11"]["espera"]
assert [(j["nome"], j["cla"]) for j in por["10"]["jogadores"]] == [("Fora", False), ("Ana", True)]
assert por["11"]["jogadores"][0]["elo"] == 0  # sem Elo conhecido
c.jogos()
assert pedidos == ["profiles"] * 3 + ["matches"] * 2  # os membros so se leem uma vez

# equipas, sem ranking, demasiado antigas ou abandonadas: nao servem
for m in (M(20, "09:40:00", ANA, FORA, RUI, ZE), M(21, "09:40:00", ANA, FORA, tipo="unranked"),
          M(22, "07:00:00", ANA, FORA), M(23, "09:40:00", ANA, FORA, abandoned=True)):
    partidas[:] = [m]
    assert c.jogos() == [], m


def falha(*a):
    raise OSError("sem rede")


assert cla.Cla(CFG, falha).jogos() is None
c.buscar = lambda *a: {"erro": 1}
assert c.jogos() is None
# favoritos: nome, numero ou endereco do perfil; o ficheiro e relido em cada escolha
ficheiro, avisos, pesquisas = Path(tempfile.mkdtemp()) / "favoritos.txt", [], []


def pesquisar(caminho, parametros):
    if caminho == "profiles":
        pesquisas.append(parametros["search"])
        return dict(profiles=[dict(profileId=5, name="Ana", games="900", country="br", verified=False),
                              dict(profileId=1, name="Ana (xX.Ana)", games="20", country="mz", verified=True),
                              dict(profileId=7, name="Anabela", games="5000", country="pt", verified=True)])
    pedidos.append(parametros["profile_ids"])
    return dict(matches=[M(30, "09:40:00", FORA, ANA)])


f = cla.Favoritos(CFG, ficheiro, avisos.append, buscar=pesquisar, relogio=lambda: AGORA)
assert f.jogos() == [] and not pesquisas  # sem ficheiro
ficheiro.write_text("# quem apoiou\n\nana\n", encoding="utf-8-sig")
assert [e for _, e in f.jogos()] == ["aoe2de://1/30"] and pedidos[-1] == "1" and len(avisos) == 1
ficheiro.write_text("ana\n2345\nhttps://www.aoe2companion.com/players/6789\nNinguem\n", encoding="utf-8")
f.jogos(), f.jogos()
assert pedidos[-1] == "1,2345,6789" and pesquisas == ["ana", "Ninguem"] and "nao encontrei" in avisos[-1], (pedidos, avisos)
# a lista pode estar numa folha do Google, que se junta ao que estiver no ficheiro
lista, avisos, relogio, folha = Path(tempfile.mkdtemp()) / "favoritos.txt", [], [1000], [["# Jogador", "Um", " ", "Dois"]]


def ler(numero):
    assert numero == "abc-1_2"
    if isinstance(folha[0], Exception):
        raise folha[0]
    return folha[0]


lista.write_text("Tres\nhttps://docs.google.com/spreadsheets/d/abc-1_2/edit?usp=sharing\nUm\n", encoding="utf-8")
f = cla.Favoritos(CFG, lista, avisos.append, ler_folha=ler, buscar=None, relogio=lambda: relogio[0])
assert f.linhas() == ["Tres", "Um", "Dois"] and len(avisos) == 1
folha[0] = ["Quatro"]
assert f.linhas() == ["Tres", "Um", "Dois"]  # ainda nao passou um minuto
relogio[0] += 60
assert f.linhas() == ["Tres", "Quatro", "Um"]
folha[0] = OSError("sem internet")
for _ in range(3):
    relogio[0] += 60
    assert f.linhas() == ["Tres", "Quatro", "Um"]
assert len(avisos) == 2 and "ultima copia" in avisos[1]
f = cla.Favoritos(CFG, lista, avisos.append, ler_folha=ler, buscar=None, relogio=lambda: relogio[0])
assert f.linhas() == ["Tres", "Quatro", "Um"]  # a copia serve tambem depois de fechar o programa

print("ok")
