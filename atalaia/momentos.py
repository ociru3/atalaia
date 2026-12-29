"""Reconhece grandes momentos da partida no ecra do CaptureAge, para o cao da live reagir ao que aconteceu.

Os nomes sao os que a pagina do cao conhece. Na duvida nao diz nada: a frase dele da nome ao que se passou.
"""
import ecras
from avisos import Avisos
from castelos import Castelos
from edificios import Edificios

CASTELO, MANGONEL, JAVALI = "castelo_negado", "tiro_mangonel", "aldeao_javali"
ATACADO, CONVERSAO = "castelo_atacado", "wololo"            # o CaptureAge escreve-os
TREBS = "trebs_abertas"
EDIFICIO, PERDAS, LUTA = "edificio_destruido", "muitas_baixas", "mangonel_luta"
CASTLE, IMPERIAL = "castle_em_breve", "imperial_em_breve"  # avisos: o que esta para acontecer
QUASE = {CASTLE: dict(comida=700, ouro=150), IMPERIAL: dict(comida=900, ouro=700)}  # custam 800 e 200, 1000 e 800
PRIMEIRO, PARADO = "primeiro_ataque", "tc_parado"
MUITO = dict(ouro=1000, comida=1500, madeira=1000)  # mais do que isto por gastar; os eventos chamam-se muito_ouro, muita_comida e muita_madeira
A_MAIS = dict(ouro="muito_ouro", comida="muita_comida", madeira="muita_madeira")
EXERCITO, POUCAS, LONGO, TARDE = "exercito_perdido", "poucas_tropas", "jogo_longo", "feudal_tarde"
AOS_20 = dict(relogio=1200, tropas=10)  # quem aos 20 minutos de jogo tem menos do que isto
JOGO_LONGO, FEUDAL_TARDE = 3600, 780    # segundos de jogo
A_HORA = 60          # segundos de jogo durante os quais ainda vem a proposito
TC_PARADO = 120  # segundos, ao todo, com o Town Center parado
PAUSA, PARADO_HA = "pausa", 8  # segundos reais com o relogio do jogo parado
JA_IA_A_MEIO = 600   # segundos de jogo; a quem chega depois disto ja lhe escapou o primeiro ataque
SO_CACA = 900        # segundos de jogo; daqui em diante um pisco e guerra, mesmo que nao se visse o primeiro ataque
AO_PE = 8            # pixeis do minimapa: a cacar so ha unidades de um jogador a volta do pisco
PRIMEIRO_CASTELO = 780  # segundos de jogo; nas partidas gravadas o primeiro foi mandado construir aos 855
MAPA = 307, 151      # tamanho do minimapa em que `px` vem
SALTO_MAXIMO = 12    # segundos de jogo entre leituras: mais do que isso e o CaptureAge a acelerar
UM_TIRO, MUITAS = 5, 6     # tropas perdidas de uma leitura para a outra: por um mangonel, e ao todo
VALOR_DE_UM_TIRO = 500     # 3 elefantes de batalha valem uns 600: um tiro que mata poucas tropas caras tambem conta
FIM_DO_JAVALI = 480  # segundos de jogo; depois disso quem mata aldeoes e o adversario


class Pausa:
    """O relogio do jogo parado a meio da partida. Nas gravacoes so parou assim em pausas e quando a internet caiu."""

    def __init__(self):
        self.relogio = self.desde = None
        self.andou = self.iguais = 0  # leituras novas desde o ultimo aviso, e leituras seguidas com o mesmo valor

    def ver(self, relogio, agora):
        """True uma vez por pausa."""
        if relogio is None:
            return False
        if relogio != self.relogio:
            self.relogio, self.desde, self.iguais = relogio, agora, 0
            self.andou += 1
            return False
        self.iguais += 1
        if self.andou < 3 or self.iguais < 3 or agora - self.desde < PARADO_HA:
            return False  # a carregar, ou um algarismo mal lido a meio de uma pausa ja avisada
        self.andou = 0
        return True


class Momentos:
    """Um por partida. `ver` devolve os momentos novos desta leitura."""

    def __init__(self, quase=None, muito=None):
        self.muito, self.tinham, self.ditos = {**MUITO, **(muito or {})}, {}, set()  # os limites; a ultima leitura de cada recurso; de quem ja se disse
        self.seguidas = {}                 # {momento: quantas leituras seguidas o confirmam}
        self.quase = {**QUASE, **(quase or {})}
        self.avisados = set()              # cada aviso, uma vez por partida: e para o primeiro que la chega
        self.idade = self.vista = 0        # a maior que ja se viu a qualquer dos dois; conta a segunda leitura
        self.tinha = [None, None]          # (comida, ouro) na ultima leitura boa de cada jogador
        self.tarde = set()                 # avisos que ja nao fazem sentido: alguem clicou ou la chegou
        self.parados = [None, None]        # segundos de Town Center parado de cada jogador, nesta leitura
        self.estavam = [None, None]        # a ultima leitura boa desses segundos
        self.despedidos = set()            # os jogadores de quem ja se disse
        self.comecou = None                # relogio da primeira leitura
        self.recursos = []                 # [(comida, ouro, idade)] nesta leitura
        self.castelos, self.edificios, self.avisos = Castelos(), Edificios(), Avisos()
        self.pausa = Pausa()
        self.avisou = False                # um erro repetido so se escreve uma vez no log
        self.relogio = None
        self.lidas = [None, None]          # (tropas, aldeoes) nesta leitura, ou None
        self.contas = [None, None]         # a ultima leitura boa
        self.baixas = [None, None]         # (relogio, ecras.Baixas) da ultima leitura boa dos dois jogadores
        self.valores = [None, None]        # (relogio, valor do exercito) da ultima vez que se leu
        self.perdidas = 0                  # tropas mortas pelo ultimo tiro de mangonel
        self.com_mangonel = [-99, -99]     # relogio da ultima vez que se viram mangoneis de cada jogador
        self.trebs = [False, False]        # se cada jogador tinha trebs abertas na ultima leitura
        self.sozinhos = [None, None]       # aldeoes mortos sem ser pelo adversario, na ultima leitura
        self.ja_mortos = [None, None]      # os que ja se disseram

    def ver(self, ecra, mapa, px, cores, relogio, agora, piscos=(), brancos=()):
        """`mapa`: o minimapa em tamanho real; `piscos`: [(x, y, pixeis)] em fraccoes dele; `brancos`: os pontos brancos, como em `px`. Sem relogio, ou com ele parado, nada se conclui."""
        self.lidas, self.recursos, self.parados = [None, None], [], [None, None]
        if self.pausa.ver(relogio, agora):
            self.tarde.discard(PAUSA)
            return [PAUSA]
        if relogio is None or relogio == self.relogio:
            return []
        self.tarde.add(PAUSA)  # o jogo anda
        self.relogio = relogio
        achados = [CASTELO] if relogio >= PRIMEIRO_CASTELO and self.castelos.ver(mapa, px, cores, agora) else []
        for lado, tem in enumerate(ecras.mangoneis(ecra)):
            if tem:
                self.com_mangonel[lado] = relogio
        antes, self.trebs = self.trebs, ecras.trebs_abertas(ecra)
        achados += [TREBS] * any(agora_tem and not tinha for tinha, agora_tem in zip(antes, self.trebs))
        self.lidas = ecras.contas(ecra)
        self.contas = [lida or velha for lida, velha in zip(self.lidas, self.contas)]
        antes, lidas = self.baixas, ecras.baixas(ecra)
        if None not in lidas:  # os numeros de um conferem-se com os do outro
            self.baixas = [(relogio, lida) for lida in lidas]
            for lado in (0, 1):
                achados += [nome for nome in self._mortes(lado, antes) if nome not in achados]
                if lidas[lado].valor is not None:
                    self.valores[lado] = relogio, lidas[lado].valor
                if self._javali(lado):
                    achados.append(JAVALI)
        atacado, convertida = self.avisos.ver(ecra)
        achados += [ATACADO] * atacado + [CONVERSAO] * convertida
        if self.edificios.ver(px, brancos, agora):
            achados.append(EDIFICIO)
        if self._primeiro_ataque(piscos, px, cores):
            achados.append(PRIMEIRO)
        return achados + self._avisos(ecra)

    @property
    def a_cacar(self):
        """Ainda nao houve um ataque entre os jogadores: os piscos sao de javalis e ovelhas."""
        return self.comecou is not None and self.comecou <= JA_IA_A_MEIO and PRIMEIRO not in self.avisados and self.relogio < SO_CACA

    def _primeiro_ataque(self, piscos, px, cores):
        """O primeiro pisco com unidades dos dois jogadores a volta, quando ja ha mais tropas do que os batedores."""
        if self.comecou is None:
            self.comecou = self.relogio
        if PRIMEIRO in self.avisados or self.comecou > JA_IA_A_MEIO:
            return False
        lidas = [c[0] for c in self.contas if c]
        if lidas and max(lidas) < 3:
            return False  # um javali cacado com o batedor do adversario a ver
        for fx, fy, _ in piscos:
            x, y, perto = fx * MAPA[0], fy * MAPA[1], {}
            for (a, b), cor in px.items():
                if cor in cores and (a - x) ** 2 + (b - y) ** 2 <= AO_PE ** 2:
                    perto[cor] = perto.get(cor, 0) + 1
            if sum(n >= 2 for n in perto.values()) >= 2:
                self.avisados.add(PRIMEIRO)
                return True
        return False

    def _avisos(self, ecra):
        """O primeiro jogador que junta quase o preco da idade seguinte, e o Town Center parado.

        Entre os 700 de comida e o clique podem passar so 7 segundos de jogo, por isso nao se espera por outra
        leitura: basta que a anterior ja andasse perto, senao e um algarismo mal lido.
        """
        self.recursos, self.parados = ecras.recursos(ecra), ecras.parados(ecra)
        maior = max(idade or 0 for _, _, idade in self.recursos)
        if maior == self.vista:
            self.idade = max(self.idade, int(maior))
        self.vista = maior
        if maior > 2:
            self.tarde.add(CASTLE)  # alguem ja clicou
        if maior > 3:
            self.tarde.add(IMPERIAL)
        novos = []
        for lado, (comida, ouro, idade) in enumerate(self.recursos):
            tempo = self.parados[lado]
            antes, self.estavam[lado] = self.estavam[lado], self.estavam[lado] if tempo is None else tempo
            # Duas leituras seguidas a concordar: um algarismo mal lido nao chega. 2.5 ainda e antes da Castle Age.
            if lado not in self.despedidos and idade and idade < 3 and None not in (antes, tempo) and antes > TC_PARADO and 0 <= tempo - antes <= 20:
                self.despedidos.add(lado)
                novos.append(PARADO)
            if None in (comida, ouro):
                continue
            antes, self.tinha[lado], aviso = self.tinha[lado], (comida, ouro), {2: CASTLE, 3: IMPERIAL}.get(idade)
            if not aviso or aviso in self.avisados | self.tarde or not antes:
                continue
            preco = self.quase[aviso]["comida"], self.quase[aviso]["ouro"]
            if comida > preco[0] and ouro > preco[1] and antes[0] > .6 * preco[0] and antes[1] > .6 * preco[1]:
                self.avisados.add(aviso)
                novos.append(aviso)
        return novos + self._a_mais(ecras.madeiras(ecra)) + self._horas()

    def _a_mais(self, madeiras):
        """Quem tem recursos a mais por gastar, em duas leituras seguidas. Uma vez por jogador e por recurso."""
        novos = []
        for lado, ((comida, ouro, _), madeira) in enumerate(zip(self.recursos, madeiras)):
            for nome, tem in (("ouro", ouro), ("comida", comida), ("madeira", madeira)):
                if tem is None:
                    continue
                antes, self.tinham[nome, lado] = self.tinham.get((nome, lado), 0), tem
                if (nome, lado) not in self.ditos and min(antes, tem) > self.muito[nome]:
                    self.ditos.add((nome, lado))
                    novos.append(A_MAIS[nome])
        return novos

    def _horas(self):
        """O que so se diz a uma certa hora do jogo, uma vez por partida e com duas leituras seguidas a concordar."""
        idades, tropas = [idade for _, _, idade in self.recursos], [c[0] for c in self.lidas if c]
        ha = lambda inicio: inicio <= self.relogio < inicio + A_HORA
        casos = {TARDE: ha(FEUDAL_TARDE) and None not in idades and max(idades) < 2,
                 POUCAS: ha(AOS_20["relogio"]) and len(tropas) == 2 and min(tropas) < AOS_20["tropas"],
                 LONGO: ha(JOGO_LONGO)}
        self.seguidas = {nome: self.seguidas.get(nome, 0) + 1 for nome, sim in casos.items() if sim}
        novos = [nome for nome, n in self.seguidas.items() if n >= 2 and nome not in self.ditos]
        self.ditos.update(novos)
        return novos

    def _mortes(self, lado, antes):
        """O que mudou na tabela de baixas desde a ultima leitura: tiro de mangonel, muitas tropas perdidas, aldeao morto pelo javali."""
        outro, velho, novo = 1 - lado, antes[lado], self.baixas[lado]
        if not velho or novo[0] - velho[0] > SALTO_MAXIMO:
            return []
        (velho, novo), (dele_antes, dele) = (velho[1], novo[1]), (antes[outro][1], self.baixas[outro][1])
        mortes, matou = novo.mortes - velho.mortes, dele.matou - dele_antes.matou
        if abs(mortes - matou) > 1 or not 0 <= mortes <= 60:
            return []  # as duas colunas tem de contar o mesmo, senao e um algarismo mal lido
        tropas = mortes - (novo.aldeoes_mortos - velho.aldeoes_mortos)
        dele_perdidas = dele.mortes - dele_antes.mortes
        quando, valor = self.valores[lado] or (-99, 0)
        caras = novo.valor is not None and self.relogio - quando <= 2 * SALTO_MAXIMO and valor - novo.valor >= VALOR_DE_UM_TIRO
        if self.relogio - self.com_mangonel[outro] <= 60:
            if dele_perdidas <= 2 and (tropas >= UM_TIRO or tropas >= 3 and caras):
                self.perdidas = tropas
                return [MANGONEL]
            if tropas >= 2:
                return [LUTA] + [EXERCITO] * (tropas >= UM_TIRO)
        return [PERDAS] * (tropas >= MUITAS) + [EXERCITO] * (tropas >= UM_TIRO)

    def _javali(self, lado):
        """No inicio do jogo, morreu um aldeao que o adversario nao matou. Confirma-se na leitura seguinte."""
        if self.relogio > FIM_DO_JAVALI:
            return False
        sozinhos = self.baixas[lado][1].aldeoes_mortos - self.baixas[1 - lado][1].aldeoes_que_matou
        antes, self.sozinhos[lado] = self.sozinhos[lado], sozinhos
        if self.ja_mortos[lado] is None:
            self.ja_mortos[lado] = sozinhos  # quem abre o jogo a meio
        if antes != sozinhos or sozinhos <= self.ja_mortos[lado]:
            return False
        self.ja_mortos[lado] = sozinhos
        return True
