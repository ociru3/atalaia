"""As frases do cao: le-as do ficheiro da pagina (falas.js), sorteia as de cada jogo e conta quantas vezes cada uma sai.

Ha dois tipos. Os pensamentos sao piadas: em cada jogo entram so algumas, as que nao entram ha mais tempo, e cada uma sai no
maximo uma vez. As reaccoes saem sempre que a coisa acontece. As frases sao de quem faz a live: nao estao neste repositorio.

registos/frases.json  o que ja saiu, para a rotacao continuar no jogo seguinte
registos/frases.csv   o mesmo para abrir no Excel (estatisticas.bat)
registos/<jogo>/frases.jsonl  as sorteadas para esse jogo, e as que sairam, por ordem
"""
import csv
import io
import json
import os
import random
import re
import time
from pathlib import Path
from urllib.parse import unquote

from registo import PASTA

PENSAMENTOS, REACCOES, AO_ACASO = "pensamento", "reaccao", "ao_acaso"
_TEXTO = re.compile(r'"(?:[^"\\]|\\.)*"')


def ler(texto):
    """[frase] do falas.js, com tipo, momento, pt, en, voz, idade e de. Cada momento e cada frase ocupam a sua linha."""
    frases, tipo, momento = [], None, None
    for linha in texto.splitlines():
        if linha.startswith("const "):
            tipo = PENSAMENTOS if "PENSAMENTOS" in linha else REACCOES if "REACOES" in linha else None
            momento = None
        elif nome := re.match(r"  (\w+)\s*:\s*[\[{]", linha):
            momento = nome[1]
        elif tipo and momento and re.match(r"\s+\[", linha):
            try:
                textos = [json.loads(t) for t in _TEXTO.findall(linha)]
            except ValueError:
                continue
            opcoes = {k: int(v) for k, v in re.findall(r"\b(idade|de)\s*:\s*(\d+)", _TEXTO.sub("", linha))}
            pt, en, voz = (textos + ["", "", ""])[:3]
            if pt or en or voz:
                frases.append(dict(tipo=tipo, momento=momento, pt=pt, en=en, voz=voz, idade=opcoes.get("idade"), de=opcoes.get("de")))
    return frases


def ao_lado(pagina):
    """O falas.js ao lado da pagina que a fonte do OBS mostra (um caminho ou um endereco file://)."""
    return Path(unquote(re.sub(r"^file:/*(?=[A-Za-z]:|/)", "", pagina.split("?")[0]))).with_name("falas.js")


class Falas:
    """As de um jogo. Um disco cheio ou um ficheiro aberto no Excel nunca chegam a camara."""

    def __init__(self, frases, por_jogo=10, de_evento=4, pasta=PASTA, jogo=None, relogio=time.time, acaso=random):
        self.frases, self.pasta, self.jogo, self.relogio = frases, Path(pasta), jogo, relogio
        self.pensamentos = {f["momento"] for f in frases if f["tipo"] == PENSAMENTOS}
        self.sairam = []
        try:
            self.contas = json.loads((self.pasta / "frases.json").read_text(encoding="utf-8"))
            self.contas["frases"], self.contas["jogos"]
        except (OSError, ValueError, KeyError, TypeError):
            self.contas = dict(jogos=0, frases={})
        todas = [f for f in frases if f["tipo"] == PENSAMENTOS]
        acaso.shuffle(todas)
        todas.sort(key=lambda f: [self._conta(f)[k] for k in ("sorteada", "sorteios", "ultima")])  # as que nao entram ha mais tempo
        soltas, eventos = [f for f in todas if f["momento"] == AO_ACASO], [f for f in todas if f["momento"] != AO_ACASO]
        eventos = eventos[:max(de_evento, por_jogo - len(soltas))]
        self.sorteadas = (eventos + soltas)[:por_jogo]
        self.contas["jogos"] += 1
        for f in self.sorteadas:
            conta = self._conta(f)
            conta["sorteada"], conta["sorteios"] = self.relogio(), conta["sorteios"] + 1
        self._apontar(dict(sorteadas=[f["pt"] or f["en"] for f in self.sorteadas]))
        self._guardar()

    def entra(self, momento):
        """Uma reaccao entra sempre; um pensamento, so se foi sorteado e ainda nao saiu neste jogo."""
        return momento not in self.pensamentos or any(f["momento"] == momento for f in self._por_sair())

    def solta(self, idade):
        """Uma piada para um momento calmo, ou None. Primeiro as que so servem nesta idade."""
        servem = [f for f in self._por_sair() if f["momento"] == AO_ACASO and f["idade"] in (None, idade)]
        return min(servem, key=lambda f: f["idade"] is None, default=None)

    def frase(self, momento, idade=0, baixas=0):
        """A frase deste momento que nao sai ha mais tempo, ou None se o ficheiro nao tiver nenhuma que sirva."""
        de_onde = self._por_sair() if momento in self.pensamentos else self.frases
        servem = [f for f in de_onde if f["momento"] == momento and f["idade"] in (None, idade) and baixas >= (f["de"] or 0)]
        return min(servem, key=lambda f: (f["de"] is None, self._conta(f)["ultima"]), default=None)

    def saiu(self, frase):
        conta = self._conta(frase)
        conta["vezes"] += 1
        conta["jogos"] += frase not in self.sairam
        conta["ultima"] = self.relogio()
        self.sairam.append(frase)
        self._apontar(dict(tipo=frase["tipo"], momento=frase["momento"], frase=frase["pt"] or frase["en"] or frase["voz"]))
        self._guardar()

    def resumo(self):
        n = [sum(f["tipo"] == t for f in self.sairam) for t in (PENSAMENTOS, REACCOES)]
        return f"O cao teve {n[0]} pensamentos (de {len(self.sorteadas)} sorteados) e {n[1]} reaccoes."

    def tabela(self):
        """As contas de todas as frases, em CSV: os dois tipos separados, cada um com o seu total."""
        data = lambda s: time.strftime("%d/%m/%Y %H:%M", time.localtime(s)) if s else ""
        chaves = {_chave(f): f for f in self.frases}
        antigas = [dict(zip(("tipo", "momento", "pt", "voz"), k.split("|", 3)), en="") for k in self.contas["frases"] if k not in chaves]
        saida = io.StringIO()
        folha = csv.writer(saida, delimiter=";", lineterminator="\r\n")
        folha.writerow(["Tipo", "Momento", "Frase", "Vezes que saiu", "Jogos em que saiu", "Jogos em que foi sorteada", "Última vez"])
        for tipo, nome in ((PENSAMENTOS, "Pensamento"), (REACCOES, "Reacção")):
            linhas = [(f, self._conta(f)) for f in [*chaves.values(), *antigas] if f["tipo"] == tipo]
            for f, c in sorted(linhas, key=lambda x: -x[1]["vezes"]):
                folha.writerow([nome, f["momento"], f["pt"] or f["en"] or f["voz"], c["vezes"], c["jogos"],
                                c["sorteios"] if tipo == PENSAMENTOS else "", data(c["ultima"])])
            folha.writerow([f"TOTAL {nome}", "", f"{self.contas['jogos']} jogos", sum(c["vezes"] for _, c in linhas), "", "", ""])
        return saida.getvalue()

    def _por_sair(self):
        return [f for f in self.sorteadas if f not in self.sairam]

    def _conta(self, frase):
        return self.contas["frases"].setdefault(_chave(frase), dict(vezes=0, jogos=0, sorteios=0, sorteada=0, ultima=0))

    def _apontar(self, linha):
        if not self.jogo:
            return
        try:
            with open(Path(self.jogo) / "frases.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(dict(hora=time.strftime("%H:%M:%S", time.localtime(self.relogio())), **linha), ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _guardar(self):
        try:
            self.pasta.mkdir(parents=True, exist_ok=True)
            novo = self.pasta / "frases.json.novo"  # troca de uma vez: um corte de luz a meio nao perde as contas
            novo.write_text(json.dumps(self.contas, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(novo, self.pasta / "frases.json")
            (self.pasta / "frases.csv").write_text(self.tabela(), encoding="utf-8-sig", newline="")
        except OSError:
            pass  # aberto no Excel: fica para a frase seguinte


def _chave(f):
    return "|".join((f["tipo"], f["momento"], f["pt"].replace("|", "/"), f["voz"]))
