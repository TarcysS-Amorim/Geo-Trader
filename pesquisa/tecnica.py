"""Análise do gráfico: tendência de alta + queda + sinal de virada + detector de fundo."""
import numpy as np
import pandas as pd


def rsi(close, n):
    d = close.diff()
    ganho = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    perda = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + ganho / perda)


def atr(df, n=14):  # oscilação média por vela
    tr = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(),
                    (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def zonas_suporte(dia, z):
    """Zonas de suporte: mínimas importantes (pivôs) que se repetiram em faixas de preço parecidas.
    Pra cada dia, usa só os pivôs que já estavam confirmados no dia anterior (sem olhar o futuro)."""
    low, close = dia.low.values, dia.close.values
    n, k = len(dia), z["pivo"]
    pivos = [(i, low[i]) for i in range(k, n - k) if low[i] == low[i - k:i + k + 1].min()]
    lo, hi, tq = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n)
    for d in range(1, n):
        ps = sorted(p for i, p in pivos if i + k <= d - 1 and i >= d - z["janela"])
        grupos = []
        for p in ps:
            if grupos and p - grupos[-1][0] <= z["agrupar"] * p:
                grupos[-1].append(p)
            else:
                grupos.append([p])
        zonas = [(g[0], g[-1], len(g)) for g in grupos
                 if len(g) >= z["toques_min"] and g[0] <= close[d - 1] * (1 + z["perto"])]
        if zonas:
            lo[d], hi[d], tq[d] = max(zonas, key=lambda x: x[1])  # a zona mais alta abaixo do preço
    return lo, hi, tq


def mare_longa(dia, n=200):
    """Maré longa: pra cada dia, diz se o fechamento diário do dia ANTERIOR ficou acima da média
    simples de n dias (média calculada até esse dia anterior). O shift(1) garante que a leitura do
    dia D só usa velas já fechadas (D-1 pra trás). Sem histórico suficiente o valor sai NaN."""
    close = dia["close"]
    media = close.rolling(n).mean()
    # o .where deixa NaN enquanto não há n dias: comparar com NaN daria False ("abaixo"), não "não sei"
    return (close > media).where(media.notna()).shift(1)


def mare_longa_em(serie, t):
    """Leitura da maré longa valendo no instante t: a última linha diária com data <= t.
    Devolve None quando não dá pra calcular (o comitê trata isso como bloqueio)."""
    if serie is None or not len(serie):
        return None
    i = serie.index.searchsorted(t, side="right") - 1
    if i < 0:
        return None
    v = serie.iloc[i]
    return None if v is None or v != v else bool(v)  # None/NaN = sem dados suficientes


def preparar(lento, rapido, m):
    n = m["janela_tendencia"]
    x = np.arange(n)
    d = lento.copy()
    d["mc"] = d.close.rolling(m["media_curta"]).mean()
    d["ml"] = d.close.rolling(m["media_longa"]).mean()
    d["incl"] = np.log(d.close).rolling(n).apply(lambda y: np.polyfit(x, y, 1)[0], raw=True)
    t = (d.mc > d.ml) & (d.incl > 0)
    if m["acima_media_longa"]:
        t &= d.close > d.ml
    d["tendencia"] = t
    d["baixa"] = (d.close < d.mc) | (d.incl < 0)
    d = d[["tendencia", "incl", "baixa"]].shift(1)  # só usa velas já fechadas (sem "olhar o futuro")
    if m.get("suporte"):
        d["sup_lo"], d["sup_hi"], d["sup_toques"] = zonas_suporte(lento, m["suporte"])
    if m.get("rompimento"):  # maior máxima diária das últimas velas JÁ FECHADAS (shift de 1 dia)
        d["nivel"] = lento.high.rolling(m["rompimento"]["dias"]).max().shift(1)
    h = rapido.copy()
    j = m["fundo"]["janela"]
    h["rsi"] = rsi(h.close, m["rsi_periodo"])
    h["atr"] = atr(h)
    h["queda"] = 1 - h.close / h.high.rolling(m["janela_topo"]).max()
    h["vol_rel"] = h.vol / h.vol.rolling(20).mean()          # volume da vela vs a média
    h["rsi_min_j"] = h.rsi.rolling(j).min()
    h["vol_max_j"] = h.vol_rel.rolling(j).max()
    h = pd.merge_asof(h, d, left_index=True, right_index=True)
    h["tendencia"] = h.tendencia.eq(True)
    h["baixa"] = h.baixa.eq(True)
    return h


def sinal_suporte(m, ant, at):
    """Perfil conservador: tendência de baixa + preço encostado numa zona de suporte testada
    + RSI esgotado virando + a vela fechou acima da máxima da anterior (o suporte reagiu)."""
    z, lo, hi = m["suporte"], at.get("sup_lo"), at.get("sup_hi")
    if lo is None or hi is None or lo != lo or hi != hi:
        return False
    return bool(at["baixa"] and lo * (1 - z["quebra"]) <= at["close"] <= hi * (1 + z["perto"])
                and ant["rsi"] < m["rsi_compra"] and at["rsi"] > ant["rsi"] and at["close"] > ant["high"])


def sinal_rompimento(m, ant, at):
    """Comprar força: em tendência de alta, a vela anterior fechou abaixo (ou igual) do nível de
    rompimento e a atual fechou acima, com volume bem maior que o normal e sem estar esticada demais."""
    r, nivel = m["rompimento"], at.get("nivel")
    if nivel is None or nivel != nivel:
        return False
    return bool(at["tendencia"] and ant["close"] <= nivel < at["close"]
                and at["vol_rel"] >= r["volume_min"]
                and at["close"] <= nivel * (1 + r["max_esticado"]))


def sinal_tecnico(m, ant, at):
    """Tendência de alta + caiu forte + RSI estava esgotado e começou a virar pra cima."""
    if m.get("suporte"):
        return sinal_suporte(m, ant, at)
    if m.get("rompimento"):
        return sinal_rompimento(m, ant, at)
    return bool(at["tendencia"] and at["queda"] >= m["queda_min"]
                and ant["rsi"] < m["rsi_compra"] and at["rsi"] > ant["rsi"])


def sinal_fundo(m, ant, at, p):
    """Fundo provável: teve pânico (RSI muito baixo + volume explodindo), a vela fechou acima
    da máxima da anterior (virada) e o preço ainda está perto da mínima."""
    f = m["fundo"]
    return bool(at["rsi_min_j"] < f["rsi"] and at["vol_max_j"] >= f["volume"]
                and at["close"] > ant["high"] and at["rsi"] > ant["rsi"]
                and at["close"] <= p.min_visto + f["perto_atr"] * p.atr)


def nota(m, at, mo):
    """Ranking dos candidatos: desconto + força da tendência + notícias + fundamentos + comunidade."""
    if m.get("suporte"):  # conservador: suporte mais testado vale mais
        n = 0.1 * float(at["sup_toques"])
    elif m.get("rompimento"):  # rompimento: volume forte + tendência forte valem mais
        n = 0.2 * float(at["vol_rel"]) + at["incl"] * m["janela_tendencia"]
    else:
        n = at["queda"] + at["incl"] * m["janela_tendencia"]
    n += 0.2 * (mo.get("noticia") or 0)
    n += 0.2 * ((mo.get("fund") if mo.get("fund") is not None else 0.5) - 0.5)
    if (mo.get("funding") or 0) < 0:
        n += 0.1  # galera alavancada apostando na queda: chance de "esmagamento" pra cima
    if mo.get("trending"):
        n += 0.05
    return float(n)


def _r(x, c=5):
    try:
        x = float(x)
        return None if x != x else round(x, c)
    except (TypeError, ValueError):
        return None


def foto_tecnica(ant, at):
    """Retrato do gráfico na hora da decisão (vai pro arquivo de treino)."""
    return {"rsi_ant": _r(ant["rsi"], 2), "rsi": _r(at["rsi"], 2), "queda": _r(at["queda"]),
            "incl": _r(at["incl"], 6), "atr_pct": _r(at["atr"] / at["close"]),
            "vol_rel": _r(at.get("vol_rel"), 3), "tendencia": bool(at["tendencia"]), "baixa": bool(at.get("baixa")),
            "dist_suporte": _r(at["close"] / at["sup_hi"] - 1) if _r(at.get("sup_hi")) else None,
            "toques_suporte": _r(at.get("sup_toques"), 0),
            "dist_nivel": _r(at["close"] / at["nivel"] - 1) if _r(at.get("nivel")) else None}
