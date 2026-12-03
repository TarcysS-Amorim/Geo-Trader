#!/usr/bin/env python3
"""
FATOS DO PREÇO — o que a IA pode receber, e nada além disso.

Módulo PURO (não importa nada, nem o config) justamente pra poder ser usado dos dois lados da
conversa sem ninguém importar ninguém em círculo:

  o BOT (consulta_ia.py) monta a pergunta com estes campos;
  o CÉREBRO (agente/cerebro.py) só aceita estes campos.

A lista é curta de propósito. A média de 200 dias, a distância até ela e a DECISÃO DA REGRA
ficam de fora: quem recebe a resposta junto com a pergunta não dá uma segunda opinião, repete a
primeira — e aí o placar do modo sombra não mediria nada.
"""

JANELAS_VARIACAO = (7, 30)

# Os campos da pergunta. "simbolo" é só a identificação; os outros são os fatos.
CAMPOS_DA_OPINIAO = ("simbolo", "preco", "variacao_7d_pct", "variacao_30d_pct", "volume_dia")

# E o que NUNCA pode atravessar. Os dois lados cobram esta lista, e um teste cobra os dois lados.
FORA_DA_OPINIAO = ("media200", "distancia_pct", "falta_usdt", "decisao_hoje", "decisao_regra",
                   "estado", "vela", "alvo", "valor", "patrimonio", "aportado", "retorno_pct",
                   "media_dias", "comprar_e_segurar", "maior_queda_pct", "ultima_rodada",
                   "ordens_ate_agora", "dias_rodando", "nivel", "nivel_ia")


def variacoes(diario):
    """Variação percentual de 7 e de 30 dias e o volume da última vela diária JÁ FECHADA.

    `diario` é o quadro de velas já fechadas (o mesmo que a regra usa). Janela sem histórico
    suficiente é OMITIDA — nada de preencher com chute.
    """
    saida = {}
    if diario is None or not len(diario):
        return saida
    fechamentos = diario["close"]
    if len(fechamentos) < 2:
        return saida
    ultimo = float(fechamentos.iloc[-1])
    for dias in JANELAS_VARIACAO:
        if len(fechamentos) > dias:
            antes = float(fechamentos.iloc[-1 - dias])
            if antes:
                saida[f"variacao_{dias}d_pct"] = round((ultimo / antes - 1) * 100, 2)
    if "vol" in diario:
        saida["volume_dia"] = round(float(diario["vol"].iloc[-1]), 2)
    return saida


def da_moeda(simbolo, diario, preco=None):
    """A pergunta inteira sobre uma moeda: símbolo, preço e os fatos do quadro diário.

    `preco` é o preço que quem pergunta tem na mão; sem ele, vale o último fechamento diário —
    o MESMO número que a regra usou pra decidir.
    """
    fatos = {"simbolo": simbolo}
    if preco is None and diario is not None and len(diario):
        preco = float(diario["close"].iloc[-1])
    if preco is not None:
        fatos["preco"] = round(float(preco), 8)
    fatos.update(variacoes(diario))
    return fatos
