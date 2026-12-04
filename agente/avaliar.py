#!/usr/bin/env python3
"""
AVALIAR — as consultas antigas contra o que o preço fez e contra o que a regra fez.

Para cada consulta já gravada no `agente/dados/consultas.jsonl`, olha o preço N dias depois
(7, 14 e 30) e pergunta duas coisas:

  a IA acertou a direção?      comprar e o preço subiu, vender e caiu, esperar e andou de lado
                               (menos de 2% pra qualquer lado) = acerto
  a IA concordou com a regra?  o que a regra fez naquele dia está gravado na mesma linha

O placar vem separado POR CÉREBRO (o `prompt_id` gravado em cada consulta), e o critério do freio
conta só as consultas do cérebro de agora. Trocar o modelo, mexer na instrução ou editar o perfil
muda a pergunta — e a contagem de seis meses recomeça. É chato de propósito: é o preço de poder
confiar no número no fim.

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

from config import C, IA, TENDENCIA
import consulta_ia
from agente.leitura import Leitura

JANELAS = (7, 14, 30)            # dias depois da consulta
LADO = 0.02                      # menos de 2% pra qualquer lado = "andou de lado"
MINIMO_PRA_CONCLUIR = 60         # abaixo disso, não existe conclusão: existe curiosidade

# O CRITÉRIO PRA LIGAR O FREIO, escrito ANTES de ver os dados (pesquisa/agente/CRITERIO.md).
# Mudar qualquer um destes números depois de olhar o resultado é trapaça com a própria carteira.
DIAS_DE_HISTORICO = 180          # 6 meses entre a primeira e a última consulta limpa
DIAS_COM_CONSULTA = 150          # e o período precisa estar COBERTO, não só ter as duas pontas
CASOS_DE_FREIO = 5               # quantas vezes o freio já teria agido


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


# ----------------------------------------------------------------- de qual cérebro é a consulta
ANTERIOR = "anterior"            # as linhas gravadas antes de o prompt_id existir


def prompt_id(registro):
    """O cérebro que respondeu esta consulta. Linha antiga, sem o campo, vale como "anterior"."""
    pid = registro.get("prompt_id") or (registro.get("resposta") or {}).get("prompt_id")
    return str(pid) if pid else ANTERIOR


def prompt_id_atual(registros):
    """O cérebro de agora: o da consulta mais recente. É só ele que conta pro critério.

    A régua é essa porque o critério só faz sentido com a pergunta constante: trocar o modelo,
    mexer na instrução ou editar o perfil muda o que a IA responde. Juntar as duas séries daria
    um número que não é de nenhum dos dois cérebros.
    """
    if not registros:
        return ANTERIOR
    mais_novo = max(registros, key=lambda r: (r.get("data") or "", r.get("quando") or ""))
    return prompt_id(mais_novo)


# ----------------------------------------------------------------- o freio, no retrovisor
def freio_agiria(registro, limite):
    """Este registro é um CASO DE FREIO? Regra mandando comprar + IA dizendo esperar confiante.

    É a mesma condição do `consulta_ia.aplicar`, olhada pra trás. Vale mesmo quando a consulta
    foi feita em modo sombra: a pergunta é "se o freio estivesse ligado, ele teria agido aqui?".
    """
    resposta = registro.get("resposta") or {}
    try:
        confianca = float(resposta.get("confianca"))
    except (TypeError, ValueError):
        return False
    return (registro.get("decisao_regra") == "comprar"
            and resposta.get("acao") == "esperar"
            and confianca > float(limite))


def _preco_do_registro(registro, serie):
    """O preço daquele dia: o fechamento da série e, na falta dele, o que foi enviado na consulta."""
    p = _preco_em(serie, registro["data"])
    if p:
        return float(p)
    p = (registro.get("metricas_enviadas") or {}).get("preco")
    return float(p) if p else None


def _ajustar(carteira, comprado, preco, taxa):
    """Põe a carteira no estado pedido, pagando a taxa. Devolve 1 se mexeu, 0 se não."""
    if comprado and carteira["unidades"] == 0 and carteira["caixa"] > 0:
        carteira["unidades"] = carteira["caixa"] * (1 - taxa) / preco
        carteira["caixa"] = 0.0
        return 1
    if not comprado and carteira["unidades"] > 0:
        carteira["caixa"] = carteira["unidades"] * preco * (1 - taxa)
        carteira["unidades"] = 0.0
        return 1
    return 0


def simular(registros, series, limite=None, taxa=None, inicio=100.0):
    """"REGRA PURA" contra "REGRA + FREIO" em todo o histórico de consultas.

    É uma APROXIMAÇÃO, e é bom saber exatamente de quê. Ela usa só o que está gravado no
    consultas.jsonl: o alvo da regra é RECONSTRUÍDO a partir das decisões registradas (comprar
    -> alvo comprado, vender -> alvo em USDT, nada -> o alvo não mudou), e os dias antes da
    primeira compra ou venda são ignorados, porque até ali não dá pra saber qual era o alvo.
    Não tem aporte semanal, não tem escorregão e cada moeda começa com o mesmo índice (100).

    O que ela responde é uma pergunta só, e é a pergunta do critério: nestes mesmos dias, o
    freio teria terminado PIOR que a regra sozinha?
    """
    limite = float(IA["freio_confianca_min"] if limite is None else limite)
    taxa = float(C["taxa"] if taxa is None else taxa)
    por_moeda = {}
    for r in registros:
        if r.get("moeda") and r.get("data"):
            por_moeda.setdefault(r["moeda"], []).append(r)

    detalhe, pura_total, freio_total, peso_total = {}, 0.0, 0.0, 0.0
    for moeda, linhas in sorted(por_moeda.items()):
        linhas = sorted(linhas, key=lambda r: (r["data"], r.get("quando") or ""))
        serie = series.get(moeda) or {}
        pura = {"caixa": inicio, "unidades": 0.0}
        freio = {"caixa": inicio, "unidades": 0.0}
        alvo, preco, dias, segurados, ordens_pura, ordens_freio = None, None, 0, 0, 0, 0
        for r in linhas:
            decisao = r.get("decisao_regra")
            if decisao == "comprar":
                alvo = True
            elif decisao == "vender":
                alvo = False
            if alvo is None:                      # ainda não dá pra saber o alvo da regra
                continue
            p = _preco_do_registro(r, serie)
            if not p:
                continue
            preco = p
            dias += 1
            ordens_pura += _ajustar(pura, alvo, preco, taxa)
            quer = alvo
            if alvo and freio["unidades"] == 0 and freio_agiria(r, limite):
                quer = False                      # o freio segura a compra; venda nunca é tocada
                segurados += 1
            ordens_freio += _ajustar(freio, quer, preco, taxa)
        if preco is None:
            continue
        fim_pura = pura["caixa"] + pura["unidades"] * preco
        fim_freio = freio["caixa"] + freio["unidades"] * preco
        peso = float(TENDENCIA["moedas"].get(moeda, 0)) or 1.0
        detalhe[moeda] = {"dias_simulados": dias, "compras_seguradas": segurados,
                          "regra_pura": round(fim_pura, 2),
                          "regra_mais_freio": round(fim_freio, 2),
                          "diferenca_pct": round((fim_freio / fim_pura - 1) * 100, 2)
                          if fim_pura else None,
                          "ordens_regra_pura": ordens_pura, "ordens_com_freio": ordens_freio}
        pura_total += peso * fim_pura
        freio_total += peso * fim_freio
        peso_total += peso

    if not peso_total:
        return {"vale": False, "motivo": "nenhuma consulta com preço pra simular",
                "por_moeda": {}, "inicio": inicio}
    pura_total /= peso_total
    freio_total /= peso_total
    return {"vale": True, "inicio": round(inicio, 2), "limite_confianca": limite,
            "por_moeda": detalhe,
            "regra_pura": round(pura_total, 2),
            "regra_mais_freio": round(freio_total, 2),
            "diferenca_pct": round((freio_total / pura_total - 1) * 100, 2) if pura_total else None,
            "freio_nao_ficou_pior": freio_total >= pura_total - 1e-9}


# ----------------------------------------------------------------- o critério
def criterio(resultado):
    """"Critério atingido" ou "ainda não", e por quê. Os números estão no CRITERIO.md.

    Nenhum destes três itens olha pra taxa de acerto de propósito: taxa de acerto com amostra
    pequena é a maneira mais fácil de se enganar, e o que importa pra ligar o freio não é se a
    IA "acerta", é se ligar o freio teria piorado o resultado.
    """
    sim = resultado.get("simulacao") or {}
    itens = [
        {"nome": f"{DIAS_DE_HISTORICO} dias (6 meses) entre a primeira e a última consulta limpa",
         "ok": resultado["dias_de_historico"] >= DIAS_DE_HISTORICO,
         "detalhe": f"{resultado['dias_de_historico']} dia(s) de {DIAS_DE_HISTORICO}"},
        {"nome": f"pelo menos {DIAS_COM_CONSULTA} dias COM consulta limpa (o período coberto)",
         "ok": resultado["dias_com_consulta_limpa"] >= DIAS_COM_CONSULTA,
         "detalhe": f"{resultado['dias_com_consulta_limpa']} dia(s) de {DIAS_COM_CONSULTA}"},
        {"nome": f"pelo menos {CASOS_DE_FREIO} casos de freio",
         "ok": resultado["casos_de_freio"] >= CASOS_DE_FREIO,
         "detalhe": f"{resultado['casos_de_freio']} caso(s) de {CASOS_DE_FREIO}"},
        {"nome": "a simulação regra+freio não terminou pior que a regra pura",
         "ok": bool(sim.get("vale")) and bool(sim.get("freio_nao_ficou_pior")),
         "detalhe": (f"regra pura {sim.get('regra_pura')} x regra+freio "
                     f"{sim.get('regra_mais_freio')} ({sim.get('diferenca_pct')}%)"
                     if sim.get("vale") else sim.get("motivo", "sem simulação"))},
    ]
    return {"atingido": all(i["ok"] for i in itens), "itens": itens,
            "arquivo": "pesquisa/agente/CRITERIO.md"}


def avaliar(pasta_dados=None, leitura=None, hoje=None, series=None):
    """Devolve o apurado: uma linha por consulta que já tem futuro suficiente pra ser julgada."""
    registros = [r for r in consulta_ia.ler_tudo(pasta_dados) if r.get("data") and r.get("moeda")]
    hoje = hoje or time.strftime("%Y-%m-%d", time.gmtime())
    series = series if series is not None else series_de_fechamento(leitura)

    dias = {r["data"] for r in registros}
    limite_freio = float(IA["freio_confianca_min"])

    # O CRITÉRIO conta só o cérebro de agora. O placar mostra todos, separados.
    atual = prompt_id_atual(registros)
    do_atual = [r for r in registros if prompt_id(r) == atual]

    # "limpa" = o serviço respondeu e a resposta passou na validação das duas pontas
    com_resposta = [r for r in registros if r.get("resposta")]
    com_resposta_atual = [r for r in do_atual if r.get("resposta")]
    dias_limpos = {r["data"] for r in com_resposta_atual}
    casos = [r for r in do_atual if freio_agiria(r, limite_freio)]
    primeiro = min(dias_limpos, default=None)
    ultimo = max(dias_limpos, default=None)
    span = ((_dia(ultimo) - _dia(primeiro)).days + 1) if primeiro and ultimo else 0

    resultado = {"consultas_gravadas": len(registros),
                 "consultas_com_resposta": len(com_resposta),
                 "consultas_sem_resposta": len(registros) - len(com_resposta),
                 "dias_com_consulta": len(dias),
                 "dias_com_consulta_limpa": len(dias_limpos),
                 "dias_de_historico": span,
                 "primeiro_dia": min(dias, default=None),
                 "ultimo_dia": max(dias, default=None),
                 "primeiro_dia_limpo": primeiro,
                 "ultimo_dia_limpo": ultimo,
                 "minimo_pra_concluir": MINIMO_PRA_CONCLUIR,
                 "limite_confianca_do_freio": limite_freio,
                 "casos_de_freio": len(casos),
                 "casos_de_freio_detalhe": [
                     {"dia": r["data"], "moeda": r["moeda"], "nivel": r.get("nivel"),
                      "confianca": (r.get("resposta") or {}).get("confianca"),
                      "segurou_de_verdade": r.get("decisao_final") == "nada"}
                     for r in casos[-10:]],
                 "niveis": sorted({r.get("nivel", "?") for r in registros}),
                 "prompt_id_atual": atual,
                 "consultas_do_prompt_atual": len(do_atual),
                 "prompts": {},
                 "janelas": {}, "itens": []}

    # o placar separado por cérebro, pra dar pra ver quando a pergunta mudou
    for r in registros:
        pid = prompt_id(r)
        p = resultado["prompts"].setdefault(
            pid, {"consultas": 0, "com_resposta": 0, "dias": set(),
                  "primeiro_dia": None, "ultimo_dia": None, "casos_de_freio": 0,
                  "acertos_7d": 0, "julgadas_7d": 0, "atual": pid == atual})
        p["consultas"] += 1
        p["dias"].add(r["data"])
        p["com_resposta"] += 1 if r.get("resposta") else 0
        p["casos_de_freio"] += 1 if freio_agiria(r, limite_freio) else 0
        p["primeiro_dia"] = min(p["primeiro_dia"] or r["data"], r["data"])
        p["ultimo_dia"] = max(p["ultimo_dia"] or r["data"], r["data"])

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
                p = resultado["prompts"][prompt_id(r)]
                p["julgadas_7d"] += 1
                p["acertos_7d"] += 1 if acertou else 0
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

    for p in resultado["prompts"].values():
        p["dias"] = len(p["dias"])
        p["acerto_7d_pct"] = (round(100 * p["acertos_7d"] / p["julgadas_7d"], 1)
                              if p["julgadas_7d"] else None)

    # a simulação também é só do cérebro de agora: misturar duas perguntas numa curva só
    # produziria um número que não é de nenhuma das duas
    resultado["simulacao"] = simular(do_atual, series, limite_freio)
    resultado["criterio"] = criterio(resultado)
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

    if len(resultado["prompts"]) > 1 or resultado["prompt_id_atual"] != ANTERIOR:
        linhas.append(f"cérebro de agora (prompt_id): {resultado['prompt_id_atual']} — "
                      f"{resultado['consultas_do_prompt_atual']} consulta(s). "
                      f"Só elas contam pro critério.")
        linhas.append("por cérebro:")
        for pid, p in sorted(resultado["prompts"].items(),
                             key=lambda kv: (kv[1]["ultimo_dia"] or "", kv[0])):
            acerto = "—" if p["acerto_7d_pct"] is None else f"{p['acerto_7d_pct']}%"
            linhas.append(f"  {pid}{' (atual)' if p['atual'] else ''}: {p['consultas']} consulta(s)"
                          f" em {p['dias']} dia(s), de {p['primeiro_dia']} a {p['ultimo_dia']} | "
                          f"acerto 7d {acerto} | casos de freio: {p['casos_de_freio']}")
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

    # ------------------------------------------------------------- o freio, no retrovisor
    linhas.append("")
    linhas.append(f"CASOS DE FREIO (regra mandando comprar + IA dizendo esperar com confiança "
                  f"acima de {resultado['limite_confianca_do_freio']}): "
                  f"{resultado['casos_de_freio']}")
    for c in resultado["casos_de_freio_detalhe"]:
        linhas.append(f"  {c['dia']} {c['moeda']}: confiança {c['confianca']} | nível na hora: "
                      f"{c['nivel']} | segurou de verdade: "
                      f"{'sim' if c['segurou_de_verdade'] else 'não (só registro)'}")

    sim = resultado["simulacao"]
    linhas.append("")
    if not sim.get("vale"):
        linhas.append(f"SIMULAÇÃO regra+freio x regra pura: {sim.get('motivo')}")
    else:
        linhas.append(f"SIMULAÇÃO em todo o histórico (índice {sim['inicio']} por moeda, "
                      f"com taxa, sem aporte e sem escorregão):")
        linhas.append(f"  regra pura ........ {sim['regra_pura']}")
        linhas.append(f"  regra + freio ..... {sim['regra_mais_freio']} "
                      f"({sim['diferenca_pct']:+.2f}%)")
        for moeda, d in sim["por_moeda"].items():
            linhas.append(f"    {moeda}: {d['dias_simulados']} dia(s), "
                          f"{d['compras_seguradas']} compra(s) segurada(s) | "
                          f"pura {d['regra_pura']} x freio {d['regra_mais_freio']}")

    # ------------------------------------------------------------- o critério
    c = resultado["criterio"]
    linhas.append("")
    linhas.append(f"CRITÉRIO PRA LIGAR O FREIO ({c['arquivo']}), contando SÓ o cérebro "
                  f"{resultado['prompt_id_atual']}: "
                  + ("CRITÉRIO ATINGIDO." if c["atingido"] else "AINDA NÃO."))
    for item in c["itens"]:
        linhas.append(f"  [{'x' if item['ok'] else ' '}] {item['nome']}: {item['detalhe']}")
    if not c["atingido"]:
        faltam = [i["nome"] for i in c["itens"] if not i["ok"]]
        linhas.append("  falta: " + "; ".join(faltam))
        linhas.append("  enquanto isso, o nível continua em \"sombra\" e a regra decide sozinha.")
    return linhas
