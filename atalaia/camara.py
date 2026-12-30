"""O que o programa automatico e o assistente tem em comum: olhar para o CaptureAge, decidir e mover a camara.

Nada aqui fala com o OBS, com o browser ou com o jogo.
"""
import json
import time
from pathlib import Path

from PIL import Image

import minimapa

VERSAO = "1.24"
RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config.json"
PARAR = RAIZ / "parar.txt"  # criar este ficheiro faz o mesmo que Ctrl+C
ACABAR = RAIZ / "terminar-no-fim.txt"  # o mesmo, mas so depois do jogo em curso e das estatisticas
TERMINAR = RAIZ / "terminar.txt"  # criar este ficheiro fecha a live como se os jogos tivessem acabado


class Terminar(BaseException):
    """A pessoa pediu para fechar a live. Como o Ctrl+C, atravessa os `except Exception` do caminho."""


def log(msg):
    linha = f"{time.strftime('%d/%m %H:%M:%S')}  {msg}"
    print(linha, flush=True)
    with open(RAIZ / "autostream.log", "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def ler_config():
    """O config.json da pessoa. O que la faltar, por ser de uma versao anterior, vem do exemplo."""
    exemplo = (RAIZ / "config.exemplo.json").read_text(encoding="utf-8")
    if not CONFIG.exists():
        CONFIG.write_text(exemplo, encoding="utf-8")
    return _completar(json.loads(CONFIG.read_text(encoding="utf-8")), json.loads(exemplo))


def _completar(meu, exemplo):
    return {**exemplo, **{k: _completar(v, exemplo[k]) if isinstance(v, dict) and isinstance(exemplo.get(k), dict) else v for k, v in meu.items()}}


class Camara:
    """Decide para onde olhar a partir do minimapa e pede para la ir com `mover`."""

    def __init__(self, cfg, agora, mover, nome="", cor=None):
        self.cfg, self.agora, self.mover = cfg, agora, mover
        self.economia_de = "economia" + (f" de {nome}" if nome else "")
        self.cor = cor if cor != 7 else None
        self.tensao = minimapa.Tensao(**cfg["tensao"])
        a = cfg["ataques"]
        self.ataques = minimapa.Ataques(a["troca"], a["piscos_batalha"], a["tolerancia"], a["tropas_batalha"], a["tropas_de_cada_lado"])
        self.economia = minimapa.Economia(cfg["segundos_por_zona_economica"])
        self.tropas = None
        self.modo, self.ultimo_clique, self.clicado, self.em_combate = None, None, 0, False

    def passo(self, imagens, px, cores, tropas=None):
        """Uma leitura: `px` sao os pixeis da primeira imagem; `tropas`: ver `ecras.tropas`. Devolve o que o registo precisa de `decisao`."""
        tamanho = imagens[0].size
        self.tropas = tropas or self.tropas  # sem leitura, vale a ultima boa
        movimento = self.tensao.ver(imagens[0], self.agora(), px)
        ataque = self.ataques.ver([minimapa.ler(i, cores) for i in imagens], tamanho, self.agora(), self.tropas)
        if ataque:
            ponto, novo = ataque[0], "batalha grande" if ataque[1] else "ataque"
        else:
            ponto, novo = movimento, "movimento de tropas" if movimento else self.economia_de
        if not ponto:
            ponto = self.economia.ver(minimapa.agrupar(px, tamanho), self.cor, self.agora())
        if novo != self.modo:
            log(f"Camara: {novo}")
            self.modo = novo
        # Nao repete cliques quase no mesmo sitio, para a imagem nao tremer; confirma a cada 30 s.
        movida = None
        junto = bool(ponto and self.ultimo_clique) and _junto(ponto, self.ultimo_clique, .02 if ataque else .04)
        # Depois de mostrar um combate, da tempo ao publico para o ver; de zonas calmas sai logo.
        # Acompanhar o mesmo combate, que se desloca, nao e sair dele: basta metade do tempo.
        espera = self.cfg["segundos_minimos_no_combate"] if self.em_combate else 0
        if ataque and self.ultimo_clique and _junto(ponto, self.ultimo_clique, .13):
            espera *= .6
        cedo = self.agora() - self.clicado < espera
        if ponto and not cedo and not (junto and self.agora() - self.clicado < 30):
            movida = self.mover(ponto)
            if movida:
                self.ultimo_clique, self.clicado, self.em_combate = ponto, self.agora(), ataque is not None
        unidades = {}
        for cor in px.values():
            unidades[cor] = unidades.get(cor, 0) + 1
        unidades.pop(minimapa.DESCONHECIDO, None)
        return novo, ponto, movida, self.ataques.novos, self.ataques.regioes, unidades


class Mira:
    """Confere se a camara fica onde se clicou, pelo rectangulo branco do minimapa, e corrige o que faltar.

    No PC onde isto se mediu fica no sitio certo, ao pixel. Noutro ecra pode haver um desvio sempre igual: ao fim de
    alguns cliques desconta-o.
    """

    MEDIDAS, MINIMO, MAXIMO = 5, .006, .05  # quantos cliques para concluir; desvios em fraccoes do minimapa

    def __init__(self):
        self.acerto, self.desvios = (0, 0), []
        self.alvo, self.quando, self.conferida = None, 0, False

    def apontar(self, ponto, agora):
        """Onde clicar para a camara ficar em `ponto`."""
        # Ao pe das beiras o CaptureAge nao deixa a camara sair do mapa: esses cliques nao servem de medida.
        self.alvo, self.quando = ponto if abs(ponto[0] - .5) + abs(ponto[1] - .5) < .3 else None, agora
        return ponto[0] + self.acerto[0], ponto[1] + self.acerto[1]

    def ver(self, mapa, agora):
        """`mapa()`: o minimapa sem o encolher. So olha uma vez por clique, depois de a camara la chegar."""
        if not self.alvo or not 1 <= agora - self.quando < 10:
            return
        alvo, self.alvo = self.alvo, None
        try:
            centro = minimapa.moldura(mapa())
        except Exception:
            return
        if not centro:
            return
        self.desvios.append((centro[0] - alvo[0], centro[1] - alvo[1]))
        if len(self.desvios) < self.MEDIDAS:
            return
        meios, certos = [], []
        for valores in zip(*self.desvios):
            v = sorted(valores)
            meios.append(v[len(v) // 2])
            certos.append(v[-2] - v[1] < .01)  # os do meio concordam
        self.desvios = []
        novo = tuple(a - m if abs(m) > self.MINIMO and certo else a for a, m, certo in zip(self.acerto, meios, certos))
        if novo != self.acerto and max(map(abs, novo)) <= self.MAXIMO:
            self.acerto = novo
            log(f"Mira da camara: ficava {meios[0]:+.3f}, {meios[1]:+.3f} ao lado do clique; corrigido.")
        elif not self.conferida and all(certos) and max(map(abs, meios)) <= self.MINIMO:
            log("Mira da camara conferida: fica onde se clica.")
        self.conferida = True


class Observador:
    """Le o minimapa da janela do CaptureAge e clica nele. Espera e pausa como a pessoa mandar."""

    aceita_terminar = False  # so quem trata da live a pode fechar

    def __init__(self, cfg, janelas, dormir=time.sleep, agora=time.monotonic):
        self.cfg, self.jan, self._dormir, self.agora = cfg, janelas, dormir, agora
        self.zona = cfg["minimapa"]  # onde esta o minimapa na janela do CaptureAge
        self.ecra = None      # ultima imagem do CaptureAge
        self.mira = Mira()

    def dormir(self, segundos):
        """Espera; com o programa em pausa (Ctrl+Alt+P), so volta quando o retomarem."""
        while segundos > 0:  # aos poucos, para um pedido nao ficar um minuto a espera
            self._dormir(min(2, segundos))
            segundos -= 2
            self.ver_pedidos()
        self.a_cada_espera()
        if not self.jan.em_pausa():
            return
        log("Em pausa: o PC e seu. Ctrl+Alt+P para retomar.")
        while self.jan.em_pausa():
            self._dormir(1)
            self.ver_pedidos()
            if self.jan.segundos_sem_uso() > self.cfg["segundos_sem_uso_para_sair_da_pausa"]:
                self.jan.retomar()
        log("Retomado.")

    def ver_pedidos(self):
        if PARAR.exists():
            PARAR.unlink()
            raise KeyboardInterrupt
        if self.aceita_terminar and TERMINAR.exists():
            TERMINAR.unlink()
            self.jan.retomar()
            raise Terminar

    def a_cada_espera(self):
        """Para quem precisa de vigiar alguma coisa enquanto se espera."""

    def mapa(self):
        """Fotografa o CaptureAge e devolve so o minimapa."""
        return self.recortar(self.jan.fotografar(self.jan.CAPTUREAGE))

    def recortar(self, img):
        self.ecra, m = img, self.zona
        w, h = img.size
        # Amostra sem misturar pixeis: cada unidade ocupa poucos, e a cor pura e que a identifica.
        return img.crop((int(m["x0"] * w), int(m["y0"] * h), int(m["x1"] * w), int(m["y1"] * h))).resize((307, 151), 0)

    def mapa_inteiro(self):
        """O minimapa da ultima imagem, sem o encolher."""
        m, (w, h) = self.zona, self.ecra.size
        return self.ecra.crop((int(m["x0"] * w), int(m["y0"] * h), int(m["x1"] * w), int(m["y1"] * h)))

    def prova(self):
        """Relogio do jogo e minimapa numa so imagem, para o registo."""
        img, m, r = self.ecra, self.zona, self.cfg["registo"]["relogio"]
        w, h = img.size
        relogio, mapa = (img.crop((int(c[0] * w), int(c[1] * h), int(c[2] * w), int(c[3] * h)))
                         for c in (r, (m["x0"], m["y0"], m["x1"], m["y1"])))
        junta = Image.new("RGB", (mapa.width, mapa.height + relogio.height))
        junta.paste(relogio, (0, 0))
        junta.paste(mapa, (0, relogio.height))
        return junta

    def leitor(self):
        """A funcao que tira cada imagem de uma rajada."""
        return self.mapa

    def rajada(self):
        """Varias imagens seguidas do minimapa, para apanhar os piscos."""
        ler = self.leitor()
        imagens = [ler()]
        self.mira.ver(self.mapa_inteiro, self.agora())
        for _ in range(self.cfg["ataques"]["imagens"] - 1):
            self.dormir(self.cfg["ataques"]["segundos_entre_imagens"])
            imagens.append(ler())
        return imagens

    def na_janela(self, ponto):
        """Um ponto do minimapa em fraccoes da janela do CaptureAge."""
        m, ponto = self.zona, self.mira.apontar(ponto, self.agora())
        return m["x0"] + ponto[0] * (m["x1"] - m["x0"]), m["y0"] + ponto[1] * (m["y1"] - m["y0"])

    def ir_para(self, ponto):
        return self.jan.clicar(self.jan.CAPTUREAGE, *self.na_janela(ponto))


def _junto(a, b, raio=.04):
    return abs(a[0] - b[0]) < raio and abs(a[1] - b[1]) < raio
