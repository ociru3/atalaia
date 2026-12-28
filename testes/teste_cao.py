"""Testa quando o cao da live reage, e que um OBS avariado nao chega a camara."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

from cao import Cao

CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))["cao"]
G, A, M = "batalha grande", "ataque", "movimento de tropas"


def correr(plano, falha=False, passo=2):
    """`plano`: [(ate que segundo, modo)]. Devolve [(segundo, estado)] e os avisos."""
    t, feitas, avisos = [0], [], []

    def pedir(estado, segundos):
        feitas.append((t[0], estado))
        assert segundos == CFG[estado]
        if falha:
            raise RuntimeError("sem OBS")

    cao = Cao(CFG, pedir, lambda: t[0], avisos.append)
    for fim, modo in plano:
        while t[0] < fim:
            cao.ver(modo)
            t[0] += passo
    return feitas, avisos


assert correr([(40, M), (60, A), (100, M)]) == ([(40, "choque")], [])
assert correr([(10, M), (40, A)])[0] == []  # ainda nao houve calma que chegue
assert correr([(10, M), (200, G)])[0] == [(10, "furia")]  # uma por batalha, por muito que dure
assert correr([(40, M), (44, A), (90, G)])[0] == [(40, "choque"), (60, "furia")]  # espera pelo intervalo minimo
f = correr([(n * 6, G if n % 2 else A) for n in range(1, 60)])[0]
assert all(b[0] - a[0] >= 20 for a, b in zip(f, f[1:])) and len(f) > 5
f, avisos = correr([(n * 6, G if n % 2 else A) for n in range(1, 100)], falha=True)
assert len(f) == len(avisos) == 2 and f[1][0] - f[0][0] >= 300
print("ok")
