"""O que os jogadores escrevem no chat da partida, lido da gravacao que o jogo vai escrevendo enquanto se ve a partida.

O CaptureAge mostra a partida atrasada em relacao ao jogo. Por isso cada mensagem so sai daqui quando o relogio do
CaptureAge la chega, que e quando aparece no ecra.
"""
import json
import re
import struct

import registo

ACCAO, TEMPO, CAMARA, CHAT = 1, 2, 3, 4
ANTES = 32  # entre o cabecalho e a primeira operacao
ATRASO = 40  # segundos de jogo: o que se escreveu ha mais tempo ja saiu do ecra (quem abre a partida a meio)
CUMPRIMENTO = re.compile(r"\bgl\W{0,3}hf\b", re.I)
NUMEROS = {n: f"chat_{n}" for n in ("7", "11", "30", "43", "105", "106")}  # so quando a mensagem e o numero e mais nada
MAXIMO = 1 << 20  # nenhuma mensagem ou accao e maior do que isto: se for, perdeu-se o fio


def evento(texto):
    """O que o cao tem para dizer a esta mensagem, ou None."""
    if CUMPRIMENTO.search(texto):
        return "chat_glhf"
    return NUMEROS.get(re.sub(r"\W", "", texto))


class Chat:
    """Um por partida. `ver(relogio)` devolve as mensagens com reaccao que acabaram de aparecer no ecra."""

    def __init__(self, padrao, desde, avisar):
        self.padrao, self.desde, self.avisar = padrao, desde, avisar
        self.gravacao, self.espera, self.avisou = None, [], False

    def ver(self, relogio):
        """[(evento, texto)] ate este segundo do relogio do CaptureAge. Um erro nunca chega a camara."""
        if relogio is None:
            return []
        try:
            self._ler()
        except Exception as e:
            self._avisar_uma_vez(f"Nao consegui ler o chat dos jogadores ({e}).")
        prontas = [m for m in self.espera if m[0] <= relogio]
        self.espera = [m for m in self.espera if m[0] > relogio]
        return [m[1:] for m in prontas if relogio - m[0] <= ATRASO]

    def _ler(self):
        if not self.gravacao:
            feitas = registo.gravacoes(self.padrao, self.desde)
            if not feitas:
                return
            self.gravacao = Gravacao(max(feitas)[1])
        for segundos, dados in self.gravacao.ler():
            try:
                m = json.loads(dados.decode("utf-8", "replace"))
                texto, no_ecra = str(m["message"]), m["messageAGP"]
            except (ValueError, KeyError, TypeError):
                continue
            nome = evento(texto)
            if nome and no_ecra:  # sem isto e uma mensagem da partida anterior, que o jogo repete no inicio do ficheiro
                self.espera.append((segundos, nome, texto))

    def _avisar_uma_vez(self, texto):
        if not self.avisou:
            self.avisou = True
            self.avisar(texto)


class Gravacao:
    """Um ficheiro .aoe2record a crescer. `ler` continua onde ficou."""

    def __init__(self, ficheiro):
        self.ficheiro, self.onde, self.ms, self.perdida = ficheiro, 0, 0, False

    def ler(self):
        """[(segundos de jogo, mensagem)] que entraram no ficheiro desde a ultima vez."""
        if self.perdida:
            return []
        with open(self.ficheiro, "rb") as f:
            if f.seek(0, 2) < self.onde:  # o jogo recomecou o ficheiro
                self.onde = self.ms = 0
            f.seek(0)
            if not self.onde:
                inicio = f.read(4)
                corpo = struct.unpack("<I", inicio)[0] if len(inicio) == 4 else 0
                f.seek(corpo)
                resto = f.read(ANTES + 4)
                if not corpo or len(resto) < ANTES + 4:
                    return []  # o jogo ainda esta a escrever o cabecalho
                self.onde = corpo + ANTES
            f.seek(self.onde)
            dados = f.read()
        mensagens, i = [], 0
        while True:
            fim = self._operacao(dados, i, mensagens)
            if fim is None:
                break
            i = fim
        self.onde += i
        return mensagens

    def _operacao(self, d, i, mensagens):
        """Onde acaba a operacao que comeca em `i`, ou None se ainda nao esta toda no ficheiro."""
        if i + 12 > len(d):
            return None
        tipo, a, b = struct.unpack_from("<III", d, i)
        if tipo == ACCAO:
            fim = i + 12 + a
        elif tipo == TEMPO:
            fim = i + 8
            if b == 0:  # de vez em quando traz uma conferencia
                if i + 28 > len(d):
                    return None
                fim = i + (12 + 4 * 88 + 4 if struct.unpack_from("<I", d, i + 24)[0] else 36)
        elif tipo == CAMARA:
            fim = i + 16
        elif tipo == CHAT:
            fim, a = i + 12 + b, b
        else:
            self.perdida = True  # formato desconhecido: daqui para a frente nada e de fiar
            return None
        if tipo in (ACCAO, CHAT) and a > MAXIMO:
            self.perdida = True
            return None
        if fim > len(d):
            return None
        if tipo == TEMPO:
            self.ms += a
        elif tipo == CHAT:
            mensagens.append((self.ms / 1000, d[i + 12:fim]))
        return fim
