import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

from PIL import Image, ImageDraw

import minimapa as m

AZUL, VERMELHO = (0, 0, 255), (255, 0, 0)


def mapa(*formas):
    img = Image.new("RGB", (307, 151), (40, 90, 40))
    d = ImageDraw.Draw(img)
    for x, y, lado, cor in formas:
        d.rectangle([x, y, x + lado, y + lado], fill=cor)
    return img


def correr(quadro, passos=60, **kw):
    t = m.Tensao(**kw)
    return [t.ver(quadro(i), i * 6) for i in range(passos)]


torre_e_casa = [(100, 70, 6, AZUL), (109, 70, 6, VERMELHO)]
em_combate = lambda p: p and abs(p[0] - 0.65) < 0.1


# 1. dois edificios parados: nunca ha accao
assert not any(correr(lambda i: mapa(*torre_e_casa)))


# 2. a moldura branca da camara a passar por cima deles tambem nao conta
def moldura(i):
    img = mapa(*torre_e_casa)
    ImageDraw.Draw(img).rectangle([80 + 7 * (i % 4), 60, 112 + 7 * (i % 4), 90], outline=(230, 230, 230), width=2)
    return img


assert not any(correr(moldura))


# 3. com edificios parados e um combate noutro lado, vai ao combate e fica la
def combate(i):
    return mapa(*torre_e_casa, (190 + i * 5 % 9, 75, 5, AZUL), (201 - i * 4 % 9, 80, 5, VERMELHO))


r = correr(combate, 12)
assert r[0] is None and all(em_combate(p) for p in r[2:]), r


# 4. um lado a trabalhar junto a uma torre inimiga: sai depressa e so volta apos o descanso
def aldeoes(i):
    return mapa((100, 70, 6, VERMELHO), (112 + i * 5 % 9, 70, 4, AZUL))


r = [bool(p) for p in correr(aldeoes)]
seguidos = max(len(s) for s in "".join("x" if p else " " for p in r).split())
assert seguidos * 6 <= 30, seguidos
assert sum(r) * 6 < 0.35 * 360, sum(r)

# 5. bases de um jogador
assert m.bases(m.celulas(mapa((60, 70, 20, AZUL), (220, 70, 20, VERMELHO))), 1)[0][0] < 0.35

# 6. economia: fica em cada base e percorre todas antes de repetir
tres = m.celulas(mapa((60, 70, 12, AZUL), (130, 50, 10, AZUL), (130, 100, 8, AZUL), (230, 70, 20, VERMELHO)))
e = m.Economia(18)
pontos = [e.ver(tres, 1, i * 6) for i in range(18)]
assert pontos[0] == pontos[1] == pontos[2] != pontos[3]
assert len(set(pontos[:9])) == 3 and all(p[0] < 0.6 for p in pontos), pontos

# 7. fim do jogo: so a moldura a mexer nao e movimento; uma unidade a andar e
a, b = m.pixeis(moldura(0)), m.pixeis(moldura(1))
assert m.mudancas(a, b) <= 2, m.mudancas(a, b)
assert m.mudancas(m.pixeis(combate(0)), m.pixeis(combate(1))) > 2

# 8. reconhece que o CaptureAge ja mostra outro jogo
assert m.outro_jogo(m.pixeis(mapa((60, 70, 12, AZUL))), m.pixeis(mapa((200, 70, 12, AZUL))))
assert not m.outro_jogo(m.pixeis(mapa((60, 70, 12, AZUL))), m.pixeis(mapa((60, 70, 12, AZUL), (100, 70, 6, AZUL))))

# 9. com os valores do config.exemplo.json, um combate novo e apanhado em 4 s e os edificios parados continuam ignorados
import json
c = json.loads((Path(__file__).resolve().parent.parent / "config.exemplo.json").read_text(encoding="utf-8"))
t = m.Tensao(**c["tensao"])
passo = c["intervalo_camara"]
r = [t.ver(mapa(*torre_e_casa) if i < 20 else combate(i), i * passo) for i in range(30)]
assert not any(r[:20]) and all(em_combate(p) for p in r[24:]), r

# 10. cores tiradas de imagens reais do CaptureAge, e terreno que nao pode contar
for cor, n in (((96, 210, 30), 3), ((216, 60, 30), 2), ((192, 56, 30), 2), ((28, 28, 220), 1), ((24, 50, 195), 1),
               ((205, 165, 110), None), ((30, 80, 25), None), ((90, 150, 70), None)):
    assert m.cor_de(*cor) == n, (cor, m.cor_de(*cor))
for agua in ((54, 87, 180), (56, 90, 162), (50, 80, 175)):
    assert m.cor_de(*agua) != 1, agua  # o mar nao e do jogador azul
# um batedor junto a base inimiga nao e uma base
b = m.bases(m.celulas(mapa((220, 70, 14, (96, 210, 30)), (100, 60, 14, VERMELHO), (118, 60, 3, (96, 210, 30)))), 3)
assert b and all(p[0] > 0.6 for p in b), b

# 11. ataques: so conta o que pisca (branco numa imagem, cor de jogador noutra)
BRANCO, VERDE = (255, 255, 255), (96, 210, 30)
FIXO = [(40, 75, 4, BRANCO), (60, 70, 8, AZUL), (71, 70, 3, BRANCO), (230, 70, 8, VERMELHO)]  # reliquia, base, obra, base


def rajada(onde, t=0):
    """Cinco imagens; cada ponto de `onde` pisca. As unidades mexem-se um pouco com `t`."""
    return [m.ler(mapa(*FIXO, *[(x + t % 3, y, 3, BRANCO if (i + k) % 2 else VERMELHO) for k, (x, y) in enumerate(onde)]), {1, 2})
            for i in range(5)]


def filmar(quadros, passo=2):
    a = m.Ataques()
    return [a.ver(rajada(q, i), (307, 151), i * passo) for i, q in enumerate(quadros)]


junto = lambda r, x: r and abs(r[0][0] * 307 - x) < 20
assert not m.piscos(rajada([])) and len(m.piscos(rajada([(100, 60), (120, 80)]))) == 2
assert not any(filmar([[]] * 5))
UM, OUTRO = [(100, 60)], [(200, 90)]
GRANDE = [(196, 80), (204, 86), (200, 94), (210, 78)]
r = filmar([UM] * 20)                       # um so ataque: fica la
assert all(junto(x, 100) and not x[1] for x in r)
r = filmar([UM + OUTRO] * 40)               # dois pequenos: alterna a cada ~15 s
lado = ["A" if junto(x, 100) else "B" for x in r]
trocas = [i for i in range(1, 40) if lado[i] != lado[i - 1]]
assert len(trocas) >= 4 and all(7 <= b - a <= 8 for a, b in zip(trocas, trocas[1:])), trocas
r = filmar([UM] * 3 + [UM + GRANDE] * 40 + [UM] * 6)   # batalha grande: vai logo e fica ate deixar de piscar
assert all(junto(x, 202) and x[1] for x in r[3:43]) and junto(r[-1], 100), r
r = filmar([GRANDE, [], [], GRANDE, [], [], [], [], []])   # aguenta uma pausa curta nos piscos
assert all(r[:6]) and r[-1] is None, r

# batalha grande: os piscos so bastam com tropas dos dois lados
def exercitos(vermelhos, azuis, t, casas=()):
    """Tres ataques a piscar, e unidades de um lado e do outro que se mexem com `t`."""
    q = [(180 + 5 * (i % 6) + 2 * t, 84 + 5 * (i // 6), 1, cor) for i, cor in enumerate([VERMELHO] * vermelhos + [AZUL] * azuis)]
    return [m.ler(mapa(*FIXO, *casas, *q, *[(192 + 9 * k, 100, 3, BRANCO if (i + k) % 2 else VERMELHO) for k in range(3)]), {1, 2})
            for i in range(5)]


def ha_batalha(cenas, tropas, **k):
    a = m.Ataques(tropas_batalha=15, tropas_de_cada_lado=3, **k)
    r = [a.ver(exercitos(*c), (307, 151), t * 2, tropas) for t, c in enumerate(cenas)]
    assert all(r) and all(x[4] for x in a.regioes[:1]) and a.acesa
    return [x[1] for x in r]


MUITAS = {1: 40, 2: 40}
assert all(ha_batalha([(12, 12, t) for t in range(8)], MUITAS)[2:])
assert not any(ha_batalha([(12, 12, t) for t in range(8)], {1: 2, 2: 40}))    # aldeoes atacados por dois batedores
assert not any(ha_batalha([(12, 12, t) for t in range(8)], {1: 7, 2: 7}))     # quase tudo aldeoes
assert not any(ha_batalha([(24, 0, t) for t in range(8)], MUITAS))            # so um lado
assert not any(ha_batalha([(3, 3, t) for t in range(8)], MUITAS))             # poucas unidades na zona
assert all(ha_batalha([(12, 12, t) for t in range(8)], None)[2:])             # sem os numeros do topo, vale o minimapa
CASAS = [(165 + 12 * i, 108, 8, AZUL) for i in range(5)]
assert not any(ha_batalha([(12, 0, t, CASAS) for t in range(8)], MUITAS))     # edificios nao sao tropas
a = m.Ataques(tropas_batalha=15, tropas_de_cada_lado=3)
r = [a.ver(exercitos(12, 12, t), (307, 151), t * 2, dict.fromkeys((1, 2), n))[1] for t, n in enumerate([9] * 5 + [6] * 5 + [4] * 3)]
assert r[4:10] == [True] * 6 and not any(r[10:]), r                           # 12 ja nao comecavam uma, mas aguentam a que se segue

assert a.lutam == (4, 8) and a.acesa, a.lutam
a.ver([m.ler(mapa(*FIXO), {1, 2})] * 5, (307, 151), 99)
assert a.lutam == (0, 0) and not a.acesa

# 12. reliquias: uma unidade a passar por cima de uma parece um ataque, mas elas estao sempre la
def com_reliquia(tapada=False, ataque=None):
    """Uma reliquia; `tapada`: um soldado passa-lhe por cima em duas das cinco imagens."""
    return [m.ler(mapa((60, 70, 8, AZUL), (40, 75, 2, VERMELHO if tapada and i > 2 else BRANCO),
                       *([(ataque, 75, 2, BRANCO if i % 2 else VERMELHO)] if ataque else [])), {1, 2}) for i in range(5)]


for antes, conta in ((0, True), (3, True), (12, False)):
    a = m.Ataques()
    for i in range(antes):
        a.ver(com_reliquia(), (307, 151), i * 2)
    for i in range(6):
        a.ver(com_reliquia(tapada=True), (307, 151), (antes + i) * 2)
        assert bool(a.novos) is conta, (antes, i, a.novos)
a.ver(com_reliquia(tapada=True, ataque=46), (307, 151), 60)  # um ataque mesmo ao lado continua a contar
assert len(a.novos) == 1 and abs(a.novos[0][0] * 307 - 47) < 2, a.novos
assert (41, 76) in a.brancos and (47, 76) in a.brancos
print("ok")
