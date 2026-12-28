"""Assistente de camara para quem transmite a mao. Corre no PC, sem IA e sem creditos.

  python atalaia/assistente.py

So aponta a camara do CaptureAge para a accao do jogo que la estiver aberto. Nao escolhe nem abre jogos,
nao fala com o OBS nem com o browser, nao muda a velocidade nem carrega em botoes.
Quando a pessoa mexe no rato, a camara e dela; uns segundos depois de parar, o assistente continua.
"""
import sys
import time
import traceback

import autostream
import ecras
import minimapa
import registo
from autostream import log

TIMELINE_SOBE = .0292  # com a barra de timeline ligada, o CaptureAge sobe o minimapa (42 pixeis em 1440)
SEM_RELOGIO = 6  # segundos sem ler o relogio do jogo: so continua se o minimapa ainda for o mesmo


class Assistente(autostream.Realizador):
    def __init__(self, cfg, janelas, dormir=time.sleep, agora=time.monotonic):
        # Sem OBS, site, nem maneira de abrir programas: mesmo por engano, nao lhes consegue mexer.
        super().__init__(dict(cfg, segundos_sem_uso_para_sair_da_pausa=float("inf")), None, None, janelas, None, None,
                         dormir=dormir, agora=agora)
        self.espera_da_pessoa = cfg.get("assistente", {}).get("segundos_depois_de_mexer", 5)
        self.dito = self.notas = None
        self.novo_jogo()

    def novo_jogo(self):
        self.fechar_notas()
        self.camara = autostream.Camara(self.cfg, self.agora, self.ir_para)
        self.cores = minimapa.Cores()
        self.relogio, self.por_confirmar, self.lido_em, self.mapa_certo = None, None, None, None

    def fechar_notas(self):
        if self.notas:
            self.notas.fechar(self.cfg["registo"]["gravacoes"])
            self.notas = None

    def dizer(self, texto):
        """Escreve no registo so quando a situacao muda."""
        if texto != self.dito:
            self.dito = texto
            log(texto)

    def mapa(self, do_ecra=True):
        img, m = self.jan.fotografar(self.jan.CAPTUREAGE), self.cfg["minimapa"]
        sobe = TIMELINE_SOBE if ecras.timeline(img) else 0
        self.zona = dict(m, y0=m["y0"] - sobe, y1=m["y1"] - sobe)
        return self.recortar(img)

    def ir_para(self, ponto):
        """Move a camara, a nao ser que a pessoa a esteja a usar."""
        if self.jan.segundos_sem_mexer() < self.espera_da_pessoa:
            self.camara.ultimo_clique = None  # a camara ja nao esta onde o assistente a deixou
            self.dizer("Estas a usar o rato: a camara e tua.")
            return False
        self.dizer("A seguir o jogo.")
        return self.jan.clicar_e_voltar(self.jan.CAPTUREAGE, *self.na_janela(ponto))

    def ha_jogo(self, px):
        """O relogio do jogo le-se, ou o minimapa e o mesmo de quando se leu. Sem isso, um clique podia cair num menu."""
        lido = ecras.relogio(self.ecra, self.cfg["registo"]["relogio"])
        if lido is not None:
            # So vale com duas leituras que batam certo: um algarismo mal lido parecia outro jogo.
            certo = self.por_confirmar is not None and 0 <= lido - self.por_confirmar <= 120
            self.por_confirmar = lido
            if certo:
                if self.relogio is not None and lido < self.relogio - 60:
                    log("Outro jogo no CaptureAge.")
                    self.novo_jogo()
                self.relogio, self.lido_em = lido, self.agora()
        if self.lido_em is None:
            return False
        if self.agora() - self.lido_em >= SEM_RELOGIO and (not self.mapa_certo or minimapa.outro_jogo(self.mapa_certo, px)):
            return False
        self.mapa_certo = px
        return True

    def passo(self):
        """Uma leitura do ecra. Devolve quantos segundos esperar ate a seguinte."""
        if not self.jan.a_frente(self.jan.CAPTUREAGE):
            self.dizer("O CaptureAge nao esta a frente: espero.")
            return 1
        try:
            imagens = self.rajada()
        except Exception as e:
            self.dizer(f"Nao consigo ver o CaptureAge ({e}): espero.")
            return 2
        if ecras.vitoria(self.ecra) or ecras.separadores(self.ecra):
            self.dizer("Resultado ou estatisticas no ecra: espero pelo proximo jogo.")
            return 1
        px = minimapa.pixeis(imagens[-1], minimapa.TODAS)  # a ultima e a do ecra onde se leu o relogio
        if not self.ha_jogo(px):
            self.dizer("Nao vejo nenhum jogo no CaptureAge: espero.")
            return 1
        self.cores.ver(px, self.agora())
        cores = self.cores.actuais()
        if not cores:
            return 1
        px = {p: c for p, c in px.items() if c in cores or c == minimapa.DESCONHECIDO}
        decisao = self.camara.passo(imagens[::-1], px, cores)
        if not self.notas:  # numa pasta a parte: a descricao de uma live retomada nao conta com estes
            self.notas = registo.Registo(dict(jogadores=[dict(nome="assistente")]), "", self.cfg, registo.PASTA / "_assistente")
        self.notas.decisao(*decisao, self.prova)
        return self.cfg["intervalo_camara"]

    def correr(self):
        erros = 0
        try:
            while True:
                try:
                    espera = self.passo()
                    erros = 0
                except Exception as e:
                    erros += 1
                    log(f"Erro ({erros}/10): {e}")
                    if erros == 10:
                        raise
                    espera = 3
                self.dormir(espera)
        finally:
            self.fechar_notas()


def main():
    import janelas
    sys.stdout.reconfigure(errors="replace")
    cfg = autostream.ler_config()
    autostream.PARAR.unlink(missing_ok=True)
    janelas.manter_acordado()
    janelas.vigiar_pausa()
    janelas.vigiar_utilizador()
    print("Clica no CaptureAge para eu comecar. So mexo na camara do CaptureAge, e so com ele a frente. Mexe no rato e a camara e tua.")
    print("Ctrl+Alt+P pausa e retoma. Fecha esta janela para acabar; a tua live nao e afectada.")
    Assistente(cfg, janelas).correr()


if __name__ == "__main__":
    try:
        log(f"Atalaia {autostream.VERSAO}. Modo: assistente")
        main()
    except KeyboardInterrupt:
        log("Assistente terminado.")
    except Exception:
        log(traceback.format_exc())
        sys.exit(1)
