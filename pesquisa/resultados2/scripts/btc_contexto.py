#!/usr/bin/env python3
"""Contexto de mercado da bateria DEV/VAL, com velas diárias da Binance (ccxt):

  - variação % do BTC/USDT em cada período (DEV e VAL) e em cada mês;
  - % dos dias de cada período em que a maré longa estava LIBERADA
    (BTC acima da média de 200 dias), usada no item (e) de cada teste com maré.

Grava resultados2/btc_periodos.csv, resultados2/btc_meses.csv e resultados2/mare_dias.csv.
"""
import os, sys
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from tecnica import mare_longa  # noqa: E402

DIA_MS = 86_400_000
PERIODOS = {"DEV": ("2025-01-01", "2025-12-31"), "VAL": ("2026-01-01", "2026-11-28")}


def ms(data):
    return int(pd.Timestamp(data, tz="UTC").timestamp() * 1000)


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


def variacao(g):
    """Fechamento do último dia / abertura do primeiro dia - 1, em %."""
    return round(float(g["close"].iloc[-1] / g["open"].iloc[0] - 1) * 100, 2)


def main():
    ex = ccxt.binance({"enableRateLimit": True})
    ex.load_markets()
    ini_geral = min(ms(a) for a, _ in PERIODOS.values())
    fim_geral = max(ms(b) + DIA_MS for _, b in PERIODOS.values())
    # 260 dias antes pra ter a média de 200 dias já válida no primeiro dia do DEV
    df = baixar(ex, "BTC/USDT", "1d", ini_geral - 260 * DIA_MS, fim_geral)
    mare = mare_longa(df)   # True/False/NaN por dia, usando só velas até o dia anterior

    # ---- por período ----
    linhas_p, linhas_m, linhas_d = [], [], []
    for nome, (a, b) in PERIODOS.items():
        ini, fim = pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC")
        g = df[(df.index >= ini) & (df.index <= fim)]
        m = mare[(mare.index >= ini) & (mare.index <= fim)]
        liberados = int((m == True).sum())  # noqa: E712  (m é object: True/False/NaN)
        linhas_p.append({"periodo": nome, "de": a, "ate": b, "dias": len(g),
                         "abertura": round(float(g["open"].iloc[0]), 2),
                         "fechamento": round(float(g["close"].iloc[-1]), 2),
                         "variacao_pct": variacao(g),
                         "maxima": round(float(g["high"].max()), 2),
                         "minima": round(float(g["low"].min()), 2)})
        linhas_d.append({"periodo": nome, "de": a, "ate": b, "dias": len(m),
                         "dias_mare_liberada": liberados,
                         "pct_mare_liberada": round(liberados / len(m) * 100, 1) if len(m) else None,
                         "dias_sem_leitura": int(m.isna().sum())})
        # ---- por mês, dentro do período ----
        for mes, gm in g.groupby(g.index.to_period("M")):
            mm = m[(m.index >= gm.index[0]) & (m.index <= gm.index[-1])]
            lib = int((mm == True).sum())  # noqa: E712
            linhas_m.append({"periodo": nome, "mes": str(mes), "dias": len(gm),
                             "abertura": round(float(gm["open"].iloc[0]), 2),
                             "fechamento": round(float(gm["close"].iloc[-1]), 2),
                             "variacao_pct": variacao(gm),
                             "pct_mare_liberada": round(lib / len(mm) * 100, 1) if len(mm) else None})

    for nome, linhas in [("btc_periodos", linhas_p), ("btc_meses", linhas_m), ("mare_dias", linhas_d)]:
        t = pd.DataFrame(linhas)
        t.to_csv(os.path.join(RAIZ, "resultados2", nome + ".csv"), index=False)
        print(f"\n--- {nome} ---")
        print(t.to_string(index=False))
    print(f"\ngravados em {os.path.join(RAIZ, 'resultados2')}")


if __name__ == "__main__":
    main()
