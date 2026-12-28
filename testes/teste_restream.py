"""Testa a descricao e o preenchimento do painel com um OBS falso."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import restream as r

BASE = "#mozofempires #ageofempires2"
jogos = [(20, "Falcao vs ChossMx", "Arabia"), (2400, "Monoz vs Chart", "Arabian Desert"), (4000, "A<b> vs C", "")]
assert r.descricao(BASE, jogos, 5000).splitlines() == [
    BASE, "", r.CABECALHO, "0:00 Falcao vs ChossMx (Arabia)", "40:00 Monoz vs Chart (Arabian Desert)", "1:06:40 Ab vs C"]
assert r.descricao(BASE, [], 5000) == BASE
muitos = r.descricao(BASE, [(i * 600, f"Jogador{i} vs Outro{i}", "Arabia") for i in range(400)], 5000)
assert 4900 < len(muitos) <= 5000 and muitos.endswith("(Arabia)")

CFG = dict(separador=[0, 0], titulo=[1, 1], descricao=[2, 2], update=[3, 3], tamanho_da_janela=[2560, 1369], segundos_depois_do_update=0)


class Falso:
    """Campos com limite de caracteres, como os de uma pagina."""
    OBS = "o"
    medida, ajusta, frente = (2560, 1369), True, True

    def __init__(self, limite=5000, surdo=False):
        self.limite, self.surdo, self.campos, self.foco, self.area, self.updates = limite, surdo, {1: "x", 2: "y"}, None, "", 0

    def trazer(self, j): return True
    def a_frente(self, j): return self.frente
    def maximizar(self, j):
        if self.ajusta:
            self.medida = (2560, 1369)

    def tamanho(self, j): return self.medida
    def copiar(self, t): self.area = t
    def colado(self): return self.area

    def clicar(self, j, x, y):
        self.foco = x
        self.updates += x == 3
        return True

    def ctrl(self, t):
        if self.surdo:
            return
        if t == "V":
            self.campos[self.foco] = self.area[:self.limite]
        if t == "C":
            self.area = self.campos[self.foco].replace("\n", "\r\n")


def correr(f, *a, **k):
    return r.Painel(CFG, f, lambda s: None, lambda m: None).actualizar(*a, **k)


f = Falso()
assert correr(f, "Nome", muitos) and f.campos == {1: "Nome", 2: muitos} and f.updates == 1
f = Falso(limite=1000)  # o campo corta: ficam so linhas completas
assert correr(f, "Nome", muitos) and f.campos[2].endswith("(Arabia)") and len(f.campos[2]) <= 1000 and f.updates == 1
f = Falso(surdo=True)  # o painel nao reage: nunca carrega em Update
assert not correr(f, "Nome", muitos) and f.updates == 0
for frente, imagens in ((True, 3), (False, 0)):  # guarda a imagem do OBS, e so do OBS
    f, vezes = Falso(surdo=True), []
    f.frente = frente
    assert not r.Painel(CFG, f, lambda s: None, lambda m: None, lambda: vezes.append(1)).actualizar("Nome", BASE)
    assert len(vezes) == imagens
f = Falso()
assert correr(f, "Nome", BASE, carregar=False) and f.updates == 0
f = Falso()  # live que ja estava no ar: o nome fica como esta
assert correr(f, None, BASE) and f.campos[1] == "x"
f = Falso()  # janela a meio ecra: maximiza e segue
f.medida = (1278, 1360)
assert correr(f, "Nome", BASE) and f.updates == 1
f = Falso()  # maximizada, mas num ecra com outro tamanho: nao clica em nada
f.medida, f.ajusta = (1600, 900), False
assert not correr(f, "Nome", BASE) and f.foco is None and f.campos == {1: "x", 2: "y"}


class Tapado(Falso):
    """Outra janela tira o OBS da frente nos primeiros cliques no campo `onde`."""
    def __init__(self, onde, vezes):
        super().__init__()
        self.onde, self.vezes = onde, vezes

    def clicar(self, j, x, y):
        if x == self.onde and self.vezes:
            self.vezes -= 1
            return False
        return super().clicar(j, x, y)


for onde in (1, 3):  # no titulo e no proprio Update: tenta outra vez e carrega uma so vez
    f = Tapado(onde, 2)
    assert correr(f, "Nome", BASE) and f.updates == 1
f = Tapado(3, 99)  # nunca conseguiu carregar em Update: nao pode dizer que sim
assert not correr(f, "Nome", BASE) and f.updates == 0
print("ok")
