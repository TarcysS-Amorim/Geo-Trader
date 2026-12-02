#!/usr/bin/env python3
"""
Testa um modo no passado, com a mesma escada/fundo/saídas do trader ao vivo.
Também gera um arquivo de treino (treino_backtest_<modo>.txt) com cada operação simulada.

  python backtest.py day 30
  python backtest.py swing 180
  python backtest.py hold 1500
  python backtest.py suporte 365     (perfil conservador)
  python backtest.py rompimento --inicio 2025-01-01 --fim 2025-03-31   (período fixo)

Com --inicio/--fim o teste roda só dentro do intervalo (o --fim entra inteiro, até o fim do dia);
o histórico anterior ao início é baixado só pra aquecer os indicadores.
"""
import json, math, os, sys
import numpy as np
import pandas as pd
import ccxt
from config_modos import C, MODOS, FORA, TRAVAS
from tecnica import preparar, sinal_tecnico, sinal_fundo, nota, foto_tecnica, mare_longa, mare_longa_em
from motor import (Carteira, aprovado, multiplicador, planejar, valor_degrau, degrau_pendente, checar_saida)
import contexto as cx

DIA_MS = 86_400_000


def nn(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def universo(ex, m):
    if m.get("universo_fixo"):
        return [s for s in m["universo_fixo"] if s in ex.markets]
    lista = []
    for s, t in ex.fetch_tickers().items():
        mk = ex.markets.get(s)
        if mk and mk.get("spot") and mk.get("active") and mk["quote"] == C["moeda_base"] and mk["base"] not in FORA:
            lista.append((t.get("quoteVolume") or 0, s))
    return [s for _, s in sorted(lista, reverse=True)[:m["top_n"]]]


def baixar(ex, s, tf, desde, ate=None):
    dados, passo = [], ex.parse_timeframe(tf) * 1000
    ate = min(ate or ex.milliseconds(), ex.milliseconds())
    while desde < ate:
        lote = ex.fetch_ohlcv(s, tf, since=desde, limit=1000)
        if not lote:
            break
        dados += lote
        desde = lote[-1][0] + passo
    df = pd.DataFrame(dados, columns=["ts", "open", "high", "low", "close", "vol"]).drop_duplicates("ts")
    df.index = cx.ns(pd.to_datetime(df.pop("ts"), unit="ms", utc=True))
    return df.sort_index()[lambda x: x.index <= pd.Timestamp(ate, unit="ms", tz="UTC")]


def ms(data):  # "AAAA-MM-DD" -> milissegundos UTC
    return int(pd.Timestamp(data, tz="UTC").timestamp() * 1000)


def backtest(nome, dias=None, ini=None, fim=None):
    """Período: ou "dias" pra trás a partir de agora, ou o intervalo fixo ini..fim (AAAA-MM-DD)."""
    m = MODOS[nome]
    ex = getattr(ccxt, C["exchange"])({"enableRateLimit": True})
    ex.load_markets()
    ate = min(ms(fim) + DIA_MS if fim else ex.milliseconds(), ex.milliseconds())  # --fim entra inteiro
    desde = ms(ini) if ini else ate - dias * DIA_MS
    periodo = f"{ini} a {fim or 'hoje'}" if ini else f"{dias} dias"
    seg_l, seg_r = ex.parse_timeframe(m["tf_tendencia"]), ex.parse_timeframe(m["tf"])
    print("baixando histórico de macro e medo/ganância...", flush=True)
    hist = cx.historico()
    mare_l = None
    if m.get("mare_longa"):  # BTC diário com folga de 200+ dias antes do início, sem olhar o futuro
        print("baixando BTC/USDT diário pra maré longa...", flush=True)
        mare_l = mare_longa(baixar(ex, "BTC/USDT", "1d", desde - 260 * DIA_MS, ate))
    dados = {}
    for s in universo(ex, m):
        print(f"baixando {s}...", flush=True)
        hist_l = max(m["media_longa"] + m["janela_tendencia"], m.get("suporte", {}).get("janela", 0)) + 10
        lento = baixar(ex, s, m["tf_tendencia"], desde - hist_l * seg_l * 1000, ate)
        rapido = baixar(ex, s, m["tf"], desde - (m["janela_topo"] + 50) * seg_r * 1000, ate)
        if len(lento) > m["media_longa"] and len(rapido) > m["janela_topo"] + 50:
            df = preparar(lento, rapido, m).iloc[:-1]
            if len(hist):
                df = pd.merge_asof(df, hist, left_index=True, right_index=True)
            dados[s] = df
    if not dados:
        return print("Sem dados suficientes pra esse modo/período.")
    log, treino = f"backtest_{nome}.csv", f"treino_backtest_{nome}.txt"
    for a in (log, treino):
        if os.path.exists(a):
            os.remove(a)
    linhas = {s: df.to_dict("index") for s, df in dados.items()}
    tempos = sorted(set().union(*(df.index for df in dados.values())))
    passo = pd.Timedelta(seconds=seg_r)
    # só opera depois de aquecer os indicadores E dentro do período pedido
    inicio = max(tempos[0] + pd.Timedelta(seconds=(m["janela_topo"] + 50) * seg_r),
                 pd.Timestamp(desde, unit="ms", tz="UTC"))
    cart = Carteira({nome: TRAVAS["capital"]["papel"]}, log, treino=treino, falar=False)
    capital, ultimo, curva, taxa = TRAVAS["capital"]["papel"], {}, [], C["taxa"]
    for t in tempos:
        ts = t.timestamp()
        for s, L in linhas.items():
            if t in L:
                ultimo[s] = L[t]["close"]
        if t < inicio:
            continue
        for chave in list(cart.pos):  # posições abertas: degraus, saídas, fundo
            p = cart.pos[chave]
            v, ant = linhas[p.simbolo].get(t), linhas[p.simbolo].get(t - passo)
            if v is None:
                continue
            while degrau_pendente(p, v["low"], v["high"]):
                preco = max(p.prox, v["open"]) if p.confirma else min(p.prox, v["open"])
                valor = valor_degrau(p)
                cart.reforcar(chave, preco, valor * (1 - taxa) / preco, valor, ts,
                              "confirmacao" if p.confirma else "degrau", m)
            if motivo := checar_saida(p, m, v["low"], v["high"], ts):
                cart.fechar(chave, v["close"] if motivo == "tempo" else min(p.stop, v["open"]), ts, motivo)
            elif m.get("usa_fundo", True) and not p.completo and ant and sinal_fundo(m, ant, v, p):
                valor = p.alvo - p.gasto
                cart.reforcar(chave, v["close"], valor * (1 - taxa) / v["close"], valor, ts, "fundo", m)
        vagas = m["max_posicoes"] - len(cart.pos)
        if vagas > 0:  # entradas
            cand, mare = [], None
            if "BTC/USDT" in linhas and ultimo.get("BTC/USDT"):  # "maré": quanto o BTC andou em 72h
                b72 = linhas["BTC/USDT"].get(t - pd.Timedelta(hours=72))
                mare = ultimo["BTC/USDT"] / b72["close"] - 1 if b72 else None
            acima_200 = mare_longa_em(mare_l, t)  # maré longa: BTC acima da média de 200 dias
            for s, L in linhas.items():
                chave = f"{nome}|{s}"
                if chave in cart.pos or ts - cart.ultima_venda.get(chave, 0) < m["espera_horas"] * 3600:
                    continue
                at, ant = L.get(t), L.get(t - passo)
                if not (at and ant) or not sinal_tecnico(m, ant, at):
                    continue
                g = {"risco": nn(at.get("risco")), "fng": nn(at.get("fng")), "choque": False, "mare": mare,
                     "btc_acima_200": acima_200}
                if aprovado(m, g, {})[0]:
                    cand.append((nota(m, at, {}), s, at, ant, g))
            for _, s, at, ant, g in sorted(cand, key=lambda c: c[0], reverse=True)[:vagas]:
                alvo = cart.alvo(m, multiplicador(m, g))
                if alvo < TRAVAS["ordem_min"]:
                    continue
                fr, n = planejar(alvo, m)
                valor, preco = alvo * fr, at["close"]
                foto = {**foto_tecnica(ant, at), "risco": g["risco"], "fng": g["fng"], "mare": g["mare"]}
                stop = at["sup_lo"] * (1 - m["suporte"]["stop_abaixo"]) if m.get("suporte") else None
                cart.abrir(m, s, alvo, preco, valor * (1 - taxa) / preco, valor, at["atr"], ts, foto, fr, n, stop)
        curva.append(cart.patrimonio(ultimo))
    curva = pd.Series(curva)
    final = curva.iloc[-1]
    ops = [json.loads(l) for l in open(treino)] if os.path.exists(treino) else []
    print(f"\n[{nome}] {periodo}: {capital:.0f} -> {final:.2f} USDT ({final / capital - 1:+.1%})")
    if ops:
        lucros, horas = [o["lucro_pct"] for o in ops], [o["horas"] for o in ops]
        print(f"Operações: {len(ops)} | acertos: {sum(x > 0 for x in lucros) / len(ops):.0%} | média: {np.mean(lucros):+.2%} | "
              f"duração: {min(horas):.1f}h a {max(horas):.1f}h (média {np.mean(horas):.1f}h)")
        print(f"Escada: média de {np.mean([o['degraus_feitos'] for o in ops]):.1f} degraus | "
              f"{sum(o['completo'] for o in ops) / len(ops):.0%} chegaram a 100% | "
              f"investido em média {np.mean([o['investido_pct'] for o in ops]):.0%} do reservado")
    elif not cart.pos:
        print("Nenhuma operação: os filtros não deixaram entrar nesse período.")
    if cart.pos:
        print("Ainda abertas no fim: " + ", ".join(f"{p.simbolo} {ultimo[p.simbolo] / p.entrada - 1:+.1%}" for p in cart.pos.values()))
    print(f"Pior queda do patrimônio no caminho: {(curva / curva.cummax() - 1).min():.1%}")
    if "BTC/USDT" in dados:
        btc = dados["BTC/USDT"].close[lambda x: x.index >= inicio]
        print(f"Comparação — só comprar BTC e segurar: {btc.iloc[-1] / btc.iloc[0] - 1:+.1%}")
    print(f"Detalhes: {log} | treino: {treino} (notícias, geopolítica e fundamentos não têm histórico)")


def argumentos(a):
    """<modo> [dias] | <modo> --inicio AAAA-MM-DD --fim AAAA-MM-DD. Devolve (dias, ini, fim)."""
    op = {a[i]: a[i + 1] for i in range(1, len(a) - 1) if a[i].startswith("--")}
    if set(op) - {"--inicio", "--fim"}:
        sys.exit(__doc__)
    if op:
        return None, op.get("--inicio"), op.get("--fim")
    padrao = {"day": 30, "swing": 180, "hold": 1500, "suporte": 365, "rompimento": 365}
    return int(a[1]) if len(a) > 1 else padrao[a[0]], None, None


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in MODOS:
        sys.exit(__doc__)
    dias, ini, fim = argumentos(a)
    if ini is None and fim is not None:
        sys.exit("--fim precisa vir junto com --inicio")
    backtest(a[0], dias, ini, fim)
