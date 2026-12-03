#!/usr/bin/env python3
"""
MÉTRICAS — tudo calculado em Python, zero IA.

O modelo só pode falar de números que saíram daqui (é a `protecao.conferir_numeros` que cobra
isso). Então este arquivo é a fonte da verdade do relatório:

  patrimônio, aportado, retorno          do estado dos bolsos + preço de agora
  distância de cada moeda até a média    das mesmas funções que o `--status` usa
  maior queda desde o início             da série de patrimônio registrada no log do bot
  comparação com comprar e segurar       os MESMOS aportes, nas MESMAS datas, metade BTC
                                         e metade ETH, avaliados pelo preço de hoje

Se faltar dado pra alguma métrica (log curto demais, vela que a Binance não devolveu), a métrica
é OMITIDA e o motivo vai em "faltando" — nada de preencher com chute.

O arquivo de estado do bot é aberto SÓ PRA LEITURA. Este módulo nunca grava nele.
"""
import json
import os
import re
from datetime import datetime, timezone

from config import C, TENDENCIA
from agente.leitura import Leitura, decisao_hoje

LOG = "log_tendencia_{modo}.txt"
ESTADO = "estado_tendencia_{modo}.json"


# ----------------------------------------------------------------- estado e log (só leitura)
def ler_estado(modo, pasta="."):
    """O estado dos bolsos, aberto em modo texto de LEITURA. Nunca grava."""
    caminho = os.path.join(pasta, ESTADO.format(modo=modo))
    if not os.path.exists(caminho):
        return None
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def _campos(linha):
    saida = {}
    for pedaco in linha.strip().split(" | "):
        if "=" in pedaco:
            k, v = pedaco.split("=", 1)
            saida[k.strip()] = v.strip()
    return saida


def ler_log(modo, pasta="."):
    """As linhas do log do bot já quebradas em campos (lista vazia se não houver log)."""
    caminho = os.path.join(pasta, LOG.format(modo=modo))
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return [_campos(l) for l in f if l.startswith("data=")]


def _num(texto):
    if texto is None:
        return None
    t = str(texto).replace("%", "").replace("+", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


# ----------------------------------------------------------------- pedaços da conta
def serie_patrimonio(linhas):
    """(data, patrimônio) de cada rodada, lido das linhas decisao=resumo do log."""
    saida = []
    for c in linhas:
        if c.get("decisao") == "resumo" and _num(c.get("patrimonio")) is not None:
            saida.append((c["data"][:10], _num(c["patrimonio"])))
    return saida


def maior_queda(serie):
    """Maior recuo do patrimônio em relação ao próprio topo até ali, em %."""
    if len(serie) < 2:
        return None
    topo, pior = serie[0][1], 0.0
    for _data, v in serie:
        topo = max(topo, v)
        if topo > 0:
            pior = min(pior, v / topo - 1)
    return round(pior * 100, 2)


def aportes(linhas, estado, modo):
    """(data, valor) de cada entrada de dinheiro: o capital inicial + os aportes semanais."""
    lista = []
    inicio = (estado or {}).get("criado")
    if inicio:
        lista.append((inicio[:10], float(TENDENCIA["capital"][modo])))
    for c in linhas:
        if c.get("decisao") == "aporte" and c.get("feito") == "sim" and _num(c.get("valor")):
            lista.append((c["data"][:10], _num(c["valor"])))
    return lista


def comprar_e_segurar(lista_aportes, series, precos):
    """O mesmo dinheiro, nas mesmas datas, metade BTC e metade ETH, sem nunca vender.

    `series` é {simbolo: {data: fechamento}} e `precos` é {simbolo: preço de agora}.
    Devolve None se faltar o preço de algum dia de aporte — melhor não mostrar do que mentir.
    """
    if not lista_aportes:
        return None, "sem registro de aportes no log do bot"
    moedas = list(TENDENCIA["moedas"])
    unidades = {s: 0.0 for s in moedas}
    total = 0.0
    for data, valor in lista_aportes:
        for s in moedas:
            fatia = valor * TENDENCIA["moedas"][s]
            preco = series.get(s, {}).get(data)
            if preco is None:                       # vela daquele dia não veio: não dá pra simular
                return None, f"falta o fechamento de {s} em {data}"
            unidades[s] += fatia * (1 - C["taxa"]) / preco
        total += valor
    patrimonio = sum(unidades[s] * precos[s] for s in moedas)
    return {"patrimonio": round(patrimonio, 2),
            "retorno_pct": round((patrimonio / total - 1) * 100, 2) if total else None,
            "aportado": round(total, 2)}, None


# ----------------------------------------------------------------- o que a IA pode ver
# Variação e volume são FATOS do preço, sem nada da regra dentro. São eles (e só eles) que vão
# para o modelo quando a pergunta é "o que você faria?" — ver `para_opiniao`.
JANELAS_VARIACAO = (7, 30)


def variacoes(diario):
    """Variação percentual de 7 e de 30 dias e o volume da última vela diária JÁ FECHADA.

    Janela sem histórico suficiente é OMITIDA (nada de preencher com chute).
    """
    saida = {}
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


# O que o modelo recebe quando a pergunta é "o que você faria hoje?": preço, as duas variações,
# o volume e as manchetes. NADA da regra.
CAMPOS_DA_OPINIAO = ("simbolo", "preco", "variacao_7d_pct", "variacao_30d_pct", "volume_dia")

# E o que NUNCA pode entrar nesse recorte. Se a IA souber a média, a distância até ela ou o que a
# regra decidiu, ela deixa de ser uma segunda opinião e vira um espelho da regra — e o placar do
# modo sombra não valeria nada. Um teste cobra esta lista.
FORA_DA_OPINIAO = ("media200", "distancia_pct", "falta_usdt", "decisao_hoje", "estado", "vela",
                   "valor", "patrimonio", "aportado", "retorno_pct", "media_dias",
                   "comprar_e_segurar", "maior_queda_pct", "ultima_rodada", "ordens_ate_agora",
                   "dias_rodando")


def para_opiniao(m):
    """O recorte das métricas que a IA pode ver para opinar. Montado por ADIÇÃO (só os campos de
    `CAMPOS_DA_OPINIAO` entram), nunca por remoção: campo novo em `calcular` não vaza sozinho."""
    return {"data": m.get("data"),
            "moeda_base": m.get("moeda_base"),
            "moedas": [{k: moeda[k] for k in CAMPOS_DA_OPINIAO if moeda.get(k) is not None}
                       for moeda in m.get("moedas", [])]}


# ----------------------------------------------------------------- a conta inteira
def calcular(modo="papel", pasta=".", leitura=None):
    """Devolve o dicionário de métricas (e a lista do que faltou calcular)."""
    faltando = []
    estado = ler_estado(modo, pasta)
    if estado is None:
        return {"erro": f"não achei o {ESTADO.format(modo=modo)}; o bot ainda não rodou"}, \
               ["tudo: sem arquivo de estado"]
    linhas = ler_log(modo, pasta)
    if not linhas:
        faltando.append("maior queda e comparação com comprar-e-segurar: sem log do bot")

    leitura = leitura or Leitura()
    n = TENDENCIA["media"]
    moedas, precos, series = [], {}, {}
    for simbolo in TENDENCIA["moedas"]:
        bolso = (estado.get("bolsos") or {}).get(simbolo, {})
        try:
            diario = leitura.velas_fechadas(simbolo, n + 400)
            d = decisao_hoje(diario)
            preco = leitura.preco(simbolo)
        except Exception as exc:
            faltando.append(f"{simbolo}: não consegui preço/média ({type(exc).__name__})")
            continue
        precos[simbolo] = preco
        series[simbolo] = {str(i.date()): float(v) for i, v in diario["close"].items()}
        media = d["media"]
        item = {"simbolo": simbolo,
                "preco": round(preco, 2),
                "estado": "comprado" if bolso.get("unidades", 0) > 0 else "USDT",
                "valor": round(bolso.get("caixa", 0.0) + bolso.get("unidades", 0.0) * preco, 2),
                "decisao_hoje": d["alvo"],
                "vela": d["vela"],
                **variacoes(diario)}
        if media:
            item["media200"] = round(media, 2)
            item["distancia_pct"] = round((d["fechamento"] / media - 1) * 100, 2)
            item["falta_usdt"] = round(media - d["fechamento"], 2)
        else:
            faltando.append(f"{simbolo}: sem média de {n} dias (histórico curto)")
        moedas.append(item)

    patrimonio = sum(m["valor"] for m in moedas) if moedas else None
    aportado = float(estado.get("aportado") or 0)
    m = {"data": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
         "modo": modo,
         "moeda_base": C["moeda_base"],
         "media_dias": n,
         "moedas": moedas}
    if patrimonio is not None and len(moedas) == len(TENDENCIA["moedas"]):
        m["patrimonio"] = round(patrimonio, 2)
        m["aportado"] = round(aportado, 2)
        if aportado:
            m["retorno_pct"] = round((patrimonio / aportado - 1) * 100, 2)
    else:
        faltando.append("patrimônio e retorno: faltou o preço de alguma moeda")

    serie = serie_patrimonio(linhas)
    m["dias_rodando"] = len({d for d, _ in serie}) or None
    if m["dias_rodando"] is None:
        m.pop("dias_rodando")
    queda = maior_queda(serie)
    if queda is None:
        faltando.append("maior queda: menos de duas rodadas registradas no log")
    else:
        m["maior_queda_pct"] = queda

    if len(precos) == len(TENDENCIA["moedas"]):
        bh, motivo = comprar_e_segurar(aportes(linhas, estado, modo), series, precos)
        if bh is None:
            faltando.append(f"comparação com comprar-e-segurar: {motivo}")
        else:
            bh["diferenca_pp"] = (round(m["retorno_pct"] - bh["retorno_pct"], 2)
                                  if m.get("retorno_pct") is not None and bh["retorno_pct"] is not None
                                  else None)
            m["comprar_e_segurar"] = bh

    ultima = [c for c in linhas if c.get("decisao") == "resumo"]
    if ultima:
        c = ultima[-1]
        m["ultima_rodada"] = {"data": c["data"][:10], "ordens": int(_num(c.get("ordens")) or 0),
                              "retorno_registrado": c.get("retorno")}
    ordens = [c for c in linhas if c.get("decisao") in ("comprar", "vender") and c.get("feito") == "sim"]
    m["ordens_ate_agora"] = len(ordens)
    if faltando:
        m["faltando"] = faltando
    return m, faltando


def texto_curto(m):
    """As métricas em texto, pro relatório sem IA (quando o Ollama está fora)."""
    base = m.get("moeda_base", "USDT")
    linhas = [f"Relatório de {m.get('data')} (modo {m.get('modo')}, sem IA)."]
    if m.get("patrimonio") is not None:
        linhas.append(f"Patrimônio: {m['patrimonio']:.2f} {base} | aportado: {m['aportado']:.2f} "
                      f"{base} | retorno: {m.get('retorno_pct', 0):+.2f}%.")
    if m.get("maior_queda_pct") is not None:
        linhas.append(f"Maior queda desde o início: {m['maior_queda_pct']:.2f}%.")
    for moeda in m.get("moedas", []):
        if "distancia_pct" in moeda:
            linhas.append(f"{moeda['simbolo']}: {moeda['preco']:.2f}, "
                          f"{moeda['distancia_pct']:+.2f}% da média de {m.get('media_dias', 200)} dias; "
                          f"bolso em {moeda['estado']}; decisão de hoje: {moeda['decisao_hoje']}.")
        else:
            linhas.append(f"{moeda['simbolo']}: {moeda['preco']:.2f}; bolso em {moeda['estado']}.")
    bh = m.get("comprar_e_segurar")
    if bh:
        linhas.append(f"Só comprar e segurar daria {bh['retorno_pct']:+.2f}% "
                      f"({bh['patrimonio']:.2f} {base}).")
    if m.get("faltando"):
        linhas.append("Não deu pra calcular: " + "; ".join(m["faltando"]) + ".")
    return linhas


def so_numeros(m):
    """Todos os números que o modelo tem permissão de citar."""
    achados = set()

    def anda(v):
        if isinstance(v, dict):
            for x in v.values():
                anda(x)
        elif isinstance(v, list):
            for x in v:
                anda(x)
        elif isinstance(v, bool):
            pass
        elif isinstance(v, (int, float)):
            for casas in (0, 1, 2):
                achados.add(round(abs(round(float(v), casas)), 2))
        elif isinstance(v, str):
            for bruto in re.findall(r"\d+(?:[.,]\d+)?", v):
                try:
                    achados.add(round(abs(float(bruto.replace(",", "."))), 2))
                except ValueError:
                    pass
    anda(m)
    return achados
