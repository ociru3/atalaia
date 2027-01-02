"""Nome da live, sempre o mesmo, e a citacao de Sun Tzu do dia, para a descricao. Lista fixa, sem gastar creditos.

Traduzidas da versao inglesa de Lionel Giles (1910, dominio publico);
entre parenteses, o capitulo e o paragrafo.
"""
import datetime

MAXIMO = 100  # letras que o YouTube aceita num titulo
CITACOES = [
    "Toda a guerra se baseia no engano.",  # I.18
    "Ataca onde ele não está preparado, surge onde não és esperado.",  # I.24
    "Que o teu grande objectivo seja a vitória, não campanhas longas.",  # II.19
    "Nenhum país beneficiou alguma vez de uma guerra prolongada.",  # II.6
    "A suprema excelência é quebrar a resistência do inimigo sem lutar.",  # III.2
    "Vencerá quem sabe quando lutar e quando não lutar.",  # III.17
    "A oportunidade de derrotar o inimigo é dada pelo próprio inimigo.",  # IV.2
    "A desordem simulada exige disciplina perfeita.",  # V.17
    "A água molda o seu curso segundo o terreno por onde corre.",  # VI.31
    "Na guerra não há condições constantes.",  # VI.32
    "Que os teus planos sejam escuros e impenetráveis como a noite.",  # VII.19
    "A rapidez é a essência da guerra.",  # XI.19
]


def citacao(dia=None):
    """Uma citacao por dia, sem repetir ate acabar a lista."""
    dia = dia or datetime.date.today()
    return f"“{CITACOES[dia.toordinal() % len(CITACOES)]}” Sun Tzu | {dia:%d/%m/%Y}"


def preparar(cfg):
    """Devolve o nome da live e poe a citacao na descricao. Sem `nome_da_live`, a citacao e que da o nome."""
    frase, nome = citacao(), " ".join(cfg["nome_da_live"].split())[:MAXIMO]
    if nome:
        cfg["restream"]["descricao_base"] += "\n\n" + frase
    return nome or frase
