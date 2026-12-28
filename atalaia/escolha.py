"""Regras de escolha: 1v1 ranked; primeiro com um jogador offline; Portugal, Brasil, maior Elo.

Os jogos do cla (ver cla.py) sao escolhidos a parte e seguem o membro do cla.
"""


def _ordem(jogador, paises):
    p = paises.index(jogador["pais"]) if jogador["pais"] in paises else len(paises)
    return (not jogador.get("cla"), p, -jogador["elo"])


def em_stream(jogo):
    """Os dois jogadores estao em stream."""
    return all(j["stream"] for j in jogo["jogadores"])


def jogador_a_seguir(jogo, paises):
    """O membro do cla; senao o melhor jogador que nao esta em stream; se estao os dois, o melhor deles."""
    servem = jogo["jogadores"] if em_stream(jogo) else [j for j in jogo["jogadores"] if not j["stream"]]
    return min(servem, key=lambda j: _ordem(j, paises))


def ordenar(jogos, paises):
    """So os 1v1 ranked, do melhor para o pior. Os que tem os dois jogadores em stream ficam no fim."""
    return sorted((j for j in jogos if j["ranked_1v1"]),
                  key=lambda j: (em_stream(j), _ordem(jogador_a_seguir(j, paises), paises)))


def grupo(jogo, paises):
    """Prioridade do jogo sem contar com o Elo: menor e melhor."""
    return (em_stream(jogo), _ordem(jogador_a_seguir(jogo, paises), paises)[:2])
