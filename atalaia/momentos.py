"""Reconhece grandes momentos da partida no ecra do CaptureAge, para o cao da live reagir ao que aconteceu.

Os nomes sao os que a pagina do cao conhece. Na duvida nao diz nada: a frase dele da nome ao que se passou.
"""
import ecras
from castelos import Castelos

CASTELO, MANGONEL, JAVALI = "castelo_negado", "tiro_mangonel", "aldeao_javali"
CASTLE, IMPERIAL = "castle_em_breve", "imperial_em_breve"  # avisos: o que esta para acontecer
QUASE = {CASTLE: dict(comida=700, ouro=150), IMPERIAL: dict(comida=900, ouro=700)}  # custam 800 e 200, 1000 e 800
CLIQUE = {1: (400, 0), 2: (600, 120), 3: (600, 480)}  # comida e ouro que desaparecem quando se clica a idade seguinte a esta
PRIMEIRO, PARADO = "primeiro_ataque", "tc_parado"
PAUSA, PARADO_HA = "pausa", 8  # segundos reais com o relogio do jogo parado
JA_IA_A_MEIO = 600   # segundos de jogo; a quem chega depois disto ja lhe escapou o primeiro ataque
SO_CACA = 900        # segundos de jogo; daqui em diante um pisco e guerra, mesmo que nao se visse o primeiro ataque
AO_PE = 8            # pixeis do minimapa: a cacar so ha unidades de um jogador a volta do pisco
SEM_IDADE = 1200     # segundos de jogo; ate aqui, um brasao que nao se leu nao impede o aviso de Castle
PRIMEIRO_CASTELO = 780  # segundos de jogo; nas partidas gravadas o primeiro foi mandado construir aos 855
MAPA = 307, 151      # tamanho do minimapa em que `px` vem
SALTO_MAXIMO = 8     # segundos de jogo entre leituras: mais do que isso e o CaptureAge a acelerar
MORTOS_DE_UMA_VEZ = 6
FIM_DO_JAVALI = 480  # segundos de jogo; depois disso quem mata aldeoes e o adversario
CONFIRMAR_ALDEAO = 10  # segundos de jogo: um aldeao que se esconde no Town Center volta antes


class TownCenter:
    """O Town Center de um jogador, antes da Castle Age: ha quanto tempo nao sai de la um aldeao.

    Tambem investiga, e isso nao se ve no ecra. A passagem de idade reconhece-se pela comida que desaparece;
    para o resto (Loom, Wheelbarrow) da-se o desconto do tempo que demoram.
    """
    PARADO = 120                 # segundos de jogo
    DESCONTO = {1: 25, 2: 75}    # por idade
    SEM_VER = 20                 # com um buraco maior do que isto nas leituras, recomeca a contar

    def __init__(self):
        self.desde = self.ultima = self.havia = None
        self.idade, self.a_investigar, self.avisou = 0, False, False

    def ver(self, relogio, aldeoes, idade, clicou):
        """True uma vez por partida, quando passa dois minutos sem fazer nada."""
        if self.ultima is None or relogio - self.ultima > self.SEM_VER:
            self.desde = None
        nasceu = self.havia is not None and aldeoes > self.havia
        self.ultima, self.havia = relogio, aldeoes
        if clicou:
            self.a_investigar = True
        elif nasceu:
            self.desde, self.a_investigar = relogio, False
        if idade and idade > self.idade:
            # A idade chegou: o Town Center ficou livre agora. Se nao se sabia a anterior, espera pelo proximo aldeao.
            self.desde, self.a_investigar = relogio if self.idade else None, False
            self.idade = idade
        if self.avisou or self.a_investigar or self.desde is None or self.idade not in self.DESCONTO:
            return False
        self.avisou = relogio - self.desde >= self.PARADO + self.DESCONTO[self.idade]
        return self.avisou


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

    def __init__(self, quase=None):
        self.quase = {**QUASE, **(quase or {})}
        self.avisados = set()              # cada aviso, uma vez por partida: e para o primeiro que la chega
        self.idade = self.vista = 0        # a maior que ja se viu a qualquer dos dois; conta a segunda leitura
        self.tinha = [None, None]          # (comida, ouro) na ultima leitura boa de cada jogador
        self.tarde = set()                 # avisos que ja nao fazem sentido: alguem clicou ou la chegou
        self.town_centers = [TownCenter(), TownCenter()]
        self.comecou = None                # relogio da primeira leitura
        self.recursos = []                 # [(comida, ouro, idade)] nesta leitura
        self.castelos = Castelos()
        self.pausa = Pausa()
        self.avisou = False                # um erro repetido so se escreve uma vez no log
        self.relogio = None
        self.lidas = [None, None]          # (tropas, aldeoes) nesta leitura, ou None
        self.contas = [None, None]         # a ultima leitura boa: (relogio, tropas, aldeoes)
        self.com_mangonel = [-99, -99]     # relogio da ultima vez que se viram mangoneis de cada jogador
        self.baixa = [None, None]          # aldeao que falta: (relogio, quantos havia)
        self.queda = [None, None]          # tropas que cairam de uma vez: quantas ficaram

    def ver(self, ecra, mapa, px, cores, relogio, agora, piscos=()):
        """`mapa`: o minimapa em tamanho real; `piscos`: [(x, y, pixeis)] em fraccoes dele. Sem relogio, ou com ele parado, nada se conclui."""
        self.lidas, self.recursos = [None, None], []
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
        antes, self.lidas = self.contas, ecras.contas(ecra)
        self.contas = [(relogio, *lida) if lida else velha for lida, velha in zip(self.lidas, antes)]
        for lado in (0, 1):
            if self.lidas[lado]:
                if self._tiro(lado, antes):
                    achados.append(MANGONEL)
                if self._javali(lado, antes):
                    achados.append(JAVALI)
        if self._primeiro_ataque(piscos, px, cores):
            achados.append(PRIMEIRO)
        return achados + self._avisos(ecra)

    @property
    def a_cacar(self):
        """Ainda nao houve um ataque entre os jogadores: os piscos sao de javalis e ovelhas."""
        return self.comecou is not None and self.comecou <= JA_IA_A_MEIO and PRIMEIRO not in self.avisados and self.relogio < SO_CACA

    def _primeiro_ataque(self, piscos, px, cores):
        """O primeiro pisco com unidades dos dois jogadores a volta."""
        if self.comecou is None:
            self.comecou = self.relogio
        if PRIMEIRO in self.avisados or self.comecou > JA_IA_A_MEIO:
            return False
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
        self.recursos = ecras.recursos(ecra)
        maior = max(idade or 0 for _, _, idade in self.recursos)
        if maior == self.vista:
            self.idade = max(self.idade, maior)
        self.vista = maior
        if self.idade >= 3:
            self.tarde.add(CASTLE)
        if self.idade >= 4:
            self.tarde.add(IMPERIAL)
        novos = []
        for lado, (comida, ouro, idade) in enumerate(self.recursos):
            if None in (comida, ouro):
                continue
            antes, self.tinha[lado], aviso = self.tinha[lado], (comida, ouro), None
            gastou = CLIQUE.get(idade) if antes else None
            clicou = bool(gastou) and antes[0] - comida >= gastou[0] and antes[1] - ouro >= gastou[1]
            if clicou and idade > 1:
                self.tarde.add(CASTLE if idade == 2 else IMPERIAL)
            if self.lidas[lado] and self.idade < 3 and self.town_centers[lado].ver(self.relogio, self.lidas[lado][1], idade, clicou):
                novos.append(PARADO)
            if max(self.idade, maior) < 3 and (idade or self.relogio < SEM_IDADE):
                aviso = CASTLE
            elif self.idade == 3 and idade == 3:
                aviso = IMPERIAL
            if not aviso or aviso in self.avisados | self.tarde or not antes:
                continue
            preco = self.quase[aviso]["comida"], self.quase[aviso]["ouro"]
            if comida > preco[0] and ouro > preco[1] and antes[0] > .6 * preco[0] and antes[1] > .6 * preco[1]:
                self.avisados.add(aviso)
                novos.append(aviso)
        return novos

    @staticmethod
    def _perdidas(antes, agora):
        """Tropas a menos entre duas leituras seguidas; None se estao longe demais uma da outra."""
        if not antes or not agora or not 0 < agora[0] - antes[0] <= SALTO_MAXIMO:
            return None
        return antes[1] - agora[1]

    def _tiro(self, lado, antes):
        """Muitas tropas mortas entre duas leituras, com mangoneis do outro lado, e que na leitura seguinte nao voltaram."""
        outro, tropas = 1 - lado, self.contas[lado][1]
        esperava, self.queda[lado] = self.queda[lado], None
        if esperava is not None and tropas <= esperava + 1:
            return True
        perdidas, dele = self._perdidas(antes[lado], self.contas[lado]), self._perdidas(antes[outro], self.contas[outro])
        if (perdidas or 0) >= MORTOS_DE_UMA_VEZ and dele is not None and dele <= 2 and self.relogio - self.com_mangonel[outro] <= 60:
            self.queda[lado] = tropas
        return False

    def _javali(self, lado, antes):
        """No inicio do jogo, um aldeao a menos que nao volta, sem tropas do adversario alem do batedor."""
        velho, novo, dele = antes[lado], self.contas[lado], self.contas[1 - lado]
        if self.relogio > FIM_DO_JAVALI or not dele or dele[1] > 1:
            self.baixa[lado] = None
            return False
        if self.baixa[lado]:
            quando, havia = self.baixa[lado]
            if novo[2] != havia - 1 or novo[0] - velho[0] > SALTO_MAXIMO:
                self.baixa[lado] = None  # voltou, ou nasceu outro e ja nao se sabe
            elif self.relogio - quando >= CONFIRMAR_ALDEAO:
                self.baixa[lado] = None
                return True
        elif velho and 0 < novo[0] - velho[0] <= SALTO_MAXIMO and velho[2] - novo[2] == 1:
            self.baixa[lado] = novo[0], velho[2]
        return False
