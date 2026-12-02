#!/usr/bin/env python3
"""Variacao % do BTC/USDT por trimestre, com velas diarias da Binance (ccxt).

Cobre os trimestres dos testes de 730 dias e do hold de 1500 dias.
Grava resultados/btc_trimestres.csv
"""
import os
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIA_MS = 86_400_000
DIAS = 1500 + 120  # 1500 do hold + folga pra fechar o trimestre inicial


def baixar(ex, s, tf, desde):
    dados, passo = [], ex.parse_timeframe(tf) * 1000
    while desde < ex.milliseconds():
        lote = ex.fetch_ohlcv(s, tf, since=desde, limit=1000)
        if not lote:
            break
        dados += lote
        desde = lote[-1][0] + passo
    df = pd.DataFrame(dados, columns=["ts", "open", "high", "low", "close", "vol"]).drop_duplicates("ts")
    df.index = pd.to_datetime(df.pop("ts"), unit="ms", utc=True)
    return df.sort_index()


def main():
    ex = ccxt.binance({"enableRateLimit": True})
    ex.load_markets()
    df = baixar(ex, "BTC/USDT", "1d", ex.milliseconds() - DIAS * DIA_MS)
    # inicio de cada teste longo (mesmo recorte que o backtest usa: agora - dias)
    agora = pd.Timestamp(ex.milliseconds(), unit="ms", tz="UTC")
    ini_1500 = agora - pd.Timedelta(days=1500)
    ini_730 = agora - pd.Timedelta(days=730)
    df["trimestre"] = df.index.tz_localize(None).to_period("Q")
    df = df[df["trimestre"] >= ini_1500.tz_localize(None).to_period("Q")]
    linhas = []
    for tri, g in df.groupby("trimestre"):
        linhas.append({
            "trimestre": str(tri),
            "primeiro_dia": g.index[0].date().isoformat(),
            "ultimo_dia": g.index[-1].date().isoformat(),
            "dias": len(g),
            "abertura": round(float(g["open"].iloc[0]), 2),
            "fechamento": round(float(g["close"].iloc[-1]), 2),
            "variacao_pct": round(float(g["close"].iloc[-1] / g["open"].iloc[0] - 1) * 100, 2),
            "maxima": round(float(g["high"].max()), 2),
            "minima": round(float(g["low"].min()), 2),
            "coberto_por": ("hold_1500 + testes de 730 dias"
                            if g.index[-1] >= ini_730 else "hold_1500"),
            "trimestre_parcial": "sim" if (g.index[0] > tri.start_time.tz_localize("UTC")
                                           or g.index[-1] < tri.end_time.tz_localize("UTC").floor("D")) else "nao",
        })
    out = pd.DataFrame(linhas)
    destino = os.path.join(RAIZ, "resultados", "btc_trimestres.csv")
    out.to_csv(destino, index=False)
    print(out.to_string(index=False))
    print(f"\ngravado em {destino}")


if __name__ == "__main__":
    main()
