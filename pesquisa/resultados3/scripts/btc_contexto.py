#!/usr/bin/env python3
"""Contexto de mercado dos 5 periodos, com velas diarias da Binance (ccxt):
  - variacao % do BTC/USDT em cada periodo (item b de cada execucao);
  - % dos dias de cada periodo com a mare longa LIBERADA (BTC acima da media de 200 dias).
Grava resultados3/btc_periodos.csv e resultados3/mare_dias.csv.
"""
import os, sys
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from tecnica import mare_longa  # noqa: E402

DIA_MS = 86_400_000
PERIODOS = {"P2022": ("2022-01-01", "2022-12-31"), "P2023": ("2023-01-01", "2023-12-31"),
            "P2024": ("2024-01-01", "2024-12-31"), "DEV": ("2025-01-01", "2025-12-31"),
            "VAL": ("2026-01-01", "2026-11-28")}


def ms(d):
    return int(pd.Timestamp(d, tz="UTC").timestamp() * 1000)


def baixar(ex, s, tf, desde, ate):
    dados, passo = [], ex.parse_timeframe(tf) * 1000
    ate = min(ate, ex.milliseconds())
    while desde < ate:
        lote = ex.fetch_ohlcv(s, tf, since=desde, limit=1000)
        if not lote:
            break
        dados += lote
        desde = lote[-1][0] + passo
    df = pd.DataFrame(dados, columns=["ts", "open", "high", "low", "close", "vol"]).drop_duplicates("ts")
    df.index = pd.to_datetime(df.pop("ts"), unit="ms", utc=True)
    return df.sort_index()[lambda x: x.index <= pd.Timestamp(ate, unit="ms", tz="UTC")]


def main():
    ex = ccxt.binance({"enableRateLimit": True})
    ex.load_markets()
    ini = min(ms(a) for a, _ in PERIODOS.values()) - 260 * DIA_MS
    fim = max(ms(b) + DIA_MS for _, b in PERIODOS.values())
    df = baixar(ex, "BTC/USDT", "1d", ini, fim)
    mare = mare_longa(df)

    lp, ld = [], []
    for nome, (a, b) in PERIODOS.items():
        ta, tb = pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC")
        g = df[(df.index >= ta) & (df.index <= tb)]
        m = mare[(mare.index >= ta) & (mare.index <= tb)]
        lib = int((m == True).sum())  # noqa: E712
        lp.append({"periodo": nome, "de": a, "ate": b, "dias": len(g),
                   "abertura": round(float(g["open"].iloc[0]), 2),
                   "fechamento": round(float(g["close"].iloc[-1]), 2),
                   "variacao_pct": round(float(g["close"].iloc[-1] / g["open"].iloc[0] - 1) * 100, 2),
                   "maxima": round(float(g["high"].max()), 2),
                   "minima": round(float(g["low"].min()), 2)})
        ld.append({"periodo": nome, "de": a, "ate": b, "dias": len(m), "dias_mare_liberada": lib,
                   "pct_mare_liberada": round(lib / len(m) * 100, 1) if len(m) else None,
                   "dias_sem_leitura": int(m.isna().sum())})
    for nome, linhas in [("btc_periodos", lp), ("mare_dias", ld)]:
        t = pd.DataFrame(linhas)
        t.to_csv(os.path.join(RAIZ, "resultados3", nome + ".csv"), index=False)
        print(f"\n--- {nome} ---")
        print(t.to_string(index=False))


if __name__ == "__main__":
    main()
