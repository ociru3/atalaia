"""O chat do YouTube, para quem ve a live poder por o cao a cantar com 106.

Usa a ligacao da caixa de chat do Restream que ja esta no OBS: o endereco dela le-se do OBS e nunca se escreve no
registo, porque da acesso ao chat. O Restream nao documenta esta ligacao; se um dia mudar, so isto deixa de funcionar.
"""
import json
import re
import threading
import time

import websocket  # vem com o obsws-python

ENDERECO = "wss://backend.chat.restream.io/ws/embed?token="
YOUTUBE = 13        # developers.restream.io/chat/event-sources
MENSAGENS = (4, 5)  # tipos de evento que sao conversa
SILENCIO = 60       # segundos; o Restream da sinal de vida de poucos em poucos segundos
PRAZO = 20          # segundos: depois disto o pedido ja nao vem a proposito


def codigo(enderecos):
    """O codigo da caixa de chat, tirado dos enderecos das fontes Browser do OBS, ou None."""
    for e in enderecos:
        achado = re.search(r"^https?://(?:[\w-]+\.)*restream\.io/[^#]*[?&]token=([\w.~%-]+)", e or "")
        if achado:
            return achado[1]
    return None


def pedido(linha):
    """"chat_106" se alguem escreveu so 106 no chat do YouTube."""
    try:
        m = json.loads(linha)
        p = m["payload"]
        certo = m["action"] == "event" and p["eventSourceId"] == YOUTUBE and p["eventTypeId"] in MENSAGENS
        texto = p["eventPayload"]["text"]
    except (ValueError, KeyError, TypeError):
        return None
    return "chat_106" if certo and re.sub(r"\W", "", str(texto)) == "106" else None


class ChatDaLive:
    """Ouve o chat a parte, para a camara nunca esperar por ele."""

    def __init__(self, codigo, avisar, ligar=websocket.create_connection, agora=time.monotonic):
        self.codigo, self.avisar, self.ligar, self.agora = codigo, avisar, ligar, agora
        self.pedidos, self.acabou, self.ligou = [], threading.Event(), False

    def comecar(self):
        threading.Thread(target=self._ouvir, daemon=True).start()
        return self

    def ver(self):
        """Os eventos pedidos desde a ultima vez, sem os que ja passaram de prazo."""
        pedidos, self.pedidos = self.pedidos, []
        return [nome for quando, nome in pedidos if self.agora() - quando <= PRAZO]

    def fechar(self):
        self.acabou.set()

    def _ouvir(self):
        espera, avisou = 5, False
        while not self.acabou.is_set():
            ligacao = None
            try:
                ligacao = self.ligar(ENDERECO + self.codigo, timeout=SILENCIO)
                while not self.acabou.is_set():
                    linha = ligacao.recv()
                    if not linha:
                        break
                    if not self.ligou:
                        self.ligou = True
                        self.avisar("Chat do YouTube ligado: 106 poe o cao a cantar.")
                    espera, nome = 5, pedido(linha)
                    if nome:
                        self.pedidos.append((self.agora(), nome))
            except Exception as e:
                if not avisou:
                    avisou = True  # so o tipo do erro: a mensagem pode trazer o endereco
                    self.avisar(f"O chat do YouTube nao respondeu ({type(e).__name__}); continuo a tentar.")
            finally:
                if ligacao:
                    try:
                        ligacao.close()
                    except Exception:
                        pass
            self.acabou.wait(espera)
            espera = min(espera * 2, 120)
