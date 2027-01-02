"""Atalaia: stream automatico de AoE2: DE com CaptureAge e OBS. Corre no PC, sem IA e sem creditos.

  python atalaia/autostream.py entrar    iniciar sessao no aoe2recs.com (uma vez)
  python atalaia/autostream.py painel    gravar onde ficam os campos do Restream no OBS (so se for preciso)
  python atalaia/autostream.py listar    mostrar os jogos e qual seria escolhido
  python atalaia/autostream.py ensaio    correr tudo sem iniciar nem parar a live
  python atalaia/autostream.py terminar  fechar a live: cena de fim, descricao e so depois parar
  python atalaia/autostream.py terminar-no-fim  o mesmo, mas so depois do jogo em curso e das estatisticas
  python atalaia/autostream.py           correr a serio
"""
import json
import os
import socket
import sys
import time
import traceback

import confronto
import ecras
import escolha
import falas
import minimapa
import nome_live
import registo
import restream
from camara import ACABAR, CONFIG, PARAR, RAIZ, TERMINAR, VERSAO, Camara, Observador, Terminar, ler_config, log
from cao import CANCAO, NOVAS, Cao
from chat import Chat
from chat_live import ChatDaLive, codigo
from momentos import MANGONEL, PAUSA, Momentos
from zoom import Zoom


class LiveDesligada(Exception):
    """A live foi parada por fora (pelo utilizador ou pelo OBS)."""


class Realizador(Observador):
    aceita_terminar = True
    em_jogo = False  # ha um jogo no ecra, desde que abriu ate ao fim das estatisticas

    def __init__(self, cfg, recs, obs, janelas, abrir, painel, ensaio=False, dormir=time.sleep, agora=time.monotonic, cla=None, favoritos=None, apoio=None, estilos=None):
        super().__init__(cfg, janelas, dormir, agora)
        self.recs, self.obs, self.abrir, self.ensaio = recs, obs, abrir, ensaio
        self.cla, self.cla_seguidos, self.cla_mudo = cla, 0, False  # jogos do cla mostrados de seguida
        self.favoritos, self.favoritos_mudos = favoritos, False
        self.apoio = apoio    # nome da fonte do cartao de apoio no OBS; None: nao ha cartao
        self.apoio_visivel = False
        self.estilos = estilos  # o que ja se sabe de partidas passadas; None: nao ha cartao head to head
        self.busca = self.por_mostrar = None  # os numeros deste jogo, a chegar; e os mesmos enquanto o cartao nao passou
        self.cartao_ate = 0   # ate la esta no ecra o cartao head to head
        self.rodape = cfg["apoio"].get("rodape")  # nome da fonte do rodape no OBS: corre sempre que o cartao aparece
        self.zero = None      # agora() quando a live comecou
        self.foto = self.visto = None  # ultimo ecra do jogo
        self.directo = False  # ler o minimapa do ecra, mais rapido do que pelo OBS
        self.zoom = Zoom(cfg["abrir_captureage"]["afastar_zoom"], janelas, self.dormir, log)
        self.travado = -99    # quando se carregou em 2X
        self.obs_mudo = False  # o OBS deixou de responder
        self.feitos = set()
        self.sem_partida = False  # o jogo respondeu que a partida ja nao existe
        self.reiniciado = -9999  # quando se fechou e abriu o Age of Empires
        self.falhas = {}      # endereco -> vezes que nao abriu
        self.enderecos = {}   # id do jogo -> endereco
        self.no_ar = self.comecou = False
        self.painel = painel
        self.titulo = None    # None: nao mexer no nome (live que ja estava no ar)
        self.a_abrir = {}     # id do jogo prioritario em espera -> desde quando
        self.listados = set()  # enderecos que ja estao no historico
        self.historico = []   # [(segundos na live, "A vs B", mapa)]
        self.cena_presa = None  # cena que tem de ficar no ar, mesmo que o OBS mude sozinho
        self.aberto = time.time()  # quando se abriu a ultima partida: a gravacao dela e mais nova do que isto
        self.pedidas, self.chat_live = {}, None  # o que o cao ja fez a pedido do chat, e quem ouve o do YouTube
        self.quedas, self.caida = 0, False  # vezes que o OBS perdeu a ligacao durante os jogos

    def por_cena(self, nome, prender=False):
        self.obs.cena(nome)
        self.cena_presa = nome if prender else None

    def a_cada_espera(self):
        """O "Automatic Scene Switcher" do OBS muda de cena conforme a janela da frente: repoe a que deve estar no ar."""
        if not self.cena_presa:
            return
        try:
            if self.obs.cena_actual() != self.cena_presa:
                self.obs.cena(self.cena_presa)
                log(f"O OBS mudou de cena sozinho; repus '{self.cena_presa}'.")
        except Exception:
            pass  # o OBS nao respondeu: tenta na proxima espera

    def vigiar_ligacao(self):
        """Conta as vezes que o OBS perde a ligacao ao Restream. Ele volta a ligar sozinho."""
        if not self.no_ar:
            return
        try:
            caida = self.obs.a_religar()
        except Exception:
            return
        if caida and not self.caida:
            self.quedas += 1
            log(f"A ligacao ao Restream caiu ({self.quedas}); o OBS esta a religar.")
        self.caida = caida

    def mostrar_captureage(self):
        """Poe o CaptureAge a frente, se nao estiver. Avisa no registo quando o Windows nao deixa."""
        if self.jan.a_frente(self.jan.CAPTUREAGE):
            return True
        tapava = self.jan.programa_da_frente()
        conseguiu = self.jan.trazer(self.jan.CAPTUREAGE)
        log(("Trouxe o CaptureAge para a frente" if conseguiu else "Nao consegui trazer o CaptureAge para a frente")
            + f" (estava {tapava}).")
        return conseguiu

    # --- imagem e camara
    def mapa(self, do_ecra=False):
        return super().mapa() if do_ecra else self.recortar(self.obs.imagem())

    def leitor(self):
        do_ecra = self.directo and self.jan.a_frente(self.jan.CAPTUREAGE)
        return lambda: self.mapa(do_ecra)

    def ecra_serve(self, cores):
        """O minimapa lido do ecra mostra o mesmo que o do OBS."""
        try:
            if not self.jan.a_frente(self.jan.CAPTUREAGE):
                return False
            obs, ecra = (set(minimapa.pixeis(self.mapa(d), cores).items()) for d in (False, True))
            return len(obs & ecra) >= 0.7 * max(len(obs), len(ecra), 1)
        except Exception:
            return False

    def ler_do_ecra(self, cores):
        """Le do ecra se ele mostrar o mesmo que o OBS. Pelo OBS cada leitura demora tres vezes mais."""
        antes, self.directo = self.directo, self.ecra_serve(cores)
        if self.directo != antes:
            log("Minimapa lido " + ("do ecra." if self.directo else "pelo OBS."))

    # --- passos
    def live_parou(self):
        """O OBS diz que a live acabou. Se ele nao responder, o jogo continua: a live pode estar bem."""
        try:
            parou, mudo = not self.obs.em_directo(), False
        except Exception as e:
            parou, mudo = False, True
            if not self.obs_mudo:
                log(f"O OBS nao respondeu ({e}); continuo neste jogo.")
        if self.obs_mudo and not mudo:
            log("O OBS ja responde.")
        self.obs_mudo = mudo
        return parou

    def travar(self):
        """O CaptureAge abre um jogo ja a meio a correr a 9.5X desde o inicio: a 2X ve-se bem e ainda apanha o directo.

        True se carregou em 2X. Com a barra de timeline, nesse sitio esta a barra.
        """
        if self.agora() - self.travado <= 5 or ecras.timeline(self.ecra) or not ecras.avanco_rapido(self.ecra):
            return False
        if not self.jan.clicar(self.jan.CAPTUREAGE, *ecras.VELOCIDADE_2X):
            return False
        self.travado = self.agora()
        log("CaptureAge em avanco rapido: carreguei em 2X.")
        return True

    def ecra_do_jogo(self):
        """Em que ecra esta o Age of Empires, ou None se nao se conseguiu ver."""
        estava = self.jan.a_frente(self.jan.JOGO)
        if not self.jan.trazer(self.jan.JOGO):
            return None
        self.dormir(.5 if estava else 2)  # se vem minimizado, demora a desenhar
        try:
            self.foto = self.jan.fotografar(self.jan.JOGO)
            visto = ecras.estado(self.foto)
        except Exception:
            return None
        if visto != self.visto:
            self.visto = visto
            log(f"Ecra do jogo: {visto}.")
        return visto

    def guardar_foto(self):
        """Guarda o ultimo ecra do jogo quando algo falha, para se perceber porque. Ficam os 50 mais novos."""
        if self.foto:
            registo.guardar_falha(self.foto)

    def entrou(self):
        """O jogo saiu do menu principal (ou ainda esta a arrancar)."""
        if not self.jan.procurar(self.jan.JOGO):
            return self.jan.jogo_a_correr()
        return self.ecra_do_jogo() not in (None, ecras.MENU)

    def fechar_aviso(self):
        """Carrega no OK do aviso que se viu no jogo."""
        self.jan.clicar(self.jan.JOGO, *ecras.sair(self.foto, ecras.AVISO))
        self.dormir(2)

    def esperar_partida(self, ca):
        """Depois de abrir o link. True: a partida abriu; False: nao apareceu; None: o jogo mostrou um aviso."""
        aberto = self.aberto = time.time()
        limite, seguidas = self.agora() + ca["segundos_ate_refresh"], 0
        # Duas leituras seguidas fora do menu: uma so pode ser o jogo a redesenhar-se.
        while seguidas < 2 and (seguidas or self.agora() < limite):
            seguidas = seguidas + 1 if self.entrou() else 0
            if self.visto == ecras.AVISO:
                return None
            self.dormir(2.5)
        if seguidas < 2:
            return False
        limite = self.agora() + 180
        while not self.jan.procurar(self.jan.JOGO) and self.agora() < limite:
            self.dormir(5)  # o jogo estava fechado e ainda esta a arrancar
        # O jogo cria a gravacao quando a partida abre; sem esse sinal, espera o tempo todo.
        limite = self.agora() + ca["segundos_depois_de_espectar"]
        while self.agora() < limite:
            if registo.gravacoes(self.cfg["registo"]["gravacoes"], aberto):
                self.dormir(ca["segundos_depois_da_gravacao"])
                break
            # O aviso tambem pode vir so depois de o jogo procurar a partida.
            if self.ecra_do_jogo() == ecras.AVISO:
                return None
            self.dormir(1)
        return True

    def esperar_outro_ecra(self, visto):
        """Depois de um clique, espera so ate o jogo mostrar outro ecra conhecido, duas vezes seguidas; no maximo 5 s.

        Um ecra por reconhecer pode ser o jogo a carregar: nesse caso espera o tempo todo.
        """
        limite, anterior = self.agora() + 5, None
        while self.agora() < limite:
            self.dormir(.5)
            try:
                novo = ecras.estado(self.jan.fotografar(self.jan.JOGO)) if self.jan.a_frente(self.jan.JOGO) else None
            except Exception:
                novo = None
            if novo == anterior and novo not in (None, visto, ecras.OUTRO):
                return
            anterior = novo

    def voltar_ao_menu(self):
        """Sai da partida anterior ate ao menu principal. Com o jogo fechado nao ha nada a fazer."""
        visto = None
        for vez in range(15):
            if not self.jan.jogo_a_correr():
                return True
            visto = self.ecra_do_jogo()
            if visto == ecras.MENU:
                return True
            if visto:
                onde = ecras.sair(self.foto, visto)
                if onde:
                    self.jan.clicar(self.jan.JOGO, *onde)
                else:
                    self.jan.tecla(0x1B if vez % 3 == 2 else 0x79)  # F10; Esc de vez em quando, para fechar o que estorve
            self.esperar_outro_ecra(visto)
        self.guardar_foto()
        log(f"Nao consegui voltar ao menu principal do jogo (ecra: {visto}).")
        return False

    def reiniciar_jogo(self, alvo):
        """O jogo ficou num ecra de onde nao se sai (aconteceu depois de cair a internet): fecha-o e abre-o de novo.

        O link da partida tambem abre o jogo. True quando ele chegou ao menu principal ou entrou logo na partida.
        """
        if self.agora() - self.reiniciado < 1200:
            return False  # ha pouco nao resolveu: nao anda a fechar o jogo em ciclo
        self.reiniciado, inicio = self.agora(), time.time()
        log("Fecho o Age of Empires e abro-o de novo.")
        if not self.jan.fechar_jogo():
            log("O Age of Empires nao fechou.")
            return False
        self.dormir(5)
        self.abrir(alvo)
        limite, seguidas, vez = self.agora() + 300, 0, 0
        while self.agora() < limite:
            self.dormir(3)
            if registo.gravacoes(self.cfg["registo"]["gravacoes"], inicio):
                return True
            visto = self.ecra_do_jogo() if self.jan.procurar(self.jan.JOGO) else None
            seguidas = seguidas + 1 if visto == ecras.MENU else 0
            if seguidas == 2:
                log("O Age of Empires voltou ao menu principal.")
                return True
            if visto == ecras.MENU_JOGO:
                return True  # o Esc abriu o menu da partida: ja la esta dentro
            if visto == ecras.AVISO:
                self.fechar_aviso()
            elif visto == ecras.OUTRO:
                vez += 1
                if vez % 5 == 0:
                    self.jan.tecla(0x1B)  # Esc: passa a apresentacao, se la estiver parado
        self.guardar_foto()
        log("O Age of Empires abriu, mas nao chegou ao menu principal em 5 minutos.")
        return False

    def abrir_jogo(self, jogo, alvo):
        """Abre o jogo e espera ate o CaptureAge mostrar um minimapa diferente do anterior."""
        cores = cores_do_jogo(jogo)
        try:
            # Le do ecra: com "Starting soon" no ar, o OBS nao capta o CaptureAge.
            do_ecra = bool(self.jan.procurar(self.jan.CAPTUREAGE)) and self.mostrar_captureage()
            self.dormir(1)
            antes = minimapa.pixeis(self.mapa(do_ecra), cores)
        except Exception:
            antes = {}
        ca = self.cfg["abrir_captureage"]
        # O link so funciona com o jogo no menu principal. Se a partida nao aparece em 10 s,
        # actualiza a pagina e tenta outra vez; a terceira falha, passa a outro jogo.
        self.sem_partida = False
        avisos = 0
        for tentativa in range(1, ca["tentativas"] + 1):
            if not self.voltar_ao_menu() and not self.reiniciar_jogo(alvo):
                return False
            if tentativa > 1:
                self.recs.jogos(recarregar=True)
            self.abrir(alvo)
            entrou = self.esperar_partida(ca)
            if entrou:
                break
            self.guardar_foto()
            if entrou is None:
                avisos += 1
                log(f"O Age of Empires mostrou um aviso em vez da partida ({avisos}/2); provavelmente ja acabou.")
                self.fechar_aviso()
                if avisos == 2:  # o jogo respondeu que nao ha partida: insistir mais nao adianta
                    self.sem_partida = True
                    return False
            else:
                log(f"A partida nao apareceu no Age of Empires ({tentativa}/{ca['tentativas']}).")
        else:
            return False
        # Na versao Xbox nao ha botao no jogo: o CaptureAge detecta sozinho o jogo que se esta a ver.
        limite, aberto_ca, anterior = self.agora() + 240, None, None
        while self.agora() < limite:
            # Pode estar fechado, ou fechar-se a meio da espera; demora ate 1 minuto a mostrar a janela.
            if not self.jan.procurar(self.jan.CAPTUREAGE) and (aberto_ca is None or self.agora() - aberto_ca >= 60):
                log("A abrir o CaptureAge.")
                self.abrir(os.path.expandvars(ca["programa"]))
                aberto_ca = self.agora()
            do_ecra = self.mostrar_captureage()
            self.dormir(1)
            try:
                if do_ecra:
                    self.fechar_estatisticas()  # tapam o minimapa
                actual = minimapa.pixeis(self.mapa(do_ecra), cores)
            except Exception:
                anterior = None
                continue
            unidades = sum(1 for c in actual.values() if c != minimapa.DESCONHECIDO)
            novo = unidades >= 8 and minimapa.outro_jogo(antes, actual)
            if novo and do_ecra:
                self.travar()  # ja: cada segundo a 9.5X sao 13 do jogo que o publico nao ve
            # Duas leituras parecidas: uma so pode ser o CaptureAge ainda a desenhar.
            if novo and anterior and minimapa.parecido(anterior, actual):
                self.mostrar_captureage()
                return True
            anterior = actual if novo else None
        return False

    def mostrar_estatisticas(self, altura):
        """Percorre as estatisticas do CaptureAge antes do jogo seguinte. Se algo falhar, segue sem elas.

        `altura` e a da fila de botoes do quadro "Game over", que ainda pode crescer depois de aparecer: se o
        clique falhar, volta a procura-la. So carrega nos separadores depois de
        os reconhecer no ecra: nunca clica as cegas.
        """
        fim, ca = self.cfg["fim_do_jogo"], self.jan.CAPTUREAGE
        nomes, segundos = fim["estatisticas"], fim["segundos_por_estatistica"]
        if not nomes:
            return
        separadores = None
        for _ in range(3):
            if not self.mostrar_captureage() or not self.jan.clicar(ca, ecras.BOTAO_ESTATISTICAS, altura):
                return log("Estatisticas nao mostradas: o CaptureAge nao esta a frente.")
            aberto = self.agora()
            while not separadores and self.agora() - aberto < 5:
                self.dormir(1)
                foto = self.jan.fotografar(ca) if self.jan.a_frente(ca) else None
                separadores = foto and ecras.separadores(foto)
            altura = None if separadores or not foto else ecras.vitoria(foto)
            if not altura:
                break  # abriu, ou o quadro ja la nao esta
        if not separadores and not foto:
            return log("Estatisticas nao mostradas: outra janela tapou o CaptureAge.")
        if not separadores:
            registo.guardar_falha(foto, "_estatisticas")
            return log("Estatisticas nao mostradas: nao apareceram depois de carregar em Statistics.")
        vistas = ["Score"]
        self.dormir(max(0, segundos - (self.agora() - aberto)))
        for nome in nomes:
            if self.mostrar_captureage() and self.jan.clicar(ca, *separadores[nome]):
                vistas.append(nome)
                self.dormir(segundos)
        log("Estatisticas mostradas: " + ", ".join(vistas) + ".")
        self.fechar_estatisticas()

    def fechar_estatisticas(self):
        """Volta ao mapa, para o minimapa do jogo seguinte se poder ler."""
        ca = self.jan.CAPTUREAGE
        for _ in range(5):
            if not self.mostrar_captureage():
                break
            imagem = self.jan.fotografar(ca)
            if ecras.separadores(imagem):
                botao = ecras.voltar_ao_mapa(imagem)
                if botao:
                    self.jan.clicar(ca, *botao)
            elif not self.desligar_timeline(imagem):
                return True
            self.dormir(2)
        log("Nao consegui confirmar que as estatisticas fecharam.")
        return False

    def desligar_timeline(self, imagem):
        """As estatisticas deixam ligada a barra de timeline, que desvia o minimapa e o 2X. True se a estava a desligar."""
        if not ecras.timeline(imagem):
            return False
        if self.jan.clicar(self.jan.CAPTUREAGE, *ecras.BOTAO_TIMELINE):
            log("A barra de timeline do CaptureAge estava ligada: desliguei-a.")
        return True

    def acompanhar(self, jogo, endereco=""):
        notas = registo.Registo(jogo, endereco, self.cfg)
        acabou = False
        try:
            self._acompanhar(jogo, notas)
            acabou = True
        finally:
            self.largar_confronto()
            self.por_apoio(acabou)  # entre jogos fica no ecra, ate ao fim da Dark Age do seguinte
            notas.fechar(self.cfg["registo"]["gravacoes"])

    def por_apoio(self, visivel):
        """Mostra ou esconde o cartao de apoio. Um erro aqui nunca para a live."""
        if not self.apoio or visivel == self.apoio_visivel:
            return
        try:
            self.obs.mostrar_apoio(self.apoio, visivel)
            self.apoio_visivel = visivel
            log("Cartao de apoio " + ("no ecra." if visivel else "escondido."))
        except Exception as e:
            log(f"Nao consegui {'mostrar' if visivel else 'esconder'} o cartao de apoio ({e}).")
            if visivel:
                self.apoio = None
            return
        if visivel and self.rodape:
            try:
                self.obs.correr_rodape(self.rodape)
                log("Rodape a correr.")
            except Exception as e:
                log(f"Nao consegui correr o rodape ({e}); sigo sem ele.")
                self.rodape = None

    def buscar_confronto(self, alvo):
        """Comeca a juntar os numeros dos dois jogadores, a parte: nem a abertura do jogo nem a camara esperam por eles."""
        self.largar_confronto()
        if self.estilos is None or not self.cfg["confronto"]["fonte"]:
            return
        try:
            self.busca = self.por_mostrar = confronto.Confronto(alvo.rsplit("/", 1)[-1], self.estilos, self.cfg["confronto"]["jogos"]).comecar()
        except Exception as e:
            log(f"Nao consegui procurar os numeros dos jogadores ({e}); sigo sem o cartao head to head.")

    def largar_confronto(self):
        if self.busca:
            self.busca.parar()
        self.busca = self.por_mostrar = None

    def mostrar_confronto(self, relogio, cao, pasta):
        """O cartao head to head, uma vez por jogo, ao minuto marcado. Espera que o cao se cale e que haja numeros, mas so durante a Dark Age."""
        cfg = self.cfg["confronto"]
        if relogio < cfg["ao_minuto"] * 60:
            return
        busca = self.por_mostrar
        if relogio >= cfg["ate_ao_minuto"] * 60:
            self.por_mostrar = None
            return log("Sem cartao head to head: " + (f"os numeros nao chegaram a tempo ({type(busca.erro).__name__})." if busca.erro else
                                                      "o jogo ja ia adiantado, ou os numeros nao chegaram a tempo."))
        if cao and cao.ocupado():
            return
        try:
            lados = ecras.lados_de(self.ecra, busca.cores())
            dados = busca.cartao(lados and lados[0])
            if not dados:
                return
            self.por_mostrar = None
            self.cartao_ate = self.agora() + 11  # a pagina fecha-o ao fim de 10
            self.por_apoio(False)
            if not self.obs.confronto(cfg["fonte"], dados):
                self.cartao_ate = 0
                return log(f"O OBS nao tem a fonte '{cfg['fonte']}': corra o montar_h2h.bat. Sigo sem o cartao head to head.")
            if cao:
                cao.dizer("head_to_head")
            a, b, v = dados["a"], dados["b"], dados.get("vitorias")
            log(f"Cartao head to head aos {int(relogio) // 60}:{int(relogio) % 60:02}: {a['nome']} {v[0] if v else '?'} - {v[1] if v else '?'} {b['nome']}"
                f" ({a['estilo'] or 'sem estilo'}; {b['estilo'] or 'sem estilo'}). Partidas analisadas: {busca.resumo()}.")
            (pasta / "confronto.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e:
            self.por_mostrar = None
            log(f"O cartao head to head falhou ({e}); sigo sem ele.")

    def na_dark_age(self, estado, cao, pasta):
        """Os cartoes do inicio do jogo. O de apoio fica enquanto o relogio nao chega ao fim da Dark Age, menos enquanto passa o head to head.

        `estado`: [ultima leitura do relogio, quando foi lida, ja acabou, leitura por confirmar, inicio].
        Precisa de duas leituras seguidas que batam certo; entre leituras conta a 2X.
        """
        if not self.por_mostrar and (not self.apoio or estado[2]):
            return
        lido = ecras.relogio(self.ecra, self.cfg["registo"]["relogio"])
        if lido is not None:
            if estado[3] is not None and 0 <= lido - estado[3] <= 120 and lido >= (estado[0] or 0):
                estado[:2] = lido, self.agora()
            estado[3] = lido
        if estado[0] is None:
            if self.agora() - estado[4] > 30:
                self.por_apoio(False)  # vinha do jogo anterior, e sem relogio nao se sabe quando o tirar
            return
        relogio = estado[0] + 2 * (self.agora() - estado[1])
        if self.por_mostrar:
            self.mostrar_confronto(relogio, cao, pasta)
        estado[2] = relogio >= self.cfg["apoio"]["ate_ao_minuto"] * 60
        self.por_apoio(not estado[2] and self.agora() >= self.cartao_ate)

    def ver_momentos(self, momentos, px, cores, timeline, notas, ataques):
        """Os grandes momentos desta leitura (ver momentos.py). `ataques`: os piscos que a camara viu. Um erro aqui nunca para a camara."""
        if timeline:
            return []  # a barra empurra o minimapa para cima
        try:
            relogio = ecras.relogio(self.ecra, self.cfg["registo"]["relogio"])
            grandes = momentos.ver(self.ecra, self.mapa_inteiro(), px, cores, relogio, self.agora(), ataques.novos, ataques.brancos)
        except Exception as e:
            if not momentos.avisou:
                momentos.avisou = True
                log(f"Nao consegui procurar grandes momentos ({e}).")
            return []
        if PAUSA in grandes and not tem_internet():
            log("O jogo parou no ecra, mas foi a internet que falhou.")
            grandes.remove(PAUSA)
        for nome in grandes:
            quantas = f" ({momentos.perdidas} tropas)" if nome == MANGONEL else ""
            log(f"Grande momento: {nome.replace('_', ' ')}{quantas} aos {relogio // 60}:{relogio % 60:02}.")
            notas.momento(nome, self.ecra)
        return grandes

    def ver_chat(self, chat, relogio):
        """O que os jogadores escreveram e ja se ve no CaptureAge, e os 106 do YouTube."""
        escritas = chat.ver(relogio)
        for nome, texto in escritas:
            log(f"Chat do jogo, aos {relogio // 60}:{relogio % 60:02}: {texto}")
        nomes = [nome for nome, _ in escritas]
        if self.chat_live and CANCAO in self.chat_live.ver():
            log("Chat do YouTube: 106.")
            nomes.append(CANCAO)
        return nomes

    def ouvir_youtube(self):
        """Liga-se ao chat da live. Sem ele, tudo o resto funciona."""
        if self.chat_live or not self.cfg.get("cao"):
            return
        try:
            ligacao = codigo(self.obs.paginas())
        except Exception as e:
            return log(f"Nao consegui procurar o chat do YouTube no OBS ({type(e).__name__}).")
        if not ligacao:
            return log("O OBS nao tem a caixa de chat do Restream: o 106 do YouTube fica desligado.")
        self.chat_live = ChatDaLive(ligacao, log).comecar()

    def frases_do_cao(self, notas):
        """Le as frases a cada jogo, para valer o que entretanto se mudou no ficheiro. Sem elas, a pagina escolhe sozinha e nada se conta."""
        try:
            frases = falas.ler(falas.ao_lado(self.obs.pagina_do_cao()).read_text(encoding="utf-8-sig"))
            if not any(f["tipo"] == falas.PENSAMENTOS for f in frases):
                raise ValueError("o falas.js nao tem PENSAMENTOS")
            cfg = {**NOVAS, **self.cfg["cao"]}
            return falas.Falas(frases, cfg["pensamentos_por_jogo"], cfg["pensamentos_de_evento"], registo.PASTA, notas.pasta)
        except Exception as e:
            log(f"Nao li as frases do cao ({type(e).__name__}: {e}); neste jogo escolhe ele e nao se contam.")

    def _acompanhar(self, jogo, notas):
        alvo = escolha.jogador_a_seguir(jogo, self.cfg["paises_prioritarios"])
        cores = cores_do_jogo(jogo)
        camara = Camara(self.cfg, self.agora, self.ir_para, alvo["nome"], alvo["cor"])
        frases = self.frases_do_cao(notas) if self.cfg.get("cao") else None
        cao = Cao(self.cfg["cao"], self.obs.cao, self.agora, log, self.pedidas, frases) if self.cfg.get("cao") else None
        momentos = Momentos(self.cfg["cao"].get("quase"), self.cfg["cao"].get("muito")) if cao else Momentos()
        chat = Chat(self.cfg["registo"]["gravacoes"], self.aberto, log) if cao else None
        fim = self.cfg["fim_do_jogo"]
        inicio = volta = controlo = mexeu = com_imagem = self.agora()
        na_lista, anterior, tentado = True, None, -99
        travagens, barras, barra, comparado = 0, 0, -99, inicio
        dark_age = [None, 0, False, None, inicio]
        self.mostrar_captureage()
        try:
            self.zoom.por()
        except Exception as e:
            log(f"Nao consegui acertar o zoom do CaptureAge ({e}); sigo com o que estiver.")
        self.directo = None  # escreve no registo como ficou
        self.ler_do_ecra(cores)
        while self.agora() - inicio < fim["minutos_maximos"] * 60:
            if self.agora() - volta > 60:
                mexeu = com_imagem = self.agora()  # esteve em pausa: o silencio nao e fim do jogo
            volta = self.agora()
            self.vigiar_ligacao()
            if self.agora() - controlo > 60:
                controlo = self.agora()
                if self.no_ar and self.live_parou():
                    raise LiveDesligada
                lista = None if do_cla(jogo) else self.recs.jogos(insistir=False)
                if lista is not None:
                    na_lista = any(j["id"] == jogo["id"] for j in lista)
            # Outra janela a tapar o CaptureAge: volta a po-lo a frente (Ctrl+Alt+P para usar o PC).
            if not self.jan.a_frente(self.jan.CAPTUREAGE) and self.agora() - tentado > 5:
                tentado = self.agora()
                self.mostrar_captureage()
            if not self.directo and self.agora() - comparado > 20:
                self.ler_do_ecra(cores)  # no primeiro segundo do jogo as duas imagens podem nao coincidir
                comparado = self.agora()
            try:
                imagens = self.rajada()
                mapa = imagens[0]
            except Exception as e:
                if self.agora() - com_imagem > fim["segundos_sem_imagem"]:
                    return log(f"Sem imagem do CaptureAge ({e}); passo a outro jogo.")
                self.dormir(10)
                continue
            com_imagem = self.agora()
            self.na_dark_age(dark_age, cao, notas.pasta)
            botoes = ecras.vitoria(self.ecra)
            if botoes:
                self.por_apoio(True)
                if cao:
                    cao.fim()
                if frases:
                    log(frases.resumo())
                notas.decisao("fim do jogo", None, None, [], [], {}, self.prova)
                log("Jogo terminado: o CaptureAge mostrou o resultado.")
                self.recs.adiantar()
                self.dormir(fim["segundos_a_mostrar_o_resultado"])
                try:
                    self.mostrar_estatisticas(botoes)
                except Exception as e:
                    log(f"Estatisticas interrompidas ({e}); sigo para outro jogo.")
                return

            timeline = ecras.timeline(self.ecra)
            if timeline and barras < 3 and self.agora() - barra > 5:
                barras, barra = barras + 1, self.agora()
                self.desligar_timeline(self.ecra)
                self.dormir(2)
                continue
            if travagens < 3 and self.travar():
                travagens += 1
                if travagens == 3:
                    log("O avanco rapido nao parou com os cliques anteriores; nao volto a tentar neste jogo.")

            # O que se ve vem atrasado em relacao a lista: o jogo so acaba quando nada mexe.
            px = minimapa.pixeis(mapa, cores)
            if anterior is None or minimapa.mudancas(anterior, px) > 2:
                mexeu = self.agora()
            anterior = px
            parado = self.agora() - mexeu
            if parado >= (fim["segundos_parado"] if not na_lista else fim["segundos_parado_na_lista"]):
                self.foto = self.ecra  # para se ver porque nao se reconheceu o quadro do resultado
                self.guardar_foto()
                if cao:
                    cao.fim()
                if frases:
                    log(frases.resumo())
                return log("Jogo terminado: nada mexe no minimapa.")

            decisao = camara.passo(imagens, px, cores, ecras.tropas(self.ecra, cores))
            grandes = self.ver_momentos(momentos, px, cores, timeline, notas, camara.ataques) if cao else []
            notas.decisao(*decisao, self.prova, momentos.lidas, momentos.recursos, momentos.parados, momentos.baixas)
            if cao:
                guerra = not momentos.a_cacar  # a caca tambem pisca
                modo = "batalha grande" if camara.ataques.acesa else decisao[0]  # o cao reage aos piscos, haja ou nao muitas tropas
                cao.ver(modo, grandes, momentos.lidas, momentos.idade, camara.ataques.juntos if guerra else 0, momentos.tarde,
                        len(camara.ataques.novos) if guerra else 0, momentos.perdidas, self.ver_chat(chat, momentos.relogio), camara.ataques.lutam)
            self.dormir(self.cfg["intervalo_camara"])
        log("Tempo maximo do jogo atingido.")

    def terminar(self):
        self.aceita_terminar = False  # ja esta a fechar: outro pedido nao pode interromper o fecho
        ACABAR.unlink(missing_ok=True)
        self.largar_confronto()
        try:
            self._terminar()
        finally:
            if not self.ensaio:
                registo.live_acabou()

    def _terminar(self):
        """Primeiro a cena de fim, depois a descricao com os jogos, e so entao parar a live."""
        o = self.cfg["obs"]
        try:
            self.por_cena(o["cena_fim"], prender=True)
            log(f"Cena '{o['cena_fim']}'.")
        except Exception as e:
            log(f"Nao consegui mudar de cena: {e}")
        if self.quedas:
            log(f"A ligacao ao Restream caiu {self.quedas} vezes durante os jogos.")
        if self.ensaio:
            log("[ensaio] descricao, sem carregar em Update:\n" + self.descricao())
            self.painel.actualizar(self.titulo, self.descricao(), carregar=False)
            return log("[ensaio] numa live, carregava agora em Update e so depois parava a live.")
        if self.no_ar and self.historico:
            log("Descricao:\n" + self.descricao())
            if not self.painel.actualizar(self.titulo, self.descricao()):
                log("ATENCAO: a descricao com os jogos nao foi publicada. O texto esta acima, para colar a mao.")
        self.mostrar_fim()
        for _ in range(3):
            try:
                if not self.obs.em_directo():
                    return log("Live terminada.")
                self.obs.parar()
            except Exception as e:
                if getattr(e, "code", None) == 501:  # o OBS responde que ja nao ha live a correr
                    return log("Live terminada. O OBS ficou com a ligacao por fechar: reinicie-o antes da proxima live.")
                log(f"Nao consegui parar a live: {e}")
            # Com atraso configurado, o OBS ainda envia o que falta antes de parar.
            for _ in range(9):
                self.dormir(10)
                try:
                    if not self.obs.em_directo():
                        return log("Live terminada.")
                except Exception:
                    pass
        log("ATENCAO: a live pode continuar ligada. Confirme no OBS.")

    def mostrar_fim(self):
        """Espera ate o publico ter visto a cena de fim durante `segundos_da_cena_fim`.

        Com atraso no OBS, a cena so chega ao publico depois dele. Quando a ligacao cai, o OBS deita fora
        o que estava em atraso: a contagem recomeca. Parar a meio de uma religacao deixa-o preso.
        """
        try:
            atraso = self.obs.atraso()
        except Exception:
            atraso = 20
        precisa = atraso + self.cfg["obs"]["segundos_da_cena_fim"]
        desde = self.agora()  # so agora: durante a descricao a ligacao pode ter caido sem se notar
        limite = desde + 300
        while self.agora() < limite:
            try:
                if not self.obs.em_directo():
                    return
                if self.obs.a_religar():
                    desde = self.agora()
            except Exception:
                pass
            if self.agora() - desde >= precisa:
                return log(f"O publico ja viu a cena de fim (atraso do OBS: {atraso} s).")
            self.dormir(1)
        log("A ligacao nao estabilizou em 5 minutos; paro a live assim mesmo.")

    def vale_a_pena_esperar(self, lista, pronto):
        """Um jogo de maior prioridade do que o que ja esta pronto (pais, ou sem stream) abre a espectadores dentro de momentos."""
        paises = self.cfg["paises_prioritarios"]
        melhor = escolha.grupo(pronto, paises)
        return any([self.quase_a_abrir(j) for j in lista if j["espera"] and escolha.grupo(j, paises) < melhor])

    def quase_a_abrir(self, jogo):
        """Ainda nao se esperou demasiado por este jogo."""
        desde = self.a_abrir.setdefault(jogo["id"], self.agora())
        return self.agora() - desde < self.cfg["limites"]["segundos_por_prioritario"]

    def proximo(self):
        """(estado, jogo, endereco); estado: 'jogo', 'vazio', 'espera' ou 'erro'.

        Primeiro os favoritos. Depois o ciclo: ate `cla.seguidos` jogos do cla e um da lista de espectadores.
        Quem nao tem jogo cede a vez.
        """
        antes = self.cfg["favoritos"]["antes_do_cla"]
        vez_do_cla = self.cla and self.cla_seguidos < self.cfg["cla"]["seguidos"]
        achado = self.proximo_dos_favoritos() if antes else None
        if not achado and vez_do_cla:
            achado = self.proximo_do_cla()
        if not achado and not antes:
            achado = self.proximo_dos_favoritos()
        if achado:
            return achado
        achado = self.proximo_da_lista()
        if achado[0] in ("vazio", "erro") and self.cla and not vez_do_cla:
            return self.proximo_do_cla() or achado
        return achado

    def proximo_dos_favoritos(self):
        """Como proximo(), ou None se nenhum favorito esta num 1v1 para mostrar."""
        if not self.favoritos:
            return None
        jogos = self.favoritos.jogos()
        if (jogos is None) != self.favoritos_mudos:
            self.favoritos_mudos = jogos is None
            log("Nao consegui ler os jogos dos favoritos." if self.favoritos_mudos else "Ja consigo ler os jogos dos favoritos.")
        achado = self.escolher_de(jogos)
        if achado and achado[1]:
            achado[1]["favorito"] = True
        return achado

    def proximo_do_cla(self):
        """Como proximo(), ou None se o cla nao tem nenhum 1v1 para mostrar."""
        jogos = self.cla.jogos()
        if (jogos is None) != self.cla_mudo:
            self.cla_mudo = jogos is None
            log("Nao consegui ler os jogos do cla; sigo com a lista de espectadores." if self.cla_mudo else "Ja consigo ler os jogos do cla.")
        return self.escolher_de(jogos)

    def escolher_de(self, jogos):
        """O melhor de [(jogo, endereco)], no formato de proximo(), ou None."""
        enderecos = {j["id"]: e for j, e in jogos or []}
        lista = [j for j in escolha.ordenar([j for j, _ in jogos or []], self.cfg["paises_prioritarios"])
                 if enderecos[j["id"]] not in self.feitos and not self.falhas.get(enderecos[j["id"]])]
        pronto = next((j for j in lista if not j["espera"]), None)
        if pronto:
            self.lista = lista
            self.enderecos[pronto["id"]] = enderecos[pronto["id"]]
            return "jogo", pronto, enderecos[pronto["id"]]
        if any([self.quase_a_abrir(j) for j in lista]):
            return "espera", None, None
        return None

    def proximo_da_lista(self):
        """O melhor jogo do aoe2recs.com."""
        lista = self.recs.jogos(recarregar=True)
        if lista is None:
            log("Nao consegui ler o aoe2recs.com.")
            return "erro", None, None
        self.lista = lista
        lista = escolha.ordenar(lista, self.cfg["paises_prioritarios"])
        prontos = [j for j in lista if not j["espera"]]
        repetir, sem_link = None, 0
        for jogo in prontos:
            alvo = self.enderecos.get(jogo["id"]) or self.recs.endereco(jogo)
            if not alvo:
                sem_link += 1
                continue
            self.enderecos[jogo["id"]] = alvo
            if alvo in self.feitos:
                continue
            falhas = self.falhas.get(alvo, 0)
            if falhas == 0:
                if self.vale_a_pena_esperar(lista, jogo):
                    return "espera", None, None
                return "jogo", jogo, alvo
            if falhas == 1 and not repetir:
                repetir = ("jogo", jogo, alvo)
        if repetir:
            return repetir
        if prontos and sem_link == len(prontos):
            log("O site nao deu ligacao para nenhum jogo. A sessao pode ter expirado: corra 'entrar'.")
            return "erro", None, None
        return ("espera" if len(prontos) < len(lista) else "vazio"), None, None

    def comecar(self):
        """No primeiro jogo: cena de inicio, so depois a live. O jogo so aparece quando estiver pronto."""
        if self.comecou:
            return
        if self.ensaio or not self.obs.em_directo():
            self.por_cena(self.cfg["obs"]["cena_inicio"], prender=True)
            log(f"Cena '{self.cfg['obs']['cena_inicio']}'.")
            self.dormir(3)
        self.por_no_ar()
        self.comecou = True

    def por_no_ar(self):
        if self.ensaio or self.no_ar:
            return
        if not self.obs.em_directo():
            self.obs.iniciar()
            self.dormir(15)
            if not self.obs.em_directo():
                raise RuntimeError("o OBS nao conseguiu iniciar a live")
            log("Live iniciada.")
            registo.live_comecou()
        if self.zero is None:
            self.zero = self.agora() - self.obs.segundos_no_ar()
        self.no_ar = True

    def segundos_na_live(self):
        """O contador do OBS volta a zero quando a ligacao cai: conta-se desde o inicio da live."""
        return self.obs.segundos_no_ar() if self.zero is None else self.agora() - self.zero

    def descricao(self):
        p = self.cfg["restream"]
        return restream.descricao(p["descricao_base"], self.historico, p["maximo_descricao"])

    def registar(self, jogo, endereco, segundos=None):
        if endereco in self.listados:  # partida retomada depois de o programa parar a meio
            return
        self.listados.add(endereco)
        alvo = escolha.jogador_a_seguir(jogo, self.cfg["paises_prioritarios"])
        outro = next(j for j in jogo["jogadores"] if j is not alvo)
        segundos = self.segundos_na_live() if segundos is None else segundos
        self.historico.append((segundos, f"{alvo['nome']} vs {outro['nome']}", jogo["mapa"]))

    def contar(self, jogo):
        """Conta os jogos do cla seguidos, para o ciclo de proximo()."""
        if jogo.get("favorito") and self.cfg["favoritos"]["antes_do_cla"]:
            return  # passou a frente; o ciclo continua onde estava
        self.cla_seguidos = self.cla_seguidos + 1 if do_cla(jogo) and not jogo.get("favorito") else 0

    def retomar_live(self, pasta=None, relogio=time.time):
        """A live ja estava no ar: recupera dos registos os jogos que ela ja mostrou, para a descricao final."""
        try:
            inicio = registo.live_em_curso(relogio()) or relogio() - self.obs.segundos_no_ar()
            self.zero = self.agora() - (relogio() - inicio)
            for hora, endereco, jogo, acabou in registo.desde(inicio, pasta or registo.PASTA):
                self.registar(jogo, endereco, hora - inicio)
                self.contar(jogo)
                if acabou:
                    self.feitos.add(endereco)
            log(f"Live retomada: {len(self.historico)} jogos anteriores entram na descricao final.")
        except Exception as e:
            log(f"Nao consegui recuperar os jogos anteriores desta live: {e}")

    def ver_pedidos(self):
        super().ver_pedidos()
        if not self.aceita_terminar or not ACABAR.exists():
            return
        if not self.em_jogo:
            raise Terminar
        try:
            if ACABAR.read_text() == "visto":
                return
            ACABAR.write_text("visto")  # para o terminar-no-fim.bat saber que o pedido chegou
        except OSError:
            return  # estava a ser escrito: ve-se na espera seguinte
        log("Pedido recebido: fecho a live quando este jogo acabar, depois das estatisticas.")

    def fechar_live(self):
        """O fecho pedido pela pessoa. A live pode ter sido retomada e ainda nao haver jogo escolhido."""
        try:
            self.no_ar = not self.ensaio and self.obs.em_directo()
        except Exception as e:
            log(f"O OBS nao respondeu ({e}); tento fechar na mesma.")
        self.terminar()

    def correr(self):
        lim = self.cfg["limites"]
        vazias = erros = nao_abriu = 0
        self.ouvir_youtube()
        while True:
            try:
                if self.no_ar and not self.obs.em_directo():
                    raise LiveDesligada
                self.ver_pedidos()
                estado, jogo, alvo = self.proximo()
                if estado == "vazio":
                    vazias += 1
                    log(f"Sem jogos 1v1 ranked ({vazias}/{lim['sem_jogos']}).")
                elif estado == "erro":
                    erros += 1
                elif estado == "espera":
                    vazias = erros = 0
                    log("Ha um jogo quase a abrir para espectadores; espero.")
                if vazias >= lim["sem_jogos"] or erros >= lim["erros"]:
                    return self.terminar()
                if estado != "jogo":
                    self.dormir(20 if estado == "espera" else 60)
                    continue
                vazias = 0
                log(f"Escolhido: {jogo['id']}" + (" (favorito)" if jogo.get("favorito") else ""))
                registo.escolha(jogo, self.lista, self.feitos, self.falhas, self.enderecos)
                self.buscar_confronto(alvo)
                self.comecar()
                if not self.abrir_jogo(jogo, alvo):
                    self.falhas[alvo] = self.falhas.get(alvo, 0) + 1
                    if self.sem_partida:  # a partida e que ja nao existe; nao e avaria, nao conta para desistir
                        log("Passo a outro jogo.")
                        continue
                    nao_abriu += 1
                    log(f"O CaptureAge nao abriu este jogo ({nao_abriu}/{lim['nao_abriu']}).")
                    if nao_abriu >= lim["nao_abriu"]:
                        return self.terminar()
                    continue
                self.em_jogo = True
                self.feitos.add(alvo)
                nao_abriu = 0
                ja_la_estava = self.obs.cena_actual() == self.cfg["obs"]["cena_jogo"]
                self.por_cena(self.cfg["obs"]["cena_jogo"])
                if not ja_la_estava:
                    self.dormir(2)  # o OBS so capta o CaptureAge com a cena activa
                self.registar(jogo, alvo)
                self.contar(jogo)
                registo.live_continua()
                self.acompanhar(jogo, alvo)
                self.em_jogo = False
                erros = 0
                if lim["jogos_maximos"] and len(self.historico) >= lim["jogos_maximos"]:
                    log(f"Chegou ao maximo de {lim['jogos_maximos']} jogos.")
                    return self.terminar()
            except Terminar:
                log("Pediu para terminar: fecho a live.")
                return self.fechar_live()
            except LiveDesligada:
                registo.live_acabou()
                log("Descricao, se a quiser colar:\n" + self.descricao())
                return log("A live foi parada no OBS; o programa termina aqui.")
            except Exception as e:
                erros += 1
                self.em_jogo = False
                log(f"Erro ({erros}/{lim['erros']}): {e}")
                if erros >= lim["erros"]:
                    return self.terminar()
                self.dormir(30)


def preparar_apoio(cfg, obs):
    """Nome da fonte do cartao de apoio, ou None se nao ha cartao. Sem ele, a live corre na mesma."""
    ficheiro = RAIZ / cfg["ficheiro"]
    if not cfg["ficheiro"] or not ficheiro.is_file():
        return None
    try:
        if obs.preparar_apoio(cfg, ficheiro):
            log(f"Criei a fonte '{cfg['fonte']}' no OBS, na cena do jogo. Pode muda-la de sitio e de tamanho.")
        return cfg["fonte"]
    except Exception as e:
        log(f"Nao consegui preparar o cartao de apoio ({e}); sigo sem ele.")
        return None


def tem_internet():
    try:
        socket.create_connection(("data.aoe2companion.com", 443), 2).close()
        return True
    except OSError:
        return False


def pedir_para_terminar():
    try:
        TERMINAR.write_text("")
    except OSError as e:
        log(f"Nao consegui pedir para terminar: {e}")


def pedir_para_acabar():
    try:
        if not ACABAR.exists():
            ACABAR.write_text("")
    except OSError as e:
        log(f"Nao consegui pedir para terminar no fim do jogo: {e}")


def acabar_por_fora(janelas):
    """terminar-no-fim.bat: pede ao programa que feche a live depois do jogo em curso. Sem ele, nao toca na live."""
    if janelas.unico():
        return print("O programa nao esta a correr. Para fechar ja a live, use o terminar.bat.")
    pedir_para_acabar()
    print("Pedi ao programa para terminar a live no fim deste jogo...")
    for _ in range(90):
        time.sleep(1)
        try:
            if ACABAR.read_text() == "visto":
                return print("Combinado: o jogo segue ate ao fim, mostro as estatisticas e so depois fecho a live.")
        except FileNotFoundError:
            return print("Nao ha nenhum jogo em curso: o programa esta a fechar a live.")
        except OSError:
            pass  # o programa esta a escrever nele
    ACABAR.unlink(missing_ok=True)
    print("O programa nao respondeu. Se ja estava a fechar a live, espere; se e o iniciar-current, a live fecha-se no OBS.")


def terminar_por_fora(cfg, janelas, fontes):
    """terminar.bat: pede ao programa que esta a correr que feche a live; sem nenhum a correr, fecha-a daqui."""
    if not janelas.unico():
        pedir_para_terminar()
        print("Pedi ao programa para terminar a live. Nao mexa no rato ate a outra janela dizer 'Live terminada.'")
        for _ in range(90):
            time.sleep(1)
            if not TERMINAR.exists():
                return print("O programa recebeu o pedido e esta a fechar a live.")
        TERMINAR.unlink(missing_ok=True)
        return print("O programa nao respondeu. Se ja estava a fechar a live, espere; se e o iniciar-current, a live fecha-se no OBS.")
    TERMINAR.unlink(missing_ok=True)
    obs = fontes.OBS(cfg["obs"])
    if not obs.em_directo():
        return log("Nao ha nenhuma live no ar.")
    painel = restream.Painel(cfg["restream"], janelas, time.sleep, log)
    obs.silenciar()
    try:
        realizador = Realizador(cfg, None, obs, janelas, None, painel)
        realizador.retomar_live()
        realizador.fechar_live()
    finally:
        obs.repor_som()


def do_cla(jogo):
    return any(j.get("cla") for j in jogo["jogadores"])


def cores_do_jogo(jogo):
    """Cores dos jogadores, ou None (todas) quando o site nao as mostra."""
    cores = {j["cor"] for j in jogo["jogadores"]}
    return None if None in cores else cores


def pedir_sessao(recs):
    log("Inicie sessao com Steam ou Xbox na janela do Chrome que este programa abriu (canto superior). Espero 5 minutos.")
    if not recs.esperar_sessao(300):
        sys.exit("A sessao no aoe2recs.com nao foi iniciada nessa janela.")
    log("Sessao iniciada no aoe2recs.com.")


def main():
    import cla as clas
    import fontes
    import janelas
    sys.stdout.reconfigure(errors="replace")  # nomes em chines, etc.
    cfg = ler_config()
    modo = sys.argv[1] if len(sys.argv) > 1 else "live"
    if modo not in ("entrar", "painel", "listar", "ensaio", "terminar", "terminar-no-fim", "live"):
        sys.exit(__doc__)

    if modo == "painel":
        for campo, onde in (("separador", "o separador 'Stream Information'"), ("titulo", "o campo Title"),
                            ("descricao", "o campo Description"), ("update", "o botao Update")):
            print(f"Ponha o rato sobre {onde}, sem clicar. Gravo em 8 segundos.")
            time.sleep(8)
            cfg["restream"][campo] = janelas.posicao_do_rato(janelas.OBS)
        cfg["restream"]["tamanho_da_janela"] = janelas.tamanho(janelas.OBS)
        CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Gravado.")
        return
    titulo = nome_live.preparar(cfg)
    if modo == "terminar":
        return terminar_por_fora(cfg, janelas, fontes)
    if modo == "terminar-no-fim":
        return acabar_por_fora(janelas)

    cla = clas.Cla(cfg["cla"]) if cfg.get("cla", {}).get("nome") else None
    favoritos = clas.Favoritos(cfg["cla"], RAIZ / "favoritos.txt", log)
    if not janelas.unico():
        sys.exit("O Atalaia ja esta a correr noutra janela. Feche-a primeiro.")
    recs = fontes.Recs(cfg["paises_prioritarios"])
    try:
        if modo == "entrar":
            pedir_sessao(recs)
            return
        if modo == "listar":
            print("Favoritos: " + (", ".join(favoritos.linhas()) or "nenhum"))
            if cla:
                do_seu = cla.jogos()
                print(f"Cla {cfg['cla']['nome']}: " + ("nao respondeu" if do_seu is None else f"{len(cla.membros())} membros, {len(do_seu)} jogos 1v1 ranked"))
                for j, _ in do_seu or []:
                    print(" - " + " vs ".join(f"{p['nome']} {p['elo']}" for p in j["jogadores"]) + (" (ainda nao abriu)" if j["espera"] else ""))
            jogos = recs.jogos() or []
            servem = escolha.ordenar(jogos, cfg["paises_prioritarios"])
            for nota, grupo in (("Servem, por ordem:", servem), ("Excluidos:", [j for j in jogos if j not in servem])):
                print(nota)
                for j in grupo:
                    print(" - " + " vs ".join(f"{p['nome']} [{p['pais'] or '-'}] {p['elo']}{' EM STREAM' if p['stream'] else ''}"
                                              for p in j["jogadores"])
                          + ("" if j["ranked_1v1"] else " (nao e 1v1 ranked)") + (" (ainda nao abriu)" if j["espera"] else ""))
            e = next((j for j in servem if not j["espera"]), None)
            print(f"Escolheria: {e['id']} (a seguir {escolha.jogador_a_seguir(e, cfg['paises_prioritarios'])['nome']})"
                  if e else "Nenhum jogo serve agora.")
            return
        recs.jogos()
        if not recs.esperar_sessao(9):
            pedir_sessao(recs)
        obs = fontes.OBS(cfg["obs"])
        largura, altura = janelas.ecra()
        if (largura, altura) == (1920, 1080):
            obs.medida = largura, altura
        elif (largura, altura) != (2560, 1440):
            log(f"O ecra esta a {largura}x{altura}: so foi preparado para 2560x1440 e 1920x1080, e pode falhar cliques.")
        if modo == "ensaio" and obs.em_directo():
            sys.exit("O OBS esta em directo. Faca o ensaio com a live desligada.")
        em_directo = obs.em_directo()
        painel = restream.Painel(cfg["restream"], janelas, time.sleep, log,
                                 lambda: registo.guardar_falha(janelas.fotografar(janelas.OBS), "_obs"))
        if modo == "ensaio":
            cfg["limites"]["jogos_maximos"] = cfg["limites"]["jogos_no_ensaio"]
            log(f"O ensaio para sozinho ao fim de {cfg['limites']['jogos_no_ensaio']} jogos.")
            log(f"Nome da live: {titulo}")
            painel.actualizar(titulo, cfg["restream"]["descricao_base"], carregar=False)
        elif em_directo:
            if input("O OBS ja esta em directo. Assumir essa live? (s/n) ").strip().lower() != "s":
                return
        em_falta = obs.em_falta()
        if em_falta:
            sys.exit("Nao existe no OBS: " + ", ".join(em_falta) + ". Corrija os nomes em config.json.")
        if modo == "live" and not em_directo:
            log(f"Nome da live: {titulo}")
            if not painel.actualizar(titulo, cfg["restream"]["descricao_base"]):
                janelas.copiar(titulo)
                print("O nome esta copiado: cole-o no painel Stream Information do OBS, carregue em Update e depois em Enter aqui.")
                print("Sem resposta, a live comeca daqui a 3 minutos com o nome que la estiver.")
                if not janelas.esperar_enter(180):
                    log("Ninguem respondeu: comeco a live com o nome anterior. O novo entra com a descricao, no fim.")
        PARAR.unlink(missing_ok=True)
        TERMINAR.unlink(missing_ok=True)
        ACABAR.unlink(missing_ok=True)
        janelas.manter_acordado()
        janelas.vigiar_teclas(pedir_para_terminar, pedir_para_acabar)
        print("Para usar o PC: Ctrl+Alt+P pausa e retoma. Para fechar ja a live: Ctrl+Alt+T ou terminar.bat.")
        print("Para a fechar so no fim do jogo em curso, com as estatisticas: Ctrl+Alt+F ou terminar-no-fim.bat.")
        apoio = preparar_apoio(cfg["apoio"], obs)
        try:
            obs.silenciar()
            realizador = Realizador(cfg, recs, obs, janelas, os.startfile, painel, ensaio=modo == "ensaio", cla=cla,
                                    favoritos=favoritos, apoio=apoio, estilos=confronto.Estilos())
            realizador.titulo = None if em_directo else titulo
            if em_directo:
                realizador.retomar_live()
            realizador.correr()
        finally:
            if apoio:
                try:
                    obs.mostrar_apoio(apoio, False)
                except Exception:
                    log("Nao consegui esconder o cartao de apoio: esconda-o no OBS.")
            obs.repor_som()
    except KeyboardInterrupt:
        log("Interrompido por si. Se havia live, continua ligada no OBS.")
    finally:
        try:
            recs.fechar()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        log(f"Atalaia {VERSAO}. Modo: " + " ".join(sys.argv[1:] or ["live"]))
        main()
    except SystemExit as e:
        if e.code:
            log(f"Parou: {e.code}")
        sys.exit(1 if e.code else 0)
    except Exception:
        log(traceback.format_exc())
        sys.exit(1)
