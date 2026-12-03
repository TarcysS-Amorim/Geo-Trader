#!/usr/bin/env python3
"""
AVALIAR — as opiniões antigas do modelo contra o que o preço fez e contra o que a regra fez.

Para cada opinião já gravada no sombra.jsonl, olha o preço N dias depois (7, 14 e 30) e pergunta
duas coisas:

  o modelo acertou a direção?   comprar e o preço subiu, vender e caiu, esperar e andou de lado
                                (menos de 2% pra qualquer lado) = acerto
  o modelo concordou com a regra?  a regra só tem dois estados: comprado ou em USDT

A conclusão honesta, por enquanto, é "ainda não dá pra concluir nada". Um punhado de dias não
diz se o modelo é bom: ele pode ter acertado por sorte, e as duas janelas de preço se sobrepõem.
Por isso o aviso sobre o tamanho da amostra vem PRIMEIRO, antes de qualquer número.

A v1 das opiniões (gravada quando a IA ainda recebia a média e a decisão da regra no prompt)
está em `sombra_v1.jsonl` e NÃO entra em conta nenhuma: o `sb.ler_tudo` abre só o `sombra.jsonl`.
Eram respostas a outra pergunta.

Nada aqui muda o estado do bot nem o sombra.jsonl: é tudo leitura.
"""
import time
from datetime import datetime, timedelta, timezone

from config import TENDENCIA
from agente import sombra as sb
from agente.leitura import Leitura

JANELAS = (7, 14, 30)            # dias depois da opinião
LADO = 0.02                      # menos de 2% pra qualquer lado = "andou de lado"
MINIMO_PRA_CONCLUIR = 60         # abaixo disso, não existe conclusão: existe curiosidade


def _dia(texto):
    return datetime.strptime(texto[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)


def series_de_fechamento(leitura=None, dias=800):
    """{simbolo: {'AAAA-MM-DD': fechamento}} das velas diárias já fechadas."""
    leitura = leitura or Leitura()
    saida = {}
    for simbolo in TENDENCIA["moedas"]:
        try:
            diario = leitura.velas_fechadas(simbolo, dias)
            saida[simbolo] = {str(i.date()): float(v) for i, v in diario["close"].items()}
        except Exception:
            saida[simbolo] = {}
    return saida


def _preco_em(serie, dia):
    """Fechamento daquele dia; se não houver vela (feriado, buraco), tenta os 3 dias seguintes."""
    base = _dia(dia)
    for passo in range(0, 4):
        chave = (base + timedelta(days=passo)).strftime("%Y-%m-%d")
        if chave in serie:
            return serie[chave]
    return None


def avaliar(pasta_dados=None, leitura=None, hoje=None, series=None):
    """Devolve o apurado: uma linha por opinião que já tem futuro suficiente pra ser julgada."""
    registros = sb.ler_tudo(pasta_dados)
    hoje = hoje or time.strftime("%Y-%m-%d", time.gmtime())
    series = series if series is not None else series_de_fechamento(leitura)

    resultado = {"opinioes_gravadas": len(registros), "dias_com_opiniao": len({r.get("dia") for r in registros}),
                 "primeiro_dia": min((r.get("dia") for r in registros), default=None),
                 "ultimo_dia": max((r.get("dia") for r in registros), default=None),
                 "minimo_pra_concluir": MINIMO_PRA_CONCLUIR, "janelas": {}, "itens": []}

    for janela in JANELAS:
        bons = total = concordou = 0
        for r in registros:
            dia = r.get("dia")
            if not dia:
                continue
            futuro = (_dia(dia) + timedelta(days=janela)).strftime("%Y-%m-%d")
            if futuro > hoje:
                continue                                  # ainda não deu tempo: não conta
            for o in r.get("opinioes", []):
                simbolo = o.get("moeda")
                serie = series.get(simbolo) or {}
                # os dois preços têm que vir da MESMA fonte, senão a variação mistura
                # fechamento com preço intradiário. O preço gravado no dia é o plano B.
                p0 = _preco_em(serie, dia) or (r.get("mercado", {}).get(simbolo, {}) or {}).get("preco")
                p1 = _preco_em(serie, futuro)
                if not p0 or not p1:
                    continue
                variacao = p1 / p0 - 1
                acao = o.get("acao")
                acertou = ((acao == "comprar" and variacao > LADO) or
                           (acao == "vender" and variacao < -LADO) or
                           (acao == "esperar" and abs(variacao) <= LADO))
                regra = (r.get("mercado", {}).get(simbolo, {}) or {}).get("decisao_hoje")
                mesmo_lado = ((acao == "comprar" and regra == "comprado") or
                              (acao in ("vender", "esperar") and regra == "USDT"))
                total += 1
                bons += acertou
                concordou += mesmo_lado
                if janela == JANELAS[0]:
                    resultado["itens"].append({
                        "dia": dia, "moeda": simbolo, "acao": acao,
                        "confianca": o.get("confianca"), "regra": regra,
                        "preco_no_dia": round(p0, 2), f"preco_em_{janela}d": round(p1, 2),
                        "variacao_pct": round(variacao * 100, 2), "acertou": acertou,
                        "mesmo_lado_da_regra": mesmo_lado})
        resultado["janelas"][f"{janela}d"] = {
            "opinioes_julgadas": total,
            "acertos": bons,
            "acerto_pct": round(100 * bons / total, 1) if total else None,
            "concordou_com_a_regra_pct": round(100 * concordou / total, 1) if total else None,
        }
    return resultado


def texto(resultado):
    """O apurado em texto, com o aviso do tamanho da amostra na frente de tudo."""
    dias = resultado["dias_com_opiniao"]
    linhas = []
    if dias < resultado["minimo_pra_concluir"]:
        linhas.append(f"ATENÇÃO: são só {dias} dia(s) de opinião gravada. "
                      f"Abaixo de {resultado['minimo_pra_concluir']} dias NÃO DÁ PRA CONCLUIR NADA — "
                      f"os números abaixo são curiosidade, não evidência.")
    else:
        linhas.append(f"{dias} dias de opinião gravada.")
    linhas.append(f"opiniões gravadas: {resultado['opinioes_gravadas']} "
                  f"(de {resultado['primeiro_dia']} a {resultado['ultimo_dia']})")
    for nome, j in resultado["janelas"].items():
        if not j["opinioes_julgadas"]:
            linhas.append(f"  {nome}: nenhuma opinião velha o bastante pra julgar ainda")
            continue
        linhas.append(f"  {nome}: {j['opinioes_julgadas']} julgadas | "
                      f"acertou a direção em {j['acerto_pct']}% | "
                      f"concordou com a regra em {j['concordou_com_a_regra_pct']}%")
    if resultado["itens"]:
        linhas.append("últimas opiniões já julgadas (janela de 7 dias):")
        for it in resultado["itens"][-6:]:
            linhas.append(f"  {it['dia']} {it['moeda']}: modelo disse {it['acao']} "
                          f"(confiança {it['confianca']}), regra estava em {it['regra']}, "
                          f"preço fez {it['variacao_pct']:+.2f}% -> "
                          f"{'acertou' if it['acertou'] else 'errou'}")
    return linhas
