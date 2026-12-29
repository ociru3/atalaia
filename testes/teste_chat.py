"""Testa o que os jogadores e o YouTube escrevem: a leitura da gravacao a crescer, a hora certa, e os 10 minutos do 106."""
import json
import os
import struct
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "atalaia"))

from cao import Cao
from chat import Chat, evento
from chat_live import ChatDaLive, codigo, pedido

for texto, certo in {"glhf": "chat_glhf", "GL HF": "chat_glhf", "no can see chat, but glhf": "chat_glhf", "gl, hf!": "chat_glhf",
                     "11": "chat_11", "105": "chat_105", " 7 ": "chat_7", "30": "chat_30", "43": "chat_43", "106!": "chat_106",
                     "7 vils": None, "1": None, "107": None, "glgl": None, "gg": None, "": None}.items():
    assert evento(texto) == certo, texto


def tempo(ms, conferencia=False):
    return struct.pack("<III", 2, ms, 0) + bytes(12) + struct.pack("<I", 1) + bytes(12 + 4 * 88 + 4 - 28) if conferencia else struct.pack("<III", 2, ms, 1)[:8]


def mensagem(texto, no_ecra=True, jogador=1):
    d = json.dumps(dict(player=jogador, channel=0, message=texto, messageAGP=texto if no_ecra else "")).encode()
    return struct.pack("<III", 4, 0xFFFFFFFF, len(d)) + d


# a sincronizacao sem conferencia ocupa 8 bytes: o que vem a seguir nunca comeca por zero
accao = struct.pack("<II", 1, 5) + b"\x03abcd" + bytes(4)
camara = struct.pack("<I", 3) + bytes(12)
cabeca = struct.pack("<I", 100) + bytes(96) + bytes(32)
partes = [cabeca[:50], cabeca[50:] + mensagem("106", False), tempo(5000, True) + accao + mensagem("glhf"), camara + tempo(20000) + mensagem("ola"),
          mensagem("7")[:20], mensagem("7")[20:] + tempo(100000) + mensagem("106", jogador=2), tempo(1000)]
pasta = Path(tempfile.mkdtemp())
(pasta / "antiga.aoe2record").write_bytes(b"x" * 300)
os.utime(pasta / "antiga.aoe2record", (1000, 1000))
avisos = []
c = Chat(str(pasta / "*.aoe2record"), time.time() - 5, avisos.append)
assert c.ver(3) == []  # ainda nao ha gravacao
f = pasta / "rec.aoe2record"
vistas = []
for n, parte in enumerate(partes):
    with open(f, "ab") as g:
        g.write(parte)
    vistas += [(n, *v) for v in c.ver([0, 0, 4, 5, 24, 25, 124][n])]
assert vistas == [(3, "chat_glhf", "glhf"), (5, "chat_7", "7")], vistas  # a da partida anterior nao conta, nem a que o ecra ainda nao mostrou
assert c.ver(None) == [] and c.ver(126) == [("chat_106", "106")] and c.ver(130) == [] and avisos == []
# quem abre a partida a meio nao ouve o que ja saiu do ecra
assert Chat(str(pasta / "*.aoe2record"), time.time() - 5, avisos.append).ver(130) == [("chat_106", "106")]
# uma avaria so se diz uma vez, e nunca para a camara
c = Chat(str(pasta / "*.aoe2record"), time.time() - 5, avisos.append)
c._ler = lambda: 1 / 0
assert c.ver(5) == c.ver(6) == [] and len(avisos) == 1

# --- quando o cao responde
CFG = json.loads((RAIZ / "config.exemplo.json").read_text(encoding="utf-8"))["cao"]


def correr(chat, momentos={}, pedidas=None, ate=60, inicio=0, falha=()):
    t, feitas = [inicio], []

    def pedir(d):
        if "repouso" not in d:
            if t[0] in falha:
                raise RuntimeError
            feitas.append((t[0], d.get("evento") or d["estado"]))
    cao = Cao(CFG, pedir, lambda: t[0], lambda _: None, pedidas)
    while t[0] < ate:
        cao.ver("movimento", momentos.get(t[0], []), chat=chat.get(t[0], []))
        t[0] += 2
    return feitas


assert correr({4: ["chat_7"]}) == [(4, "chat_7")]
assert correr({4: ["chat_106"]}, {4: ["castelo_atacado"]}) == [(4, "chat_106")]  # canta logo; a frase chegaria tarde
assert correr({6: ["chat_106"]}, {4: ["castelo_atacado"]}) == [(4, "castelo_atacado"), (8, "chat_106")]  # so espera que ele se cale
assert correr({4: ["chat_7"], 6: ["chat_7"]}) == [(4, "chat_7")]  # os dois jogadores
assert correr({4: ["chat_105", "chat_11"]}) == [(4, "chat_105"), (10, "chat_11")]
f = correr({n: ["chat_106"] for n in range(10, 1300, 10)}, ate=1300)
assert f == [(10, "chat_106"), (610, "chat_106"), (1210, "chat_106")], f
pedidas = {}  # os 10 minutos nao recomecam com a partida seguinte
assert correr({10: ["chat_106"]}, pedidas=pedidas) and not correr({310: ["chat_106"]}, pedidas=pedidas, inicio=300, ate=400)
assert correr({612: ["chat_106"]}, pedidas=pedidas, inicio=600, ate=700) == [(612, "chat_106")]
assert correr({10: ["chat_106"], 400: ["chat_106"]}, ate=420, falha=(10,)) == [(400, "chat_106")]  # nao chegou a cantar: nao gasta a vez
f = correr({10: ["chat_106"]}, {40: ["tiro_mangonel"], 60: ["trebs_abertas"], 100: ["trebs_abertas"], 160: ["trebs_abertas"]}, ate=200)
assert f == [(10, "chat_106"), (40, "tiro_mangonel"), (60, "trebs_abertas"), (160, "trebs_abertas")], f

# --- o chat do YouTube
assert codigo(["file:///D:/x.html", None, "https://embed.chat.restream.io/x?a=1&token=ab-12_c&y=2"]) == "ab-12_c"
assert codigo(["https://chat.restream.io/embed?token=zz"]) == "zz"
assert codigo(["https://mau.com/restream.io/?token=zz", "https://restream.io.mau.com/?token=zz", ""]) is None


def frame(texto, fonte=13, tipo=5, accao="event"):
    return json.dumps(dict(action=accao, payload=dict(eventSourceId=fonte, eventTypeId=tipo, eventPayload=dict(text=texto))))


assert pedido(frame("106")) == pedido(frame(" 106 ", tipo=4)) == "chat_106"
for outra in (frame("106", 2), frame("1066"), frame("106", tipo=7), frame("106", accao="x"), frame(None), '{"action":"heartbeat"}', "x", "[]"):
    assert pedido(outra) is None, outra


class Ligacao:
    def __init__(self, linhas): self.linhas = list(linhas)
    def close(self): pass
    def recv(self):
        if not self.linhas:
            chat.fechar()
            raise ConnectionError("wss://x?token=segredo")
        return self.linhas.pop(0)


ligacoes, ditos = [Ligacao([frame("ola"), frame("106")])], []
chat = ChatDaLive("segredo", ditos.append, lambda *a, **k: ligacoes.pop(0), lambda: agora[0])
agora = [100]
chat._ouvir()
assert chat.ver() == ["chat_106"] and chat.ver() == []
assert len(ditos) == 2 and not any("segredo" in d for d in ditos), ditos  # o codigo nunca vai para o registo
chat.pedidos = [(100, "chat_106")]
agora[0] = 121
assert chat.ver() == []
print("ok")
