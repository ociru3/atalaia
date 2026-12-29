"""Registo de cada jogo, para comparar mais tarde as escolhas da camara com o jogo gravado.

registos/<data>_<jogadores>/ tem:
  jogo.json       jogadores, mapa, endereco (inclui o id do jogo), configuracao e nome da gravacao do jogo
  decisoes.jsonl  uma linha por leitura: o que se viu, o que se escolheu e porque
  <segundos>.jpg  relogio do jogo e minimapa, sempre que a camara muda de assunto ou de sitio
  <segundos>_<momento>.jpg  o ecra inteiro quando o cao reagiu a um grande momento
registos/live.json existe enquanto ha uma live no ar.
registos/escolhas.jsonl tem, por cada escolha, a lista de jogos que o site mostrava.
"""
import glob
import json
import os
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "registos"


def guardar_falha(imagem, nome=""):
    """Guarda em registos/_falhas o ecra em que algo correu mal. Ficam os 50 mais novos."""
    try:
        pasta = PASTA / "_falhas"
        pasta.mkdir(parents=True, exist_ok=True)
        imagem.convert("RGB").save(pasta / f"{time.strftime('%Y-%m-%d_%H%M%S')}{nome}.jpg")
        for velha in sorted(pasta.glob("*.jpg"))[:-50]:
            velha.unlink()
    except OSError:
        pass


class Registo:
    def __init__(self, jogo, endereco, cfg, pasta=PASTA, relogio=time.time):
        self.relogio, self.inicio = relogio, relogio()
        nomes = re.sub(r"[^\w-]+", "_", " vs ".join(j["nome"] for j in jogo["jogadores"]))[:60]
        self.pasta = Path(pasta) / f"{time.strftime('%Y-%m-%d_%H%M%S', time.localtime(self.inicio))}_{nomes}"
        self.imagens, self.ultima_imagem, self.ultimo, self.momentos = 0, -99, None, []
        self.maximo_imagens = cfg["registo"]["imagens_por_jogo"]
        try:
            self.pasta.mkdir(parents=True, exist_ok=True)
            limpar(Path(pasta), cfg["registo"]["jogos_guardados"], self.inicio)
            dados = dict(inicio=time.strftime("%Y-%m-%d %H:%M:%S %z", time.localtime(self.inicio)), endereco=endereco, jogo=jogo, config=cfg)
            (self.pasta / "jogo.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass  # sem disco ou sem permissao: o registo nunca pode parar a live

    def decisao(self, modo, ponto, clique, piscos, regioes, unidades, imagem, contas=None, recursos=None, parados=None, baixas=None):
        """`clique`: True (camara movida), False (CaptureAge nao estava a frente) ou None (ja la estava).

        `contas`: (tropas, aldeoes) de cada jogador, se se leram; `recursos`: (comida, ouro, idade); `parados`: segundos de Town Center parado;
        `baixas`: (relogio, mortes, matou, aldeoes mortos, aldeoes que matou, valor do exercito), a ultima leitura.
        """
        s = round(self.relogio() - self.inicio, 1)
        linha = dict(s=s, hora=time.strftime("%H:%M:%S", time.localtime(self.relogio())), modo=modo, ponto=_curto(ponto), clique=clique,
                     piscos=[_curto(p) for p in piscos], unidades=unidades,
                     regioes=[dict(batalha=b, unidades=round(u), ponto=_curto(p), tropas=t) for b, u, p, t, *_ in regioes])
        if contas and any(contas):
            linha["contas"] = contas
        if recursos:
            linha["recursos"] = recursos
        if parados and any(parados):
            linha["parados"] = parados
        if baixas and any(baixas):
            linha["baixas"] = [[b[0], *b[1]] if b else None for b in baixas]
        novo = (modo, _curto(ponto, 1))
        try:
            if novo != self.ultimo and s - self.ultima_imagem >= 3 and self.imagens < self.maximo_imagens:
                linha["imagem"] = f"{int(s):05}.jpg"
                imagem().save(self.pasta / linha["imagem"], quality=85)
                self.ultimo, self.ultima_imagem, self.imagens = novo, s, self.imagens + 1
            with open(self.pasta / "decisoes.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(linha, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def momento(self, nome, ecra):
        """Guarda o ecra inteiro de um grande momento, para se conferir depois se aconteceu mesmo."""
        if self.momentos.count(nome) >= 4 or len(self.momentos) >= 24:
            return
        self.momentos.append(nome)
        try:
            ecra.convert("RGB").save(self.pasta / f"{int(self.relogio() - self.inicio):05}_{nome}.jpg", quality=80)
        except Exception:
            pass

    def fechar(self, padrao):
        """Aponta o ficheiro .aoe2record que o jogo gravou desta partida (o que ainda crescia desde que ela abriu)."""
        try:
            feitos = gravacoes(padrao, self.inicio)
            ficheiro = self.pasta / "jogo.json"
            dados = json.loads(ficheiro.read_text(encoding="utf-8"))
            dados["fim"] = time.strftime("%Y-%m-%d %H:%M:%S %z", time.localtime(self.relogio()))
            dados["gravacao"] = max(feitos)[1] if feitos else None
            ficheiro.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        except (OSError, ValueError):
            pass


def escolha(jogo, lista, feitos, falhas, enderecos):
    """Junta a registos/escolhas.jsonl todos os jogos que o site mostrava, para se poder conferir a prioridade."""
    vistos = [dict(id=j["id"], jogadores=[[p["nome"], p["elo"], p["pais"], p["stream"]] for p in j["jogadores"]],
                   ranked_1v1=j["ranked_1v1"], espera=j["espera"], ja_visto=enderecos.get(j["id"]) in feitos,
                   falhas=falhas.get(enderecos.get(j["id"]), 0)) for j in lista]
    linha = dict(hora=time.strftime("%Y-%m-%d %H:%M:%S %z"), escolhido=jogo["id"], lista=vistos)
    try:
        PASTA.mkdir(parents=True, exist_ok=True)
        with open(PASTA / "escolhas.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except OSError:
        pass


def live_comecou(agora=None):
    """Guarda a hora de inicio: se o programa parar a meio, a live retomada sabe desde quando esta no ar."""
    agora = agora or time.time()
    _guardar_live(dict(inicio=agora, visto=agora))


def live_continua():
    d = _ler_live()
    if d:
        _guardar_live(dict(d, visto=time.time()))


def live_acabou():
    try:
        (PASTA / "live.json").unlink(missing_ok=True)
    except OSError:
        pass


def live_em_curso(agora):
    """Hora de inicio da live que ficou no ar, ou None se o registo ja e antigo."""
    d = _ler_live()
    return d["inicio"] if d and 0 <= agora - d["visto"] < 3 * 3600 else None


def _ler_live():
    try:
        d = json.loads((PASTA / "live.json").read_text(encoding="utf-8"))
        return d if d["inicio"] <= d["visto"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _guardar_live(d):
    try:
        PASTA.mkdir(parents=True, exist_ok=True)
        (PASTA / "live.json").write_text(json.dumps(d), encoding="utf-8")
    except OSError:
        pass


def desde(hora, pasta=PASTA):
    """[(inicio, endereco, jogo, acabou)] dos jogos acompanhados desde essa hora, por ordem."""
    jogos = []
    for ficheiro in sorted(Path(pasta).glob("*/jogo.json")):
        try:
            d = json.loads(ficheiro.read_text(encoding="utf-8"))
            inicio = datetime.strptime(d["inicio"], "%Y-%m-%d %H:%M:%S %z").timestamp()
            if inicio < hora:
                continue
            decisoes = ficheiro.with_name("decisoes.jsonl")
            linhas = decisoes.read_text(encoding="utf-8").splitlines() if decisoes.exists() else []
            acabou = bool(linhas) and json.loads(linhas[-1])["modo"] == "fim do jogo"
            jogos.append((inicio, d["endereco"], d["jogo"], acabou))
        except (OSError, ValueError, KeyError):
            pass  # um registo estragado nao pode impedir a live de continuar
    return jogos


def gravacoes(padrao, desde):
    """[(hora, ficheiro)] das gravacoes que o jogo escreveu desde essa hora."""
    feitas = [(os.path.getmtime(f), f) for f in glob.glob(os.path.expandvars(padrao))]
    return [f for f in feitas if f[0] >= desde]


def limpar(pasta, guardar, agora):
    """Apaga os registos mais antigos, so os que este programa criou.

    Os das ultimas 24 horas ficam sempre: uma live comprida passa dos `guardar`, e a descricao final de uma live
    retomada sai deles.
    """
    nossos = sorted(p for p in pasta.iterdir() if p.is_dir() and re.match(r"\d{4}-\d\d-\d\d_\d{6}_", p.name))
    ontem = time.strftime("%Y-%m-%d_%H%M%S", time.localtime(agora - 24 * 3600))
    for p in nossos[:max(0, len(nossos) - guardar)]:
        if p.name < ontem:
            shutil.rmtree(p, ignore_errors=True)


def _curto(ponto, casas=3):
    return [round(v, casas) for v in ponto] if ponto else None
