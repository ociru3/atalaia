"""Testa a leitura do aoe2recs.com com um browser falso: quando recarrega, quanto espera e o que faz sem internet."""
import sys
import types
from pathlib import Path
from types import SimpleNamespace as N

for nome in ("obsws_python", "playwright", "playwright.sync_api"):
    sys.modules.setdefault(nome, types.ModuleType(nome))
Erro = type("Erro", (Exception,), {})
sys.modules["playwright.sync_api"].Error, sys.modules["playwright.sync_api"].sync_playwright = Erro, None
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import fontes


class Pagina:
    def __init__(self):
        self.t, self.idas, self.rede, self.pronta = 100.0, 0, True, True

    def goto(self, url, wait_until="load", timeout=30000):
        self.idas += 1
        if not self.rede:
            self.t += timeout / 1000
            raise Erro
        self.t += .3 if wait_until == "commit" else 1.5

    def wait_for_timeout(self, ms): self.t += ms / 1000
    def is_closed(self): return False
    def evaluate(self, js): return dict(pronta=self.pronta, jogos=[self.idas])


p = Pagina()
fontes.time = N(monotonic=lambda: p.t)
r = fontes.Recs.__new__(fontes.Recs)
r.pag, r.js, r.adiantada = p, "", None


def demora(f):
    antes, idas = p.t, p.idas
    return f(), round(p.t - antes, 1), p.idas - idas


assert demora(lambda: r.jogos(recarregar=True)) == ([1], 6.5, 1)
r.adiantar()
p.t += 25  # resultado e estatisticas no ecra
assert demora(lambda: r.jogos(recarregar=True)) == ([2], 0, 0)  # ja estava recarregada
assert demora(lambda: r.jogos(recarregar=True)) == ([3], 6.5, 1)  # so vale uma vez
r.adiantar()
p.t += 2
assert demora(lambda: r.jogos(recarregar=True))[1:] == (3, 0)  # espera so o que falta para 5 s
r.adiantar()
p.t += 300
assert demora(lambda: r.jogos(recarregar=True))[2] == 1  # ja e antiga

# sem internet: durante a partida nunca prende a camara
p.pronta = p.rede = False
assert demora(lambda: r.jogos(insistir=False)) == (None, 0, 0)
r.adiantar()
assert r.adiantada is None and demora(lambda: r.jogos(recarregar=True))[0] is None
print("ok")
