"""Testa a leitura das frases do cao, o sorteio de cada jogo e as contas do que sai."""
import csv
import json
import random
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

import falas
from cao import Cao
from falas import PENSAMENTOS, REACCOES, Falas

EVENTOS = ["muito_ouro", "muita_comida", "muita_madeira", "batalha_feudal", "poucas_tropas", "exercito_perdido", "feudal_tarde", "jogo_longo"]
JS = """// ["comentario", "nao conta"]
const DEFINICOES = {
  intervalo: [45, 90],
  musica: {
    volume: 0.8,
  },
};
const PENSAMENTOS = {
  // comentario
  ao_acaso: [
    ["De manha, { idade: 2 }", "Morning", { idade: 1 }],
    // ["Desligada", "Off"],
""" + "".join(f'    ["Solta {n}", "Loose {n}"],\n' for n in range(15)) + "  ],\n" + "".join(
    f'  {e}: [\n    ["Sobre {e}", "About {e}"],\n  ],\n' for e in EVENTOS) + """};
const REACOES = {
  furia: { segundos: 7, falas: [
    ["Ataca \\"ja\\"!", "Attack!"],
    ["Cheira-me", "I smell"],
  ]},
  tiro_mangonel: { canta: true, falas: [
    ["Que tiro!", "What a shot!"],
    ["Todos!", "All!", { de: 5 }],
  ]},
  grito: { falas: [
    ["AAH", "AAH", "grito.webm"],
  ]},
  chat_7: { falas: [
    ["", "", "surpresa.webm"],
  ]},
  fim_jogo: { falas: [
    ["GG", "GG", "gg.webm"],
  ]},
};
"""
F = falas.ler(JS)
assert [sum(f["tipo"] == t for f in F) for t in (PENSAMENTOS, REACCOES)] == [24, 7]
assert F[0] == dict(tipo=PENSAMENTOS, momento="ao_acaso", pt="De manha, { idade: 2 }", en="Morning", voz="", idade=1, de=None)
assert [f["pt"] for f in F if f["momento"] == "furia"] == ['Ataca "ja"!', "Cheira-me"]
assert next(f for f in F if f["momento"] == "chat_7")["voz"] == "surpresa.webm"
assert falas.ler("const FALAS = {\n  comenta: [\n    [\"a\", \"b\"],\n  ],\n};") == []  # o ficheiro antigo
for pagina in ("D:/a b/moe-cao/index.html", "file:///D:/a%20b/moe-cao/index.html?x=1"):
    assert falas.ao_lado(pagina).as_posix() == "D:/a b/moe-cao/falas.js"

pasta, hora = Path(tempfile.mkdtemp()), [1000]


def jogo(n=0, **k):
    hora[0] += 1000
    j = pasta / f"jogo{n}"
    j.mkdir(exist_ok=True)
    return Falas(F, pasta=pasta, jogo=j, relogio=lambda: hora[0], acaso=random.Random(n), **k)


# 10 por jogo, 4 delas de um acontecimento; ninguem repete antes de as outras entrarem, mesmo reabrindo o programa
jogos = [[f["pt"] for f in jogo(n).sorteadas] for n in range(8)]
assert all(len(set(j)) == 10 and sum(p.startswith("Sobre") for p in j) == 4 for j in jogos)
assert not set(jogos[0]) & set(jogos[1])
assert {len([j for j in jogos if f"Sobre {e}" in j]) for e in EVENTOS} == {4}
assert {len([j for j in jogos if f"Solta {n}" in j]) for n in range(15)} == {3}
assert len(Falas(F[:3] + F[16:], pasta=pasta).sorteadas) == 10  # poucas soltas: completa com as outras
assert len(jogo(por_jogo=99).sorteadas) == 24


# --- com o cao
def correr(f, ate, momentos={}, modo="ataque", idade=2, falha=False, **k):
    t, ordens = [0], []

    def pedir(dados):
        if falha:
            raise RuntimeError("sem OBS")
        ordens.append((t[0], dados))

    cao = Cao(json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))["cao"], pedir, lambda: t[0], lambda m: None, falas=f)
    while t[0] < ate:
        cao.ver(modo, momentos.get(t[0], []), idade=idade, **k)
        t[0] += 2
    cao.fim()
    return ordens


f = jogo(20)
ordens = correr(f, 3000)
assert all(d["comenta"] is False for _, d in ordens if "repouso" in d)
soltas = [(t, d["pt"]) for t, d in ordens if d.get("estado") == "comenta"]
esperadas = [x["pt"] for x in f.sorteadas if x["momento"] == "ao_acaso" and not x["idade"]]
assert sorted(p for _, p in soltas) == sorted(esperadas), soltas  # cada uma no maximo uma vez
assert soltas[0][0] == 40 and all(150 <= b[0] - a[0] <= 212 for a, b in zip(soltas, soltas[1:])), soltas
assert ordens[-1][1] == dict(evento="fim_jogo", pt="GG", en="GG", voz="gg.webm")
assert not any(d.get("estado") == "comenta" for _, d in correr(jogo(21), 600, modo="batalha grande"))  # a meio de uma batalha nao
f = jogo(por_jogo=99)
assert [d["pt"] for _, d in correr(f, 60, idade=1) if d.get("estado") == "comenta"] == ["De manha, { idade: 2 }"]  # a desta idade primeiro

# um pensamento de um acontecimento so sai se foi sorteado, e uma vez; uma reaccao sai sempre
for n in range(30, 34):
    f = jogo(n)
    dentro = {x["momento"] for x in f.sorteadas} - {"ao_acaso"}
    momentos = {200 + 40 * i: [e] for i, e in enumerate(["muito_ouro", "muita_comida", "poucas_tropas", "jogo_longo"])}
    sairam = [d["evento"] for _, d in correr(f, 700, momentos | {500: ["muito_ouro"]}) if "evento" in d]
    assert sairam == [e for e in ("muito_ouro", "muita_comida", "poucas_tropas", "jogo_longo") if e in dentro] + ["fim_jogo"], (sairam, dentro)
    feudal = [d.get("evento") or d["estado"] for _, d in correr(f, 30, modo="batalha grande", piscos=4, lutam=(5, 20)) if "repouso" not in d]
    assert feudal == ["batalha_feudal" if "batalha_feudal" in dentro else "furia", "fim_jogo"]
f = jogo(40)
ordens = [d for _, d in correr(f, 30, {4: ["tiro_mangonel"]}, baixas=5) if "evento" in d]
assert ordens[0]["pt"] == "Todos!" and ordens[0]["baixas"] == 5 and "voz" not in ordens[0]
assert [d["pt"] for _, d in correr(f, 30, {4: ["tiro_mangonel"]}, baixas=3) if "evento" in d] == ["Que tiro!", "GG"]
surpresa = [d for _, d in correr(f, 4, chat=["chat_7"]) if d.get("evento") == "chat_7"]
assert surpresa == [dict(evento="chat_7")] and f.sairam[-2]["momento"] == "chat_7"  # sem texto: a pagina faz so a cara
n = len(f.sairam)
correr(f, 700, {200: ["grito"]}, falha=True)
assert len(f.sairam) == n  # o que nao chegou ao OBS nao conta

# as contas: por jogo, e a soma de todos num ficheiro para o Excel
linhas = [json.loads(l) for l in (pasta / "jogo40" / "frases.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(linhas[0]["sorteadas"]) == 10 and linhas[1]["frase"] == "Todos!" and linhas[1]["tipo"] == REACCOES
tabela = list(csv.reader((pasta / "frases.csv").read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
assert [l[0] for l in tabela].count("Pensamento") == 24 and [l[0] for l in tabela].count("Reacção") == 7
totais = {l[0]: int(l[3]) for l in tabela if l[0].startswith("TOTAL")}
for tipo in ("Pensamento", "Reacção"):
    assert totais[f"TOTAL {tipo}"] == sum(int(l[3]) for l in tabela if l[0] == tipo) > 0
gg = next(l for l in tabela if l[2] == "GG")
assert int(gg[3]) > int(gg[4]) > 5  # nalguns destes jogos disse-o duas vezes
assert "1 pensamentos" not in f.resumo() and "10 sorteados" in f.resumo()
# uma frase que se apagou do ficheiro continua nas contas
g = Falas([x for x in F if x["pt"] != "GG"], pasta=pasta)
assert ";GG;" in g.tabela() and g.tabela().count("Solta 3;") == 1
# contas estragadas ou sem disco: segue
(pasta / "frases.json").write_text("{", encoding="utf-8")
assert len(jogo(50).sorteadas) == 10
sem_disco = Falas(F, pasta=pasta / "frases.json" / "x", jogo=pasta / "nada")
sem_disco.saiu(F[0])
print("ok")
