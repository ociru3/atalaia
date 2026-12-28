"""Painel "Stream Information" do Restream dentro do OBS: nome e descricao da live.

O botao Update do painel actualiza o YouTube e a Twitch de uma vez.
"""
import re

CABECALHO = "Jogos desta live | Age of Empires II: DE | 1v1 Ranked"


def _tempo(s):
    h, m, s = int(s) // 3600, int(s) // 60 % 60, int(s) % 60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def descricao(base, jogos, maximo):
    """Texto base (hashtags) e um jogo por linha. O que nao couber fica de fora.

    `jogos`: [(segundos desde o inicio da live, "A vs B", mapa)]
    """
    texto = f"{base}\n\n{CABECALHO}" if jogos else base
    for i, (s, nomes, mapa) in enumerate(jogos):
        s = 0 if i == 0 and s < 120 else s  # o YouTube so cria capitulos se o primeiro for 0:00
        linha = re.sub(r"[<>\r\n]", "", f"{_tempo(s)} {nomes}" + (f" ({mapa})" if mapa else ""))
        if len(texto) + 1 + len(linha) > maximo:
            break
        texto += "\n" + linha
    return texto


class Painel:
    def __init__(self, cfg, janelas, dormir, log, falhou=lambda: None):
        """`falhou`: guarda a imagem do OBS quando um campo nao aceita o texto, para se perceber porque."""
        self.cfg, self.jan, self.dormir, self.log, self.falhou = cfg, janelas, dormir, log, falhou

    def _escrever(self, campo, texto):
        """Tenta duas vezes: o painel, que e uma pagina, as vezes perde a primeira."""
        ficou = self._escrever_uma_vez(campo, texto)
        return ficou if ficou == texto else self._escrever_uma_vez(campo, texto)

    def _escrever_uma_vez(self, campo, texto):
        """Escreve num campo e devolve o que la ficou, lido outra vez."""
        if not self.jan.clicar(self.jan.OBS, *self.cfg[campo]):
            raise RuntimeError("o OBS nao esta a frente")
        self.dormir(0.3)
        self.jan.copiar(texto)
        self.jan.ctrl("A")
        self.jan.ctrl("V")
        self.dormir(0.7)
        self.jan.copiar("")
        self.jan.ctrl("A")
        self.jan.ctrl("C")
        self.dormir(0.3)
        return self.jan.colado().replace("\r\n", "\n").strip()

    def actualizar(self, titulo, texto, carregar=True):
        """Preenche o painel e carrega em Update. Tenta tres vezes: outra janela pode tirar o OBS da frente."""
        for tentativa in range(1, 4):
            if self._actualizar_uma_vez(titulo, texto, carregar, tentativa):
                return True
            if tentativa < 3:
                self.dormir(3)
        return False

    def _guardar_imagem(self):
        if self.jan.a_frente(self.jan.OBS):  # so o OBS: nunca outra janela do utilizador
            self.falhou()

    def _actualizar_uma_vez(self, titulo, texto, carregar, tentativa):
        """So carrega em Update se os campos ficaram certos."""
        try:
            if not self.jan.trazer(self.jan.OBS):
                raise RuntimeError("nao encontrei a janela do OBS")
            self.jan.maximizar(self.jan.OBS)
            # Com outro tamanho de janela, estes cliques podiam cair em "Start Streaming".
            agora, medido = self.jan.tamanho(self.jan.OBS), self.cfg["tamanho_da_janela"]
            if any(abs(a - m) > m * 0.02 for a, m in zip(agora, medido)):
                raise RuntimeError(f"a janela do OBS mede {agora} e nao {medido}; maximize-a ou corra calibrar_painel")
            self.jan.clicar(self.jan.OBS, *self.cfg["separador"])
            self.dormir(1)
            if titulo:
                ficou = self._escrever("titulo", titulo)
                if ficou != titulo:
                    self._guardar_imagem()
                    raise RuntimeError(f"o campo do titulo ficou com {len(ficou)} letras em vez de {len(titulo)}")
            ficou = self._escrever("descricao", texto)
            if ficou != texto and len(ficou) >= 100 and texto.startswith(ficou):
                texto = ficou.rsplit("\n", 1)[0]  # o campo aceita menos: tira a linha cortada
                ficou = self._escrever("descricao", texto)
            if ficou != texto:
                self._guardar_imagem()
                raise RuntimeError(f"o campo da descricao ficou com {len(ficou)} letras em vez de {len(texto)}")
            if carregar:
                if not self.jan.clicar(self.jan.OBS, *self.cfg["update"]):
                    raise RuntimeError("o OBS saiu da frente antes do Update")
                self.dormir(self.cfg["segundos_depois_do_update"])
                self.log("Restream: carreguei em Update.")
            else:
                self.log("Restream: painel preenchido, sem carregar em Update.")
            return True
        except Exception as e:
            self.log(f"Restream: painel nao actualizado, tentativa {tentativa} de 3 ({e}).")
            return False
