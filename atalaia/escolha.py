"""Regras de escolha: 1v1 ranked com um jogador offline; Portugal, Brasil, maior Elo."""


def _ordem(jogador, paises):
    p = paises.index(jogador["pais"]) if jogador["pais"] in paises else len(paises)
    return (p, -jogador["elo"])


def jogador_a_seguir(jogo, paises):
    """O melhor jogador que nao esta a fazer stream, ou None se estao os dois."""
    offline = [j for j in jogo["jogadores"] if not j["stream"]]
    return min(offline, key=lambda j: _ordem(j, paises)) if offline else None


def ordenar(jogos, paises):
    """So os jogos que servem, do melhor para o pior. O adversario pode estar em stream."""
    servem = [j for j in jogos if j["ranked_1v1"] and jogador_a_seguir(j, paises)]
    return sorted(servem, key=lambda j: _ordem(jogador_a_seguir(j, paises), paises))


def pais(jogo, paises):
    """Lugar do pais do jogador a seguir na lista de prioridades; os outros paises ficam todos em ultimo."""
    return _ordem(jogador_a_seguir(jogo, paises), paises)[0]
