#!/usr/bin/env python3
"""
Confere, com dados inventados e sem rede, que os indicadores novos não "olham o futuro":
o que vale no dia D só pode depender de velas fechadas até o dia D-1.

  python teste_sem_futuro.py
"""
import sys
import numpy as np
import pandas as pd
from config_modos import MODOS
from tecnica import preparar, mare_longa, mare_longa_em


def quadro(idx, close, high=None, low=None, vol=1000.0):
    """Velas sintéticas no formato que o preparar() espera."""
    close = pd.Series(close, index=idx, dtype=float)
    return pd.DataFrame({"open": close,
                         "high": close if high is None else pd.Series(high, index=idx, dtype=float),
                         "low": close if low is None else pd.Series(low, index=idx, dtype=float),
                         "close": close, "vol": float(vol)}, index=idx)


def dados_rompimento(n=400, pico=300, altura=999.0):
    """Máximas diárias constantes, com um pico num dia só: dá pra ver exatamente quando ele aparece."""
    dias = pd.date_range("2020-01-01", periods=n, freq="1D", tz="UTC")
    horas = pd.date_range(dias[0], dias[-1] + pd.Timedelta(hours=23), freq="1h", tz="UTC")
    alto = np.full(n, 100.0)
    alto[pico] = altura
    lento = quadro(dias, np.full(n, 100.0), alto, np.full(n, 99.0))
    rapido = quadro(horas, np.full(len(horas), 100.0), np.full(len(horas), 100.5), np.full(len(horas), 99.5))
    return dias, alto, lento, rapido


def teste_nivel_rompimento():
    """O nível (maior máxima dos últimos 20 dias) do dia D só pode usar velas até D-1."""
    m, pico = MODOS["rompimento"], 300
    dias, alto, lento, rapido = dados_rompimento(pico=pico)
    nivel = preparar(lento, rapido, m)["nivel"]

    # a) bate com a fórmula "máximas dos dias D-20 até D-1"
    janela = m["rompimento"]["dias"]
    for i in (250, 299, 300, 301, 350):
        t = dias[i] + pd.Timedelta(hours=7)
        esperado = alto[max(0, i - janela):i].max()
        assert nivel.loc[t] == esperado, f"dia {i}: nível {nivel.loc[t]} != {esperado}"

    # b) durante o dia do pico, o pico AINDA NÃO pode aparecer no nível
    no_dia = nivel[(nivel.index >= dias[pico]) & (nivel.index < dias[pico + 1])]
    assert len(no_dia) == 24 and (no_dia != 999.0).all(), "o pico vazou pro próprio dia (olhou o futuro)"

    # c) no dia seguinte, já tem que estar lá
    seguinte = nivel[(nivel.index >= dias[pico + 1]) & (nivel.index < dias[pico + 2])]
    assert len(seguinte) == 24 and (seguinte == 999.0).all(), "o pico não entrou no dia seguinte"

    # d) mexer no futuro (do dia do pico em diante) não pode mudar nada até o fim desse dia
    alto2 = alto.copy()
    alto2[pico:] = 5000.0
    lento2 = quadro(dias, np.full(len(dias), 100.0), alto2, np.full(len(dias), 99.0))
    nivel2 = preparar(lento2, rapido, m)["nivel"]
    ate_o_pico = nivel.index < dias[pico + 1]
    assert nivel[ate_o_pico].equals(nivel2[ate_o_pico]), "mudar o futuro mudou o passado"
    print("ok  nível de rompimento: usa só velas diárias até D-1")


def teste_mare_longa(n=400):
    """A maré longa do dia D é o fechamento de D-1 contra a média de 200 dias até D-1."""
    dias = pd.date_range("2020-01-01", periods=n, freq="1D", tz="UTC")
    close = 100 + np.cumsum(np.random.default_rng(7).normal(0, 1, n))
    s = mare_longa(quadro(dias, close))

    # a) bate com a fórmula, dia a dia
    for i in range(201, n):
        esperado = close[i - 1] > close[i - 200:i].mean()
        assert bool(s.iloc[i]) == esperado, f"dia {i}: maré {s.iloc[i]} != {esperado}"

    # b) sem 200 dias de histórico não dá pra calcular: vira None (e o comitê bloqueia)
    assert mare_longa_em(s, dias[0]) is None and mare_longa_em(s, dias[150]) is None
    assert mare_longa_em(None, dias[0]) is None

    # c) mexer no futuro (do dia D em diante) não muda a leitura do dia D
    d = 350
    futuro = close.copy()
    futuro[d:] = 1e6
    s2 = mare_longa(quadro(dias, futuro))
    assert bool(s2.iloc[d]) == bool(s.iloc[d]), "mudar o futuro mudou a maré do dia"
    assert [bool(x) for x in s2.iloc[201:d + 1]] == [bool(x) for x in s.iloc[201:d + 1]]

    # d) no meio do dia, a leitura é a da linha diária do próprio dia (que só usa até D-1)
    assert mare_longa_em(s, dias[d] + pd.Timedelta(hours=13)) == bool(s.iloc[d])
    assert mare_longa_em(s, dias[d] - pd.Timedelta(seconds=1)) == bool(s.iloc[d - 1])
    print("ok  maré longa: usa só o fechamento diário até D-1")


if __name__ == "__main__":
    teste_nivel_rompimento()
    teste_mare_longa()
    print("\ntodos os testes passaram (nenhum indicador olha o futuro)")
    sys.exit(0)
