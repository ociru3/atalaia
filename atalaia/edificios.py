"""Percebe, no minimapa, que um edificio foi destruido.

Um edificio e uma mancha da cor do dono que nunca muda. Quando o atacam, o CaptureAge pisca-a inteira em branco;
quando cai, fica o terreno a vista. As tropas paradas tambem fazem manchas, mas nunca piscam todas ao mesmo tempo.
"""
import minimapa

PARADO, FALTAS = 20, 3   # leituras seguidas com a mesma cor para ser edificio, e sem ela para ter caido
MINIMO = 12              # pixeis; as casas e as paredes sao mais pequenas
BRANCO_HA = 16           # segundos reais


class Edificios:
    """Um por partida."""

    def __init__(self):
        self.vistos = {}   # {(x, y): [cor, leituras com ela, leituras seguidas sem ela]}
        self.brancos = {}  # {(x, y): quando esteve branco pela ultima vez}

    def ver(self, px, brancos, agora):
        """`px`: de `minimapa.pixeis`; `brancos`: os pontos brancos em alguma imagem desta leitura. True se caiu algum."""
        self.brancos = {p: t for p, t in self.brancos.items() if agora - t <= BRANCO_HA}
        self.brancos.update(dict.fromkeys(brancos, agora))
        for p, cor in px.items():
            visto = self.vistos.setdefault(p, [cor, 0, 0]) if cor != minimapa.DESCONHECIDO else None
            if visto and visto[0] == cor:
                visto[1], visto[2] = visto[1] + 1, 0
        cairam = set()
        for p, visto in list(self.vistos.items()):
            if px.get(p) in (visto[0], minimapa.DESCONHECIDO):
                continue
            visto[2] += 1
            if visto[2] >= (FALTAS if visto[1] >= PARADO else 2):
                del self.vistos[p]
                if visto[1] >= PARADO:
                    cairam.add(p)
        return any(self._destruido(m, px) for m in minimapa.manchas(cairam))

    def _destruido(self, mancha, px):
        largura, altura = (max(e) - min(e) + 1 for e in zip(*mancha))
        return (len(mancha) >= MINIMO and min(largura, altura) >= 3 and sum(p not in px for p in mancha) >= .9 * len(mancha)
                and sum(p in self.brancos for p in mancha) >= .9 * len(mancha))
