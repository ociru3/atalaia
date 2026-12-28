"""Jogos 1v1 a decorrer de um cla, lidos da API publica do aoe2companion.com (gratuita, sem chave).

O site pede uso moderado: os membros sao lidos uma vez por live e os jogos so quando ha que escolher.
"""
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime

API = "https://data.aoe2companion.com/api/"
RANKED = ("rm_1v1", "ew_1v1", "dm_1v1")


def buscar(caminho, parametros):
    pedido = urllib.request.Request(API + caminho + "?" + urllib.parse.urlencode(parametros), headers={"User-Agent": "Atalaia/1.1"})
    with urllib.request.urlopen(pedido, timeout=15) as r:
        return json.load(r)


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
        except (OSError, ValueError, KeyError, TypeError):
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
