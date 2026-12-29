"""Testa quando o cao da live reage, e que um OBS avariado nao chega a camara."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

from cao import Cao

CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))["cao"]
G, A, M = "batalha grande", "ataque", "movimento de tropas"


def correr(plano, falha=False, passo=2, momentos={}, contas=(None, None), castle=999, repousos=None, piscos=4, tarde=(), ataques=0, idade=2, tudo=False, lutam=(0, 0)):
    """`plano`: [(ate que segundo, modo)]; `momentos`: {segundo: nome}. Devolve [(segundo, estado)] e os avisos."""
    t, feitas, avisos = [0], [], []
    repousos = [] if repousos is None else repousos

    def pedir(dados):
        if "repouso" in dados:
            return repousos.append((t[0], dados["repouso"], dados["idade"]))
        feitas.append((t[0], dados if tudo else dados.get("evento") or dados["estado"]))
        assert "evento" in dados or dados["segundos"] == CFG[dados["estado"]]
        if falha:
            raise RuntimeError("sem OBS")

    cao = Cao(CFG, pedir, lambda: t[0], avisos.append)
    for fim, modo in plano:
        while t[0] < fim:
            cao.ver(modo, [momentos[t[0]]] if t[0] in momentos else [], contas, 3 if t[0] >= castle else idade, piscos, tarde, ataques, 3, lutam=lutam)
            t[0] += passo
    return feitas, avisos


assert correr([(40, M), (60, A), (100, M)]) == ([], [])  # um ataque so nao chega: ha um evento para o primeiro do jogo
assert correr([(10, M), (200, G)])[0] == [(10, "furia")]  # uma por batalha, por muito que dure
assert correr([(10, M), (200, G)], piscos=3)[0] == []     # o Eurico quer mais de 3 piscos na mesma zona
assert correr([(10, M), (30, G)], momentos={4: "primeiro_ataque"})[0] == [(4, "primeiro_ataque"), (24, "furia")]  # espera pelo intervalo minimo
f = correr([(n * 6, G if n % 2 else A) for n in range(1, 60)])[0]
assert all(b[0] - a[0] >= 20 for a, b in zip(f, f[1:])) and len(f) > 5
f, avisos = correr([(n * 6, G if n % 2 else A) for n in range(1, 100)], falha=True)
assert len(f) == len(avisos) == 2 and f[1][0] - f[0][0] >= 300

# com muitas tropas dos dois lados a batalha tem nome; com poucas, ou de um lado so, e uma furia sem ele
assert correr([(10, M), (40, G)], contas=[(20, 60), (18, 70)])[0] == [(10, "batalha_grande")]
assert correr([(10, M), (40, G)], contas=[(9, 60), (10, 70)])[0] == correr([(10, M), (40, G)], contas=[(60, 60), (3, 70)])[0] == [(10, "furia")]
# um grande momento passa a frente do intervalo, mas nao de outro grande momento
f = correr([(10, M), (60, G)], momentos={14: "castelo_negado", 18: "tiro_mangonel", 30: "tiro_mangonel"})[0]
assert f == [(10, "furia"), (14, "castelo_negado"), (30, "tiro_mangonel")], f
f = correr([(10, M), (40, G)], momentos={12: "castelo_negado"})[0]  # espera que ele acabe de falar
assert f == [(10, "furia"), (14, "castelo_negado")], f
# um aviso (Castle ou Imperial em breve) vem uma so vez por partida: espera que o cao acabe, mas nao para sempre
assert correr([(60, M)], momentos={10: "castle_em_breve"})[0] == [(10, "castle_em_breve")]
f = correr([(60, M)], momentos={10: "castelo_negado", 12: "castle_em_breve"})[0]
assert f == [(10, "castelo_negado"), (24, "castle_em_breve")], f
f = correr([(90, M)], momentos={n: "tiro_mangonel" for n in range(12, 60, 2)} | {10: "aldeao_javali", 14: "imperial_em_breve"})[0]
assert correr([(60, M)], momentos={10: "castle_em_breve"}, tarde={"castle_em_breve"})[0] == []  # ja clicou
f = correr([(60, M)], momentos={10: "aldeao_javali", 12: "primeiro_ataque", 14: "tc_parado"})[0]
assert f == [(10, "aldeao_javali"), (20, "primeiro_ataque")], f  # o segundo aviso ja vinha tarde
f = correr([(90, M)], momentos={n: "tiro_mangonel" for n in range(12, 60, 2)} | {10: "aldeao_javali", 14: "imperial_em_breve"})[0]
assert "imperial_em_breve" not in [e for _, e in f], f
# a cara de repouso: normal ao comecar, outra a partir da Castle Age, repetida de 30 em 30 segundos, sem gastar a vez das reaccoes
r = []
assert correr([(150, M)], castle=70, repousos=r)[0] == [] and r == [(0, "normal", 2), (30, "normal", 2), (60, "normal", 2), (70, "castle", 3), (100, "castle", 3), (130, "castle", 3)], r
assert correr([(40, M), (60, G)], castle=40)[0] == [(40, "furia")]
r = []
correr([(10, M)], idade=0, repousos=r)
correr([(10, M)], idade=4, repousos=r)
assert r == [(0, "normal", 1), (0, "castle", 4)], r

# a cancao e uma por partida: depois disso diz so a frase, e com menos espera
f = correr([(80, M)], momentos={10: "tiro_mangonel", 40: "castelo_negado", 50: "tiro_mangonel"}, tudo=True)[0]
assert f == [(10, dict(evento="tiro_mangonel", canta=True, baixas=3)), (40, dict(evento="castelo_negado", canta=False)),
             (50, dict(evento="tiro_mangonel", canta=False, baixas=3))], f
# o grito e a falta de misericordia, duas vezes por partida
f = correr([(200, M)], momentos={10: "edificio_destruido", 40: "muitas_baixas", 70: "edificio_destruido", 100: "muitas_baixas"})[0]
assert f == [(10, "grito"), (40, "grito")], f
luta = {n: "mangonel_luta" for n in (10, 40, 70)}
assert correr([(100, M)], momentos=luta)[0] == [(10, "mangonel_luta"), (40, "mangonel_luta")]
assert correr([(100, M)], momentos=luta, piscos=3)[0] == []  # os mangoneis nao estao na luta
# um castelo atacado durante muito tempo, e um monge que nao para
f = correr([(200, M)], momentos={n: "castelo_atacado" for n in range(10, 150, 10)})[0]
assert f == [(10, "castelo_atacado"), (70, "castelo_atacado"), (130, "castelo_atacado")], f
f = correr([(200, M)], momentos={n: "wololo" for n in range(10, 80, 10)})[0]
assert f == [(10, "wololo"), (40, "wololo"), (70, "wololo")], f
# mais de 7 ataques no mapa: e guerra, seja onde for; mas nao a toda a hora
assert correr([(250, M)], ataques=8)[0] == [(0, "guerra"), (180, "guerra")]
assert correr([(250, M)], ataques=7)[0] == []
assert correr([(100, G)], ataques=8)[0] == [(0, "guerra")]  # em vez da furia
# "todos para a frente" e so na Imperial
muitas = [(20, 60), (18, 70)]
assert correr([(10, M), (40, G)], contas=muitas, idade=4)[0] == [(10, "batalha_imperial")]
assert correr([(10, M), (40, G)], contas=muitas, idade=3)[0] == [(10, "batalha_grande")]


def sem_obs(dados): raise RuntimeError("sem OBS")


vezes = []
Cao(CFG, sem_obs, lambda: 0, vezes.append).ver(M)
assert vezes == []
# uma batalha na Feudal tem o seu pensamento, uma vez por partida; depois volta a furia
F = [(10, M), (40, G), (60, M), (90, G)]
assert correr(F, lutam=(3, 8))[0] == [(10, "batalha_feudal"), (60, "furia")]
assert correr(F, lutam=(3, 8), piscos=3)[0] == [(10, "batalha_feudal")]
for k in (dict(lutam=(2, 20)), dict(lutam=(3, 7)), dict(lutam=(9, 20), idade=3), dict(lutam=(9, 20), idade=1)):
    assert correr(F, **k)[0] == [(10, "furia"), (60, "furia")], k
assert correr(F, lutam=(9, 20), piscos=0)[0] == []  # a caca
assert correr([(300, M)], momentos={10: "muito_ouro", 40: "muito_ouro", 200: "muito_ouro"})[0] == [(10, "muito_ouro"), (200, "muito_ouro")]
# o exercito perdido so tem frase depois dos dois gritos da partida
P, X = "muitas_baixas", "exercito_perdido"
assert correr([(300, M)], momentos={10: X, 40: P, 70: X, 100: P, 130: X, 200: X})[0] == [(40, "grito"), (100, "grito"), (130, X)]
print("ok")

# o fim do jogo nao espera que ele acabe de cantar, e um OBS avariado nao o deixa parar o programa
ordens, avisos = [], []
cao = Cao(CFG, ordens.append, lambda: 10, avisos.append)
cao.ver(M, ["aldeao_javali"])
cao.fim()
assert ordens[-2:] == [{"evento": "aldeao_javali"}, {"evento": "fim_jogo"}], ordens
Cao(CFG, lambda dados: 1 / 0, lambda: 10, avisos.append).fim()
assert len(avisos) == 1
