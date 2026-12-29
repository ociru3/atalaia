"""Jogos 1v1 a decorrer de um cla ou dos jogadores favoritos, lidos da API publica do aoe2companion.com (gratuita, sem chave).

O site pede uso moderado: os membros sao lidos uma vez por live e os jogos so quando ha que escolher.
"""
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime
from http.client import HTTPException

from camara import VERSAO

API = "https://data.aoe2companion.com/api/"
RANKED = ("rm_1v1", "ew_1v1", "dm_1v1")


def buscar(caminho, parametros):
    pedido = urllib.request.Request(API + caminho + "?" + urllib.parse.urlencode(parametros), headers={"User-Agent": f"Atalaia/{VERSAO}"})
    with urllib.request.urlopen(pedido, timeout=15) as r:
        return json.load(r)


def ler_folha(numero):
    """A primeira coluna de uma folha do Google que qualquer pessoa com o link possa ver."""
    with urllib.request.urlopen(f"https://docs.google.com/spreadsheets/d/{numero}/export?format=csv", timeout=10) as r:
        if "csv" not in r.headers.get("Content-Type", ""):
            raise ValueError("a folha nao esta partilhada com quem tem o link")  # o Google responde com a pagina de entrada
        return [linha[0] for linha in csv.reader(r.read().decode("utf-8-sig").splitlines()) if linha]


class Cla:
    def __init__(self, cfg, buscar=buscar, relogio=time.time):
        self.cfg, self.buscar, self.relogio, self._membros = cfg, buscar, relogio, None

    def membros(self):
        if not self._membros:
            ids, pagina = set(), 1
            while pagina <= 10:
                r = self.buscar("profiles", dict(clan=self.cfg["nome"], page=pagina))
                ids |= {p["profileId"] for p in r["profiles"] if p["clan"] == self.cfg["nome"]}
                if not r.get("hasMore"):
                    break
                pagina += 1
            self._membros = ids
        return self._membros

    def jogos(self):
        """[(jogo, endereco)] dos 1v1 ranked a decorrer, ou None se o site nao respondeu."""
        try:
            membros = self.membros()
            if not membros:
                return []
            r = self.buscar("matches", dict(profile_ids=",".join(map(str, sorted(membros))), use_enums="true", page=1, per_page=50))
            return self._a_decorrer(r["matches"], membros)
        except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
            return None

    def _a_decorrer(self, partidas, membros):
        jogos, ocupados = [], set()
        for m in sorted(partidas, key=lambda m: m["started"], reverse=True):
            pessoas = [p for t in m["teams"] for p in t["players"]]
            do_cla = {p["profileId"] for p in pessoas} & membros
            # Ha partidas que ficam sem fim no site: so conta a mais recente de cada membro.
            antiga = do_cla & ocupados
            ocupados |= do_cla
            idade = self.relogio() - datetime.fromisoformat(m["started"].replace("Z", "+00:00")).timestamp()
            if antiga or m["finished"] or m.get("abandoned") or idade > self.cfg["minutos_maximos"] * 60:
                continue
            if len(pessoas) != 2 or m["leaderboardId"] not in RANKED:
                continue
            jogadores = [dict(cor=p.get("color"), pais=p.get("country") or "", nome=p["name"], elo=p.get("rating") or 0,
                              stream=False, cla=p["profileId"] in membros) for p in pessoas]
            jogos.append((dict(mapa=m.get("mapName") or "", id=f"cla {m['matchId']}", jogadores=jogadores, ranked_1v1=True,
                               espera=idade < self.cfg["segundos_ate_abrir"]), f"aoe2de://1/{int(m['matchId'])}"))
        return jogos


class Favoritos(Cla):
    """Os jogadores do ficheiro favoritos.txt. E lido em cada escolha: pode ser mudado com a live no ar.

    Uma linha por jogador: o nome no jogo, o numero do perfil no aoe2companion.com ou o endereco dessa pagina.
    Uma linha com o link de uma folha do Google junta os jogadores que la estiverem.
    """
    DESCANSO = 60  # segundos entre duas leituras da folha

    def __init__(self, cfg, ficheiro, avisar=print, ler_folha=ler_folha, **k):
        super().__init__(cfg, **k)
        self.ficheiro, self.avisar, self.perfis, self.ler_folha = ficheiro, avisar, {}, ler_folha
        self.copia = ficheiro.with_name("favoritos_folha.txt")  # a ultima folha lida, para quando a internet falhar
        self.lida, self.estado = None, None

    def linhas(self):
        juntas = []
        for linha in _uteis(self.ficheiro):
            folha = re.search(r"docs\.google\.com/spreadsheets/d/([\w-]+)", linha)
            juntas += self._da_folha(folha.group(1)) if folha else [linha]
        return list(dict.fromkeys(juntas))

    def _da_folha(self, numero):
        if self.lida is None or self.relogio() - self.lida >= self.DESCANSO:
            self.lida = self.relogio()
            try:
                nomes = self.ler_folha(numero)
                self.copia.write_text("\n".join(nomes), encoding="utf-8")
                estado = "Favoritos lidos da folha do Google."
            except (OSError, HTTPException, ValueError, csv.Error) as e:
                estado = f"Nao consegui ler a folha dos favoritos ({e}); uso a ultima copia."
            if estado != self.estado:
                self.avisar(estado)
                self.estado = estado
        return _uteis(self.copia)

    def membros(self):
        return {self.perfis[n] for n in self.linhas() if self._perfil(n)}

    def _perfil(self, nome):
        if nome not in self.perfis:
            numero = re.search(r"(?:^|/profile/|/players/)(\d{4,})/?$", nome)
            if numero:
                self.perfis[nome] = int(numero.group(1))
            else:
                achados = [p for p in self.buscar("profiles", dict(search=nome, page=1))["profiles"] if nome.lower() in _nomes(p["name"])]
                # Ha varias contas com o mesmo nome: a verificada, senao a que tem mais jogos
                melhor = max(achados, key=lambda p: (bool(p.get("verified")), int(p.get("games") or 0)), default=None)
                self.perfis[nome] = melhor and melhor["profileId"]
                self.avisar(f"Favorito '{nome}': " + (f"{melhor['name']} ({melhor['country']}), perfil {melhor['profileId']}." if melhor
                                                     else "nao encontrei esse nome no aoe2companion.com."))
        return self.perfis[nome]


def _uteis(ficheiro):
    try:
        texto = ficheiro.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    return [linha.strip() for linha in texto.splitlines() if linha.strip() and not linha.strip().startswith("#")]


def _nomes(nome):
    """"Lucho (wR.Lucho)" -> os dois nomes por que o jogador e conhecido, em minusculas."""
    partes = re.fullmatch(r"(.+?) \((.+)\)", nome)
    return {x.lower() for x in (nome, *(partes.groups() if partes else ()))}
