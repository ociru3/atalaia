"""Leitura local do minimapa (sem IA): zonas de tensao e bases de um jogador."""
import colorsys

# Tom (0..360) de cada cor. O CaptureAge mistura a cor com o terreno: o verde aparece como (96, 210, 30).
# A agua funda e azul, (54, 87, 180), com o tom entre 204 e 227: o jogador azul comeca logo a seguir.
TONS = {1: (228, 260), 2: (340, 22), 3: (75, 150), 4: (46, 70), 5: (152, 200), 6: (280, 335), 8: (22, 42)}
TODAS = set(TONS) | {7}  # 7 e o cinzento
GRELHA = 14
SATURACAO, BRILHO = 0.62, 0.5  # o terreno e as arvores ficam abaixo disto


DESCONHECIDO = -1  # branco: moldura da camara ou alerta por cima do mapa


def cor_de(r, g, b):
    """Numero do jogador (1 a 8) com esta cor, ou None."""
    maior, menor = max(r, g, b), min(r, g, b)
    d = maior - menor
    if d <= 16 and 100 <= maior <= 155:
        return 7
    if maior < BRILHO * 255 or d < 0.42 * maior:
        return None
    if maior == r:
        tom = 60 * ((g - b) / d) % 360
    elif maior == g:
        tom = 60 * ((b - r) / d) + 120
    else:
        tom = 60 * ((r - g) / d) + 240
    if d < SATURACAO * maior and not 152 <= tom < 185:  # so o azul-turquesa e desbotado: (90, 225, 205)
        return None
    for n, (a, z) in TONS.items():
        if a <= tom < z or (a > z and (tom >= a or tom < z)):
            return n
    return None


def longe_da_cor(rgb, cor):
    """De 0 a 180: a que distancia esta um tom do de um jogador, mesmo desmaiado como nos quadros do CaptureAge."""
    tom, saturacao, _ = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    if cor == 7 or saturacao < .12:
        return 0 if cor == 7 and saturacao < .12 else 180
    a, z = TONS[cor]
    return abs((tom * 360 - (a + (z if z > a else z + 360)) / 2 + 180) % 360 - 180)


def pixeis(img, cores=None):
    """{(x, y): cor} dos pixeis de jogadores e dos brancos, dentro do losango.

    `cores` limita aos jogadores do jogo: ouro e pedra confundem-se com amarelo e laranja.
    """
    # O cinzento (7) confunde-se com pedra e interface: so conta se um jogador do jogo o usar.
    usadas = cores or set(TONS)
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    out, brancos = {}, set()
    for y in range(h):
        for x in range(w):
            if abs(x / w - 0.5) + abs(y / h - 0.5) > 0.48:
                continue
            r, g, b = px[x, y]
            if min(r, g, b) > 130 and max(r, g, b) - min(r, g, b) < 40:
                out[x, y] = DESCONHECIDO
                continue
            n = cor_de(r, g, b)
            if n in usadas:
                out[x, y] = n
    # O contorno esbatido da moldura tambem nao e de fiar.
    for x, y in [p for p, c in out.items() if c == DESCONHECIDO]:
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                if (x + dx, y + dy) in out:
                    out[x + dx, y + dy] = DESCONHECIDO
                else:
                    brancos.add((x + dx, y + dy))
    for p in brancos:
        out[p] = DESCONHECIDO
    return out


def mudancas(a, b):
    """Quantos pixeis de jogador mudaram entre duas leituras de `pixeis`."""
    return sum(1 for p in a.keys() | b.keys()
               if a.get(p) != b.get(p) and DESCONHECIDO not in (a.get(p), b.get(p)))


def parecido(antes, agora):
    """Duas leituras seguidas do mesmo minimapa, ja desenhado."""
    return bool(antes) and not outro_jogo(antes, agora)


def outro_jogo(antes, agora):
    """Verdadeiro se quase nada do que estava no minimapa anterior continua la."""
    uteis = [p for p, c in antes.items() if c != DESCONHECIDO]
    if len(uteis) < 20:
        return True
    iguais = sum(1 for p in uteis if agora.get(p) in (antes[p], DESCONHECIDO))
    return iguais < 0.5 * len(uteis)


def agrupar(pontos, tamanho):
    """{(cx, cy): {cor: pixeis}} a partir de {(x, y): cor}."""
    w, h = tamanho
    out = {}
    for (x, y), cor in pontos.items():
        if cor != DESCONHECIDO:
            c = out.setdefault((x * GRELHA // w, y * GRELHA // h), {})
            c[cor] = c.get(cor, 0) + 1
    return out


def celulas(img, cores=None):
    return agrupar(pixeis(img, cores), img.size)


def centro(cel):
    """Centro da celula em fraccoes (0..1) do recorte do minimapa."""
    return ((cel[0] + 0.5) / GRELHA, (cel[1] + 0.5) / GRELHA)


class Tensao:
    """Procura combate pelo movimento: o que nao muda entre imagens e edificio e nao conta.

    Uma zona so interessa se houver unidades a mexer e outra cor por perto. Se so um
    lado mexe (ex.: aldeoes junto a uma torre inimiga), a camara sai ao fim de
    `max_calmo` segundos; com os dois lados a mexer fica ate `max_combate`.
    Depois de sair, a zona fica `descanso` segundos sem poder ser escolhida.
    """

    def __init__(self, cores=None, max_calmo=24, max_combate=90, descanso=90, minimo=6, memoria=3):
        self.cores = cores
        self.max_calmo, self.max_combate, self.descanso = max_calmo, max_combate, descanso
        self.minimo, self.memoria = minimo, memoria
        self.anteriores = []
        self.castigo = []      # [(ponto, ate_quando)]
        self.actual = None     # ponto onde a camara esta
        self.desde = 0
        self.visto = 0         # ultima vez que se viu accao no ponto actual
        self.carencia = 8      # tolera uma leitura sem accao antes de sair

    def _moveis(self, agora_px):
        """Pixeis de jogador que, em alguma imagem recente, tinham outra cor ou nenhuma."""
        return {p: cor for p, cor in agora_px.items() if cor != DESCONHECIDO
                and any(a.get(p) not in (cor, DESCONHECIDO) for a in self.anteriores)}

    def _candidatas(self, img, agora_px):
        moveis = self._moveis(agora_px)
        mov, tot = agrupar(moveis, img.size), agrupar(agora_px, img.size)
        out = []
        for (cx, cy) in mov:
            m, t = {}, {}
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for origem, soma in ((mov, m), (tot, t)):
                        for cor, n in origem.get((cx + dx, cy + dy), {}).items():
                            soma[cor] = soma.get(cor, 0) + n
            presentes = [c for c, n in t.items() if n >= self.minimo]
            if len(presentes) < 2 or sum(m.values()) < self.minimo:
                continue
            a_mexer = sorted(m.values(), reverse=True)
            dois = len(a_mexer) > 1 and a_mexer[1] >= self.minimo
            w, h = img.size
            perto = [p for p in moveis if abs(p[0] * GRELHA // w - cx) <= 1 and abs(p[1] * GRELHA // h - cy) <= 1]
            ponto = (sum(p[0] for p in perto) / len(perto) / w, sum(p[1] for p in perto) / len(perto) / h)
            out.append((a_mexer[0] + (3 * a_mexer[1] if dois else 0), dois, ponto))
        return sorted(out, reverse=True)

    def ver(self, img, agora, px=None):
        """Ponto (0..1) para onde apontar a camara, ou None se nao ha accao."""
        px = pixeis(img, self.cores) if px is None else px
        zonas = self._candidatas(img, px) if self.anteriores else []
        self.anteriores = (self.anteriores + [px])[-self.memoria:]
        self.castigo = [(p, t) for p, t in self.castigo if t > agora]
        if self.actual:
            aqui = [z for z in zonas if _perto(z[2], self.actual)]
            limite = self.max_combate if any(z[1] for z in aqui) else self.max_calmo
            if agora - self.desde >= limite:
                self.castigo.append((self.actual, agora + self.descanso))
                self.actual = None
        livres = [z for z in zonas if not any(_perto(z[2], p) for p, _ in self.castigo)]
        if not livres:
            if self.actual and agora - self.visto <= self.carencia:
                return self.actual
            self.actual = None
            return None
        melhor = livres[0]
        if self.actual:  # so troca de zona se a outra for claramente melhor
            aqui = [z for z in livres if _perto(z[2], self.actual)]
            if aqui:
                self.visto = agora
            if aqui and melhor[0] < 1.5 * aqui[0][0]:
                return aqui[0][2]
        self.actual, self.desde, self.visto = melhor[2], agora, agora
        return melhor[2]


def ler(img, cores=None):
    """({(x, y): cor}, {(x, y) brancos}) sem margens nem palpites, para comparar imagens da mesma rajada."""
    usadas = cores or set(TONS)
    w, h = img.size
    dados = img.convert("RGB").tobytes()
    vivas, brancos = {}, set()
    for y in range(h):
        meio = int(w * (0.48 - abs(y / h - 0.5)))  # largura do losango nesta linha
        for x in range(max(0, w // 2 - meio), min(w, w // 2 + meio)):
            k = 3 * (y * w + x)
            r, g, b = dados[k], dados[k + 1], dados[k + 2]
            menor, maior = min(r, g, b), max(r, g, b)
            if menor > 185 and maior - menor < 45:
                brancos.add((x, y))
            elif maior - menor > 60 or 7 in usadas:
                n = cor_de(r, g, b)
                if n in usadas:
                    vivas[x, y] = n
    return vivas, brancos


def piscos(leituras):
    """Pontos do minimapa que piscam em branco (unidades sob ataque), como [(x, y, pixeis)].

    Conta o que e branco numa imagem e cor de jogador noutra. Reliquias, obras e a moldura
    da camara ficam brancas em todas as imagens da rajada e por isso nao contam.
    """
    acesos = set()
    for i, (_, brancos) in enumerate(leituras):
        for x, y in brancos:
            if (x, y) in acesos:
                continue
            for j, (vivas, outros) in enumerate(leituras):
                if j != i and (x, y) not in outros and any(
                        (x + dx, y + dy) in vivas for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    acesos.add((x, y))
                    break
    return [(*_meio(m), len(m)) for m in manchas(acesos) if len(m) >= 3]  # um ou dois pixeis soltos podem ser ruido


def manchas(pontos):
    """Junta os pontos que se tocam: uma lista de pontos por mancha."""
    pontos, out = set(pontos), []
    while pontos:
        fila, grupo = [pontos.pop()], []
        while fila:
            x, y = fila.pop()
            grupo.append((x, y))
            for v in [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]:
                if v in pontos:
                    pontos.remove(v)
                    fila.append(v)
        out.append(grupo)
    return out


def _meio(pontos):
    return sum(p[0] for p in pontos) / len(pontos), sum(p[1] for p in pontos) / len(pontos)


class Reliquias:
    """As reliquias sao quadradinhos sempre brancos. Uma unidade que lhes passe por cima parece um ataque a piscar."""

    LEITURAS, TAMANHO, PERTO = 10, 9, 2.5  # leituras seguidas para se dar por ela; pixeis dela; a que distancia se confunde

    def __init__(self):
        self.brancos = {}  # {(x, y): em quantas leituras esteve sempre branco}

    def ver(self, leituras):
        sempre = set.intersection(*(brancos for _, brancos in leituras))
        # Esquece devagar: uma unidade parada em cima dela tapa-a durante algum tempo
        self.brancos = {p: n - (p not in sempre) for p, n in self.brancos.items() if n > 1 or p in sempre}
        for p in sempre:
            n = self.brancos.get(p, 0) + 1
            self.brancos[p] = 3 * n if n == self.LEITURAS else min(n, 60)

    def sem_elas(self, piscos_):
        """Os piscos que nao sao de reliquias. Um maior do que ela e um ataque a serio ali ao lado."""
        sitios = [_meio(m) for m in manchas(p for p, n in self.brancos.items() if n >= self.LEITURAS)
                  if 3 <= len(m) <= self.TAMANHO and all(max(e) - min(e) <= 2 for e in zip(*m))]
        return [p for p in piscos_ if p[2] > self.TAMANHO or not any(
            abs(p[0] - x) <= self.PERTO and abs(p[1] - y) <= self.PERTO for x, y in sitios)]


class Ataques:
    """Escolhe entre os ataques que piscam no minimapa.

    Uma regiao com varios piscos e tropas que cheguem dos dois lados e uma batalha grande: a camara fica la ate deixar de o ser.
    Com piscos pequenos em sitios diferentes, comeca onde ha mais unidades e muda a cada `troca` segundos.
    """

    PIXEIS = 3      # quantos ocupa uma unidade, em media: num exercito tapam-se umas as outras
    MEIA_VIDA = 1.5
    EDIFICIO = 40   # segundos: o que esta parado ha mais tempo do que isto nao conta como unidade

    def __init__(self, troca=15, piscos_batalha=3, tolerancia=6, tropas_batalha=0, tropas_de_cada_lado=0):
        self.troca, self.piscos_batalha, self.tolerancia = troca, piscos_batalha, tolerancia
        self.tropas_batalha, self.tropas_de_cada_lado = tropas_batalha, tropas_de_cada_lado
        self.desde_quando = {}  # {(x, y): [cor, quando apareceu, quando se viu]}
        self.acesa = False      # a regiao onde a camara esta tem piscos de batalha, com ou sem tropas
        self.lutam = 0, 0       # nessa regiao: tropas do jogador que tem menos, e dos dois juntos (estimativa)
        self.em_batalha = None  # onde esta a batalha grande que se segue
        self.vistos = []      # [(hora, [(x, y, pixeis)])] em fraccoes do minimapa
        self.anteriores = []  # cores das ultimas leituras, para saber o que se mexe
        self.actual, self.desde, self.visitas = None, 0, []
        self.novos, self.regioes = [], []  # ultima leitura, para o registo
        self.reliquias, self.brancos = Reliquias(), set()  # `brancos`: os da ultima leitura
        self.juntos = 0  # quantos piscos teve ao mesmo tempo a regiao com mais

    def _unidades(self, leituras, tamanho, agora):
        """[(x, y, cor)] do que apareceu ha pouco: unidades e nao edificios. Um pisco branco nao apaga o que la estava."""
        vivas, brancos = dict(leituras[0][0]), leituras[0][1]
        for outras, _ in leituras[1:]:
            vivas.update((p, c) for p, c in outras.items() if p in brancos and p not in vivas)
        primeira, velhos = not self.desde_quando, self.desde_quando
        novos = {p: e for p, e in velhos.items() if agora - e[2] <= self.tolerancia}
        for p in self.brancos & velhos.keys():
            novos[p] = [*velhos[p][:2], agora]
        for p, cor in vivas.items():
            e = novos.get(p)
            novos[p] = [cor, e[1] if e and e[0] == cor else -self.EDIFICIO if primeira else agora, agora]
        self.desde_quando = novos
        return [(x / tamanho[0], y / tamanho[1], c) for (x, y), c in vivas.items() if agora - novos[x, y][1] < self.EDIFICIO]

    def _tropas(self, unidades, meio, tropas):
        """Estimativa das tropas dos dois jogadores a volta de `meio`: [as do que tem menos, as do que tem mais].

        No minimapa um aldeao e igual a um soldado: por isso ninguem tem na zona mais tropas do que tem no jogo todo (`tropas`).
        """
        conta = {}
        for x, y, cor in unidades:
            if _perto((x, y), meio):
                conta[cor] = conta.get(cor, 0) + 1
        lados = sorted(min(n / self.PIXEIS, (tropas or {}).get(cor, n)) for cor, n in conta.items())[-2:]
        return [0] * (2 - len(lados)) + lados

    def _batalha(self, meio, menos, mais):
        """Ha tropas que cheguem? Uma batalha que ja se segue aguenta com dois tercos, para a camara nao andar a saltar."""
        parte = 2 / 3 if self.em_batalha and _perto(self.em_batalha, meio) else 1
        return menos >= parte * self.tropas_de_cada_lado and menos + mais >= parte * self.tropas_batalha

    def _regioes(self, tamanho, vivas, soltas=(), tropas=None):
        w, h = tamanho
        moveis = [(x / w, y / h) for (x, y), c in vivas.items() if any(a.get((x, y)) != c for a in self.anteriores)]
        livres = [(*p, quando) for quando, lista in self.vistos for p in lista]
        out, self.juntos = [], 0
        while livres:
            # o ponto com mais piscos a volta e o centro da regiao
            centro_ = max(livres, key=lambda p: sum(1 for q in livres if _perto(p, q)))
            grupo = [p for p in livres if _perto(centro_, p)]
            livres = [p for p in livres if p not in grupo]
            # A luta desloca-se: um pisco vale metade a cada segundo e meio, para a camara ficar onde ela esta agora.
            pesos = [p[2] * .5 ** ((self.vistos[-1][0] - p[3]) / self.MEIA_VIDA) for p in grupo]
            meio = tuple(sum(p[k] * peso for p, peso in zip(grupo, pesos)) / sum(pesos) for k in (0, 1))
            juntos = max(sum(1 for p in lista if _perto(centro_, p)) for _, lista in self.vistos)
            self.juntos = max(self.juntos, juntos)
            unidades = sum(1 for m in moveis if _perto(m, meio)) + sum(p[2] for p in grupo) / len(self.vistos)
            menos, mais = self._tropas(soltas, meio, tropas)
            acesa = juntos >= self.piscos_batalha
            out.append((acesa and self._batalha(meio, menos, mais), unidades, meio, round(menos + mais), acesa, round(menos)))
        return sorted(out, reverse=True)

    def ver(self, leituras, tamanho, agora, tropas=None):
        """(ponto, batalha) para onde apontar a camara, ou None se nada pisca. `tropas`: {cor: quantas tem no jogo todo}, se se souber."""
        decisao = self._ver(leituras, tamanho, agora, tropas)
        self.em_batalha = decisao[0] if decisao and decisao[1] else None
        aqui = next((r for r in self.regioes if decisao and _perto(r[2], decisao[0])), None)
        self.acesa, self.lutam = (aqui[4], (aqui[5], aqui[3])) if aqui else (False, (0, 0))
        return decisao

    def _ver(self, leituras, tamanho, agora, tropas):
        w, h = tamanho
        self.reliquias.ver(leituras)
        self.brancos = set().union(*(brancos for _, brancos in leituras))
        novos = self.novos = [(x / w, y / h, n) for x, y, n in self.reliquias.sem_elas(piscos(leituras))]
        self.vistos = [(t, p) for t, p in self.vistos if agora - t <= self.tolerancia] + ([(agora, novos)] if novos else [])
        vivas, soltas = leituras[0][0], self._unidades(leituras, tamanho, agora)
        regioes = self.regioes = self._regioes(tamanho, vivas, soltas, tropas) if self.vistos else []
        self.anteriores = (self.anteriores + [vivas])[-5:]
        if not regioes:
            self.actual, self.juntos = None, 0
            return None
        aqui = next((r for r in regioes if self.actual and _perto(r[2], self.actual)), None)
        if aqui is None:
            return self._ir(regioes[0], agora)
        outras = [r for r in regioes if r is not aqui]
        if aqui[0] or not outras:
            self.actual = aqui[2]
            return aqui[2], aqui[0]
        if outras[0][0]:
            return self._ir(outras[0], agora)  # comecou uma batalha grande noutro sitio
        if agora - self.desde >= self.troca:
            return self._ir(min(outras, key=lambda r: (self._ultima_visita(r[2]), -r[1])), agora)
        self.actual = aqui[2]
        return aqui[2], aqui[0]

    def _ultima_visita(self, ponto):
        return max((t for t, p in self.visitas if _perto(p, ponto)), default=-1)

    def _ir(self, regiao, agora):
        if self.actual:
            self.visitas = (self.visitas + [(agora, self.actual)])[-10:]
        self.actual, self.desde = regiao[2], agora
        return regiao[2], regiao[0]


class Cores:
    """Descobre as cores dos jogadores pelo que se mexe, quando ninguem as diz.

    O terreno tambem tem cores de jogador (ouro, arvores, agua), mas esta parado. O laranja e o cinzento
    aparecem sempre um pouco, na beira do vermelho e na pedra: so contam quando ha muito.
    """

    def __init__(self, intervalo=8):
        self.intervalo = intervalo
        self.leituras, self.anterior, self.quando = 0, None, 0
        self.mexido, self.total = {}, {}

    def ver(self, px, agora):
        """Junta uma leitura de `pixeis` feita com todas as cores. Compara leituras afastadas, para dar tempo as unidades."""
        if self.anterior is not None and agora - self.quando < self.intervalo:
            return
        for p, c in px.items():
            if c != DESCONHECIDO:
                self.total[c] = self.total.get(c, 0) + 1
                if self.anterior is not None and self.anterior.get(p) not in (c, DESCONHECIDO):
                    self.mexido[c] = self.mexido.get(c, 0) + 1
        self.leituras += 1
        self.anterior, self.quando = px, agora

    def actuais(self):
        """As cores que parecem ser de jogadores: as duas que mais se mexem e as que chegam perto da segunda."""
        fonte = self.mexido if self.leituras > 2 else self.total
        pesos = {c: n for c, n in fonte.items() if c not in (7, 8) or self.total[c] > 150 * self.leituras}
        ordem = sorted(pesos.values(), reverse=True)
        return {c for c, n in pesos.items() if n >= .6 * ordem[:2][-1]} if ordem else set()


class Economia:
    """Percorre as bases de um jogador, parando `paragem` segundos em cada uma."""

    def __init__(self, paragem=18):
        self.paragem, self.ponto, self.ate, self.vistos = paragem, None, 0, []

    def ver(self, cels, cor, agora):
        if self.ponto and agora < self.ate:
            return self.ponto
        zonas = (bases(cels, cor) if cor else []) or bases(cels, None)
        if not zonas:
            return None
        novas = [z for z in zonas if not any(_perto(z, v) for v in self.vistos)]
        if not novas:
            self.vistos, novas = self.vistos[-1:], zonas
        self.ponto, self.ate = novas[0], agora + self.paragem
        self.vistos.append(self.ponto)
        return self.ponto


def moldura(img):
    """O centro do rectangulo branco que mostra o que a camara ve, em fraccoes do minimapa, ou None se nao se ve inteiro."""
    img = img.convert("RGB")
    w, h = img.size
    px, riscas = img.load(), []
    branco = lambda p: min(p) > 150 and max(p) - min(p) < 45
    for y in range(h):
        x = 0
        while x < w:
            if branco(px[x, y]):
                inicio = fim = x
                while x < w and x - fim < 3:
                    fim = x if branco(px[x, y]) else fim
                    x += 1
                if fim - inicio > .12 * w:
                    riscas.append((y, inicio, fim))
            x += 1
    if len(riscas) < 2:
        return None
    (y0, a0, b0), (y1, a1, b1) = riscas[0], riscas[-1]
    if y1 - y0 < .1 * h or abs(a0 - a1) > 5 or abs(b0 - b1) > 5:
        return None  # um lado esta fora do mapa ou tapado
    return (a0 + b0 + 1) / 2 / w, (y0 + y1 + 1) / 2 / h


def _perto(a, b, raio=0.13):
    return abs(a[0] - b[0]) < raio and abs(a[1] - b[1]) < raio


def bases(cels, cor, quantas=4):
    """As zonas com mais unidades/edificios de uma cor (ou de todas se cor=None)."""
    pesos = [((v.get(cor, 0) if cor else sum(v.values())), k) for k, v in cels.items()]
    maior = max((p for p, _ in pesos), default=0)
    pesos = sorted((p for p in pesos if p[0] > 0.3 * maior), reverse=True)  # um batedor sozinho nao e uma base
    escolhidas = []
    for _, k in pesos:
        if all(abs(k[0] - e[0]) + abs(k[1] - e[1]) > 2 for e in escolhidas):
            escolhidas.append(k)
        if len(escolhidas) == quantas:
            break
    return [centro(k) for k in escolhidas]
