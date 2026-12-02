#!/usr/bin/env python3
"""
A REGRA DOS 200 DIAS, num lugar só.

Este módulo é a ÚNICA fonte da decisão das estratégias H2/H3: tanto o simulador
(longo_prazo.py) quanto o bot ao vivo (tendencia_viva.py) chamam as funções daqui. Se a regra
mudar, muda nos dois ao mesmo tempo — é isso que o teste de equivalência confere.

A regra: o "bolso" de uma moeda fica 100% comprado quando o FECHAMENTO DIÁRIO JÁ FECHADO está
acima da média simples de N dias calculada até esse mesmo fechamento; fica 100% em USDT quando
está abaixo. Sem N dias de histórico não há decisão (None) e nada é mexido.

Nenhuma função daqui olha o futuro: a média é uma janela que só anda pra trás, e quem chama é
que precisa entregar apenas velas de dias JÁ FECHADOS.
"""


def media_longa(close, n=200):
    """Média simples de n dias, dia a dia. O valor do dia D usa os fechamentos de D-n+1 até D."""
    return close.rolling(n).mean()


def comprado(fechamento, media):
    """A DECISÃO. True = bolso comprado na moeda, False = bolso em USDT,
    None = não dá pra decidir (sem média ainda), e aí não se mexe em nada."""
    if fechamento is None or media is None:
        return None
    if fechamento != fechamento or media != media:        # NaN
        return None
    return bool(fechamento > media)


def decidir(diario, n=200):
    """Decisão a partir de um quadro de velas DIÁRIAS JÁ FECHADAS (colunas open/high/low/close).
    Usa só a última linha. Devolve (comprado, data, fechamento, media) — media pode ser None.

    Quem chama tem que ter tirado a vela do dia de hoje, que ainda está aberta.
    """
    if diario is None or not len(diario):
        return None, None, None, None
    m = media_longa(diario["close"], n)
    fech, med = float(diario["close"].iloc[-1]), float(m.iloc[-1])
    med = None if med != med else med
    return comprado(fech, med), diario.index[-1], fech, med
