"""Testa quando o cao da live reage, e que um OBS avariado nao chega a camara."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

from cao import Cao

CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))["cao"]
G, A, M = "batalha grande", "ataque", "movimento de tropas"


def correr(plano, falha=False, passo=2, momentos={}, contas=(None, None), castle=999, repousos=None, piscos=4, tarde=()):
    """`plano`: [(ate que segundo, modo)]; `momentos`: {segundo: nome}. Devolve [(segundo, estado)] e os avisos."""
    t, feitas, avisos = [0], [], []
    repousos = [] if repousos is None else repousos

    def pedir(dados):
        if "repouso" in dados:
            return repousos.append((t[0], dados["repouso"]))
        feitas.append((t[0], dados.get("evento") or dados["estado"]))
        assert "evento" in dados or dados["segundos"] == CFG[dados["estado"]]
        if falha:
            raise RuntimeError("sem OBS")

    cao = Cao(CFG, pedir, lambda: t[0], avisos.append)
    for fim, modo in plano:
        while t[0] < fim:
            cao.ver(modo, [momentos[t[0]]] if t[0] in momentos else [], contas, 3 if t[0] >= castle else 2, piscos, tarde)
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
assert f == [(10, "aldeao_javali"), (24, "primeiro_ataque")], f  # o segundo aviso ja vinha tarde
f = correr([(90, M)], momentos={n: "tiro_mangonel" for n in range(12, 60, 2)} | {10: "aldeao_javali", 14: "imperial_em_breve"})[0]
assert "imperial_em_breve" not in [e for _, e in f], f
# a cara de repouso: normal ao comecar, outra a partir da Castle Age, repetida de 30 em 30 segundos, sem gastar a vez das reaccoes
r = []
assert correr([(150, M)], castle=70, repousos=r)[0] == [] and r == [(0, "normal"), (30, "normal"), (60, "normal"), (70, "castle"), (100, "castle"), (130, "castle")], r
assert correr([(40, M), (60, G)], castle=40)[0] == [(40, "furia")]


def sem_obs(dados): raise RuntimeError("sem OBS")


vezes = []
Cao(CFG, sem_obs, lambda: 0, vezes.append).ver(M)
assert vezes == []
print("ok")

# o fim do jogo nao espera que ele acabe de cantar, e um OBS avariado nao o deixa parar o programa
ordens, avisos = [], []
cao = Cao(CFG, ordens.append, lambda: 10, avisos.append)
cao.ver(M, ["aldeao_javali"])
cao.fim()
assert ordens[-2:] == [{"evento": "aldeao_javali"}, {"evento": "fim_jogo"}], ordens
Cao(CFG, lambda dados: 1 / 0, lambda: 10, avisos.append).fim()
assert len(avisos) == 1
