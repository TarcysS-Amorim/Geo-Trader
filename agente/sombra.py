#!/usr/bin/env python3
"""
MODO SOMBRA — a opinião do modelo, gravada e NUNCA executada.

Uma vez por dia o agente pergunta ao modelo o que ele faria em cada moeda (comprar, vender ou
esperar), com confiança de 0 a 1, os motivos e quais manchetes pesaram. A resposta é validada e
acrescentada ao fim de agente/dados/sombra.jsonl, uma linha por dia.

O arquivo é SÓ DE ACRÉSCIMO: aberto em modo "a", nunca reescrito. Opinião velha é registro
histórico — se der pra editar depois, a comparação de daqui a seis meses não vale nada.

Junto com a opinião ficam gravados, na mesma linha, o preço e a média do dia e a decisão REAL da
regra dos 200 dias. É isso que permite ao `avaliar` comparar, no futuro, as três coisas: o que o
modelo achou, o que a regra fez e o que o preço fez depois.

Em lugar nenhum deste arquivo existe chamada que mande ordem. A opinião não é lida por ninguém
além do `avaliar`.
"""
import json
import os
import time

from config import AGENTE, TENDENCIA
from agente import metricas as met
from agente import modelo as mod
from agente import noticias as noti
from agente import protecao as prot

ARQUIVO = "sombra.jsonl"

PEDIDO = """MÉTRICAS (os únicos números que você pode usar):
{metricas}

MANCHETES de hoje:
{manchetes}

Para CADA uma destas moedas — {moedas} — diga o que você faria hoje: comprar, vender ou esperar.
Dê a confiança de 0 a 1, até três motivos curtos e, em "manchetes", os números das manchetes que
pesaram (lista vazia se nenhuma pesou).

Esta opinião é só um registro de estudo: ela NUNCA será executada e não muda nada no bot."""


def caminho(pasta=None):
    base = pasta or AGENTE.get("pasta_dados", "agente/dados")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, ARQUIVO)


def acrescentar(linha, pasta=None):
    """Grava UMA linha no fim do jsonl. Modo 'a': o que já está escrito não é tocado."""
    arq = caminho(pasta)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return arq


def ja_tem_hoje(dia, pasta=None):
    """Uma opinião por dia: rodar duas vezes não duplica a linha."""
    arq = caminho(pasta)
    if not os.path.exists(arq):
        return False
    with open(arq, encoding="utf-8") as f:
        for l in f:
            try:
                if json.loads(l).get("dia") == dia:
                    return True
            except Exception:
                continue
    return False


def ler_tudo(pasta=None):
    arq = caminho(pasta)
    if not os.path.exists(arq):
        return []
    saida = []
    with open(arq, encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if not l:
                continue
            try:
                saida.append(json.loads(l))
            except Exception:
                continue                                 # linha estragada não derruba a leitura
    return saida


def rodar(modo="papel", pasta=".", leitura=None, config=None, colher_noticias=True,
          pasta_dados=None, forcar=False):
    """Pede a opinião do dia, valida e grava. Devolve o que aconteceu (sem executar nada)."""
    cfg = config or AGENTE
    m, faltando = met.calcular(modo, pasta, leitura)
    dia = m.get("data") or time.strftime("%Y-%m-%d", time.gmtime())
    if not forcar and ja_tem_hoje(dia, pasta_dados):
        return {"dia": dia, "gravado": False, "motivo": "já existe opinião de hoje no sombra.jsonl"}
    if m.get("erro"):
        return {"dia": dia, "gravado": False, "motivo": m["erro"]}

    manchetes, avisos_fontes = ([], [])
    if colher_noticias:
        try:
            manchetes, avisos_fontes = noti.coletar()
        except Exception as exc:
            avisos_fontes = [f"coleta falhou: {type(exc).__name__}"]

    bloco, usadas = prot.bloco_manchetes(manchetes)
    moedas = list(TENDENCIA["moedas"])
    pedido = PEDIDO.format(
        metricas=json.dumps({k: v for k, v in m.items() if k != "faltando"},
                            ensure_ascii=False, indent=1),
        manchetes=bloco, moedas=", ".join(moedas))
    bruto, medidas, erro = mod.perguntar(pedido, mod.SCHEMA_SOMBRA, cfg)
    if erro:
        return {"dia": dia, "gravado": False, "motivo": f"modelo: {erro}", "medidas": medidas}

    opinioes, erro = prot.validar_sombra(bruto, moedas)
    if erro:
        return {"dia": dia, "gravado": False, "motivo": f"formato recusado: {erro}"}
    opinioes = prot.limpar_motivos(opinioes, m, usadas)

    # o retrato do dia, pra comparação futura não depender de baixar histórico de novo
    retrato = {}
    for moeda in m.get("moedas", []):
        retrato[moeda["simbolo"]] = {k: moeda.get(k) for k in
                                     ("preco", "media200", "distancia_pct", "estado", "decisao_hoje")}
    for o in opinioes:
        o["manchetes_titulos"] = [prot.limpar_manchete(usadas[i]["titulo"])
                                  for i in o.get("manchetes", []) if 0 <= i < len(usadas)]

    linha = {"dia": dia, "quando": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
             "modo": modo, "modelo": cfg["modelo"], "opinioes": opinioes,
             "mercado": retrato, "manchetes_lidas": len(usadas),
             "manchetes_suspeitas": len(prot.manchetes_suspeitas(usadas)),
             "suspeita_de_injecao": any(o.get("suspeita_de_injecao") for o in opinioes),
             "executado": False}                 # está aqui pra ninguém se confundir: nunca executa
    arq = acrescentar(linha, pasta_dados)
    return {"dia": dia, "gravado": True, "arquivo": arq, "linha": linha,
            "medidas": medidas, "faltando": faltando, "avisos_fontes": avisos_fontes}
