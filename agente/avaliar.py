#!/usr/bin/env python3
"""
AVALIAR — as consultas antigas contra o que o preço fez e contra o que a regra fez.

Para cada consulta já gravada no `agente/dados/consultas.jsonl`, olha o preço N dias depois
(7, 14 e 30) e pergunta duas coisas:

  a IA acertou a direção?      comprar e o preço subiu, vender e caiu, esperar e andou de lado
                               (menos de 2% pra qualquer lado) = acerto
  a IA concordou com a regra?  o que a regra fez naquele dia está gravado na mesma linha

A conclusão honesta, por enquanto, é "ainda não dá pra concluir nada". Um punhado de dias não
diz se o modelo é bom: ele pode ter acertado por sorte, e as janelas de preço se sobrepõem.
Por isso o aviso sobre o tamanho da amostra vem PRIMEIRO, antes de qualquer número.

O QUE NÃO ENTRA: as opiniões do modo sombra antigo (`sombra.jsonl` e `sombra_v1.jsonl`). Eram de
outra arquitetura — o agente perguntando sozinho, com a regra dentro do prompt — e misturar as
séries seria comparar respostas de perguntas diferentes.

Nada aqui muda o estado do bot nem o consultas.jsonl: é tudo leitura.
"""
import time
from datetime import datetime, timedelta, timezone

from config import TENDENCIA
import consulta_ia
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
    """Devolve o apurado: uma linha por consulta que já tem futuro suficiente pra ser julgada."""
    registros = [r for r in consulta_ia.ler_tudo(pasta_dados) if r.get("data") and r.get("moeda")]
    hoje = hoje or time.strftime("%Y-%m-%d", time.gmtime())
    series = series if series is not None else series_de_fechamento(leitura)

    dias = {r["data"] for r in registros}
    com_resposta = [r for r in registros if r.get("resposta")]
    resultado = {"consultas_gravadas": len(registros),
                 "consultas_com_resposta": len(com_resposta),
                 "consultas_sem_resposta": len(registros) - len(com_resposta),
                 "dias_com_consulta": len(dias),
                 "primeiro_dia": min(dias, default=None),
                 "ultimo_dia": max(dias, default=None),
                 "minimo_pra_concluir": MINIMO_PRA_CONCLUIR,
                 "niveis": sorted({r.get("nivel", "?") for r in registros}),
                 "janelas": {}, "itens": []}

    for janela in JANELAS:
        bons = total = concordou = 0
        for r in com_resposta:
            dia, simbolo = r["data"], r["moeda"]
            futuro = (_dia(dia) + timedelta(days=janela)).strftime("%Y-%m-%d")
            if futuro > hoje:
                continue                                  # ainda não deu tempo: não conta
            serie = series.get(simbolo) or {}
            # os dois preços têm que vir da MESMA fonte, senão a variação mistura fechamento com
            # preço intradiário. O preço enviado na consulta é o plano B.
            p0 = _preco_em(serie, dia) or (r.get("metricas_enviadas") or {}).get("preco")
            p1 = _preco_em(serie, futuro)
            if not p0 or not p1:
                continue
            variacao = p1 / p0 - 1
            acao = (r["resposta"] or {}).get("acao")
            acertou = ((acao == "comprar" and variacao > LADO) or
                       (acao == "vender" and variacao < -LADO) or
                       (acao == "esperar" and abs(variacao) <= LADO))
            regra = r.get("decisao_regra")
            mesmo_lado = ((acao == "comprar" and regra == "comprar") or
                          (acao == "vender" and regra == "vender") or
                          (acao == "esperar" and regra == "nada"))
            total += 1
            bons += acertou
            concordou += mesmo_lado
            if janela == JANELAS[0]:
                resultado["itens"].append({
                    "dia": dia, "moeda": simbolo, "acao": acao,
                    "confianca": (r["resposta"] or {}).get("confianca"),
                    "regra": regra, "final": r.get("decisao_final"),
                    "preco_no_dia": round(p0, 2), f"preco_em_{janela}d": round(p1, 2),
                    "variacao_pct": round(variacao * 100, 2), "acertou": acertou,
                    "mesmo_lado_da_regra": mesmo_lado})
        resultado["janelas"][f"{janela}d"] = {
            "consultas_julgadas": total,
            "acertos": bons,
            "acerto_pct": round(100 * bons / total, 1) if total else None,
            "concordou_com_a_regra_pct": round(100 * concordou / total, 1) if total else None,
        }
    return resultado


def texto(resultado):
    """O apurado em texto, com o aviso do tamanho da amostra na frente de tudo."""
    dias = resultado["dias_com_consulta"]
    linhas = []
    if dias < resultado["minimo_pra_concluir"]:
        linhas.append(f"ATENÇÃO: são só {dias} dia(s) de consulta gravada. "
                      f"Abaixo de {resultado['minimo_pra_concluir']} dias NÃO DÁ PRA CONCLUIR NADA — "
                      f"os números abaixo são curiosidade, não evidência.")
    else:
        linhas.append(f"{dias} dias de consulta gravada.")
    linhas.append(f"consultas gravadas: {resultado['consultas_gravadas']} "
                  f"({resultado['consultas_sem_resposta']} sem resposta da IA) "
                  f"de {resultado['primeiro_dia']} a {resultado['ultimo_dia']} "
                  f"| nível: {', '.join(resultado['niveis']) or '—'}")
    for nome, j in resultado["janelas"].items():
        if not j["consultas_julgadas"]:
            linhas.append(f"  {nome}: nenhuma consulta velha o bastante pra julgar ainda")
            continue
        linhas.append(f"  {nome}: {j['consultas_julgadas']} julgadas | "
                      f"acertou a direção em {j['acerto_pct']}% | "
                      f"concordou com a regra em {j['concordou_com_a_regra_pct']}%")
    if resultado["itens"]:
        linhas.append("últimas consultas já julgadas (janela de 7 dias):")
        for it in resultado["itens"][-6:]:
            linhas.append(f"  {it['dia']} {it['moeda']}: a IA disse {it['acao']} "
                          f"(confiança {it['confianca']}), a regra mandava {it['regra']}, "
                          f"o bot fez {it['final']}, "
                          f"preço fez {it['variacao_pct']:+.2f}% -> "
                          f"{'acertou' if it['acertou'] else 'errou'}")
    return linhas
