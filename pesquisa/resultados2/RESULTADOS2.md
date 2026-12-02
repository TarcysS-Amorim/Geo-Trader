# Resultados da bateria DEV/VAL

Gerado em: **2026-11-29 09:18:35**  
ccxt: **4.5.92** | pandas: **2.3.3**  
DEV: **2025-01-01 a 2025-12-31** | VAL: **2026-01-01 a 2026-11-28**  
Máquina: NixOS, execução dentro do nix-shell do projeto (`~/cripto_bot`)

## 1. Parâmetros dos modos (cópia literal do `config.py.original`)

### `MODOS["swing"]`

```python
    "swing": dict(
        fatia=0.50, top_n=30, max_posicoes=3, tf="1h", tf_tendencia="1d",
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.08,
        stop_atr=4.0, liga_trailing=0.03, trailing_atr=3.0, max_horas=24 * 14, espera_horas=24,
        risco_min=-0.5, fng_max=80, fund_min=0.4, mare_longa=False,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=2.0),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5))
```

### `MODOS["suporte"]`

```python
    "suporte": dict(
        fatia=0.50, max_posicoes=3, tf="1h", tf_tendencia="1d",
        universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
                       "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
        media_curta=20, media_longa=50, janela_tendencia=30, acima_media_longa=False,
        rsi_periodo=14, rsi_compra=35, janela_topo=168, queda_min=0.0,
        stop_atr=0.0, liga_trailing=0.04, trailing_atr=3.0, max_horas=24 * 21, espera_horas=48,
        risco_min=-0.3, fng_max=75, fund_min=0.75, mare_min=-0.06, mare_longa=False,
        escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05),
        suporte=dict(janela=365, pivo=5, agrupar=0.03, toques_min=2, perto=0.015, quebra=0.01, stop_abaixo=0.02),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False)
```

### `MODOS["rompimento"]`

```python
    "rompimento": dict(
        fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.0,
        stop_atr=4.0, liga_trailing=0.05, trailing_atr=4.0, max_horas=24 * 30, espera_horas=24,
        risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,
        rompimento=dict(dias=20, volume_min=1.5, max_esticado=0.03),
        escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False)
```

## 2. Tabela-resumo (DEV e VAL lado a lado)

| teste | DEV resultado | DEV ops | DEV acerto | DEV média/op | DEV fator | DEV pior queda | VAL resultado | VAL ops | VAL acerto | VAL média/op | VAL fator | VAL pior queda |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| swing | -21.5% | 152 | 40.8% | +0.50% | 0.55 | -27.3% | +1.4% | 139 | 45.3% | +1.25% | 1.03 | -8.3% |
| swing_mare | -20.8% | 142 | 40.1% | +0.57% | 0.54 | -27.4% | -0.1% | 89 | 46.1% | +1.05% | 0.99 | -6.6% |
| suporte | -6.5% | 136 | 29.4% | -0.84% | 0.88 | -14.8% | -8.6% | 84 | 31.0% | -0.97% | 0.71 | -11.7% |
| suporte_mare | +2.4% | 89 | 31.5% | -0.64% | 1.07 | -12.3% | -6.4% | 27 | 18.5% | -1.71% | 0.42 | -10.1% |
| romp20 | +20.1% | 57 | 45.6% | +1.05% | 1.40 | -22.8% | +0.3% | 31 | 45.2% | +0.01% | 1.01 | -16.0% |
| romp20_mare | +3.1% | 55 | 43.6% | +0.26% | 1.06 | -22.8% | +9.8% | 21 | 52.4% | +1.29% | 1.37 | -13.3% |
| romp55 | +30.3% | 38 | 52.6% | +2.16% | 1.94 | -15.2% | +1.7% | 26 | 46.2% | +0.26% | 1.05 | -13.7% |
| romp55_mare | +14.9% | 37 | 51.4% | +1.16% | 1.46 | -15.2% | +7.8% | 21 | 52.4% | +1.01% | 1.27 | -13.1% |
| romp20_conf_mare | -2.3% | 38 | 44.7% | -2.17% | 0.93 | -17.1% | +16.3% | 20 | 40.0% | +0.21% | 1.62 | -18.5% |

## 3. BTC/USDT no período (velas diárias da Binance via ccxt)

Variação % = fechamento do último dia ÷ abertura do primeiro dia − 1.

### Por período

| período | de | até | dias | abertura | fechamento | variação % | máxima | mínima |
|---|---|---|---|---|---|---|---|---|
| DEV | 2025-01-01 | 2025-12-31 | 365 | 93576.0 | 87648.22 | -6.33 | 126199.63 | 74508.0 |
| VAL | 2026-01-01 | 2026-11-28 | 332 | 87648.21 | 59373.34 | -32.26 | 97924.49 | 55130.0 |

### Por mês

| período | mês | dias | abertura | fechamento | variação % | % dias com maré liberada |
|---|---|---|---|---|---|---|
| DEV | 2025-01 | 31 | 93576.0 | 102429.56 | 9.46 | 100.0 |
| DEV | 2025-02 | 28 | 102429.56 | 84349.94 | -17.65 | 100.0 |
| DEV | 2025-03 | 31 | 84349.95 | 82550.01 | -2.13 | 58.1 |
| DEV | 2025-04 | 30 | 82550.0 | 94172.0 | 14.08 | 26.7 |
| DEV | 2025-05 | 31 | 94172.0 | 104591.88 | 11.06 | 100.0 |
| DEV | 2025-06 | 30 | 104591.88 | 107146.5 | 2.44 | 100.0 |
| DEV | 2025-07 | 31 | 107146.51 | 115764.08 | 8.04 | 100.0 |
| DEV | 2025-08 | 31 | 115764.07 | 108246.35 | -6.49 | 100.0 |
| DEV | 2025-09 | 30 | 108246.36 | 114048.93 | 5.36 | 100.0 |
| DEV | 2025-10 | 31 | 114048.94 | 109608.01 | -3.89 | 87.1 |
| DEV | 2025-11 | 30 | 109608.01 | 90360.0 | -17.56 | 10.0 |
| DEV | 2025-12 | 31 | 90360.01 | 87648.22 | -3.0 | 0.0 |
| VAL | 2026-01 | 31 | 87648.21 | 78741.09 | -10.16 | 0.0 |
| VAL | 2026-02 | 28 | 78741.1 | 66973.26 | -14.94 | 0.0 |
| VAL | 2026-03 | 31 | 66973.26 | 68284.48 | 1.96 | 0.0 |
| VAL | 2026-04 | 30 | 68284.49 | 76346.57 | 11.81 | 0.0 |
| VAL | 2026-05 | 31 | 76346.58 | 73674.39 | -3.5 | 0.0 |
| VAL | 2026-06 | 30 | 73674.39 | 58624.71 | -20.43 | 0.0 |
| VAL | 2026-07 | 31 | 58624.71 | 62887.88 | 7.27 | 0.0 |
| VAL | 2026-08 | 31 | 62887.88 | 78581.29 | 24.95 | 38.7 |
| VAL | 2026-09 | 30 | 78581.3 | 83623.6 | 6.42 | 100.0 |
| VAL | 2026-10 | 31 | 83623.59 | 77582.02 | -7.22 | 100.0 |
| VAL | 2026-11 | 28 | 77582.02 | 59373.34 | -23.47 | 42.9 |

### Maré longa liberada (BTC acima da média de 200 dias)

| período | de | até | dias | dias liberados | % dias liberados | dias sem leitura |
|---|---|---|---|---|---|---|
| DEV | 2025-01-01 | 2025-12-31 | 365 | 268 | 73.4 | 0 |
| VAL | 2026-01-01 | 2026-11-28 | 332 | 85 | 25.6 | 0 |

## 4. Testes

### swing

Modo: `swing` | mudança no config.py: `config atual (sem troca)`

#### swing_DEV — `python backtest.py swing --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[swing] 2025-01-01 a 2025-12-31: 1000 -> 785.21 USDT (-21.5%)
Operações: 152 | acertos: 41% | média: +0.50% | duração: 4.0h a 228.0h (média 41.9h)
Escada: média de 1.7 degraus | 16% chegaram a 100% | investido em média 46% do reservado
Ainda abertas no fim: ZEC/USDT +0.7%
Pior queda do patrimônio no caminho: -27.3%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 133 | 46.6 | -32.26 |
| stop_perda | 19 | 0.0 | -182.95 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 31 | 25.8 | -92.74 |
| 2025-02 | 18 | 27.8 | -52.98 |
| 2025-03 | 6 | 66.7 | 22.55 |
| 2025-06 | 4 | 25.0 | -11.09 |
| 2025-07 | 9 | 44.4 | -7.1 |
| 2025-08 | 24 | 37.5 | -39.59 |
| 2025-09 | 25 | 40.0 | -52.78 |
| 2025-10 | 24 | 70.8 | 33.88 |
| 2025-11 | 9 | 44.4 | 1.96 |
| 2025-12 | 2 | 0.0 | -17.34 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 152 |
| % de acerto | 40.8% |
| média por operação | +0.50% |
| ganho médio | +4.18 USDT (+5.44%) |
| perda média | -5.27 USDT (-2.91%) |
| fator de lucro | 0.55 |
| soma de pnl | -215.21 USDT |
| pior queda do patrimônio | -27.3% |

#### swing_VAL — `python backtest.py swing --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[swing] 2026-01-01 a 2026-11-28: 1000 -> 1013.68 USDT (+1.4%)
Operações: 139 | acertos: 45% | média: +1.25% | duração: 3.0h a 145.0h (média 39.6h)
Escada: média de 1.6 degraus | 19% chegaram a 100% | investido em média 47% do reservado
Ainda abertas no fim: INIT/USDT -1.7%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -8.3%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 125 | 50.4 | 176.0 |
| stop_perda | 14 | 0.0 | -161.53 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-01 | 4 | 50.0 | -11.13 |
| 2026-05 | 7 | 42.9 | 11.72 |
| 2026-06 | 10 | 30.0 | -41.37 |
| 2026-07 | 9 | 77.8 | 49.78 |
| 2026-08 | 9 | 33.3 | 4.34 |
| 2026-09 | 23 | 43.5 | 24.01 |
| 2026-10 | 39 | 53.8 | 22.6 |
| 2026-11 | 38 | 36.8 | -45.49 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 139 |
| % de acerto | 45.3% |
| média por operação | +1.25% |
| ganho médio | +6.98 USDT (+6.08%) |
| perda média | -5.60 USDT (-2.74%) |
| fator de lucro | 1.03 |
| soma de pnl | +14.47 USDT |
| pior queda do patrimônio | -8.3% |

### swing_mare

Modo: `swing` | mudança no config.py: `MODOS["swing"]: mare_longa=True`

#### swing_mare_DEV — `python backtest.py swing --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[swing] 2025-01-01 a 2025-12-31: 1000 -> 791.92 USDT (-20.8%)
Operações: 142 | acertos: 40% | média: +0.57% | duração: 4.0h a 228.0h (média 39.5h)
Escada: média de 1.7 degraus | 15% chegaram a 100% | investido em média 46% do reservado
Pior queda do patrimônio no caminho: -27.4%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 123 | 46.3 | -25.24 |
| stop_perda | 19 | 0.0 | -182.84 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 31 | 25.8 | -92.74 |
| 2025-02 | 18 | 27.8 | -52.98 |
| 2025-03 | 5 | 60.0 | 21.46 |
| 2025-06 | 4 | 25.0 | -11.07 |
| 2025-07 | 9 | 44.4 | -7.09 |
| 2025-08 | 24 | 37.5 | -39.54 |
| 2025-09 | 25 | 40.0 | -52.71 |
| 2025-10 | 24 | 70.8 | 33.84 |
| 2025-11 | 2 | 0.0 | -7.25 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 142 |
| % de acerto | 40.1% |
| média por operação | +0.57% |
| ganho médio | +4.24 USDT (+5.72%) |
| perda média | -5.29 USDT (-2.89%) |
| fator de lucro | 0.54 |
| soma de pnl | -208.08 USDT |
| pior queda do patrimônio | -27.4% |

**e) Maré longa liberada no período**

73.4% dos dias (268 de 365 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

#### swing_mare_VAL — `python backtest.py swing --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[swing] 2026-01-01 a 2026-11-28: 1000 -> 998.57 USDT (-0.1%)
Operações: 89 | acertos: 46% | média: +1.05% | duração: 3.0h a 126.0h (média 39.9h)
Escada: média de 1.6 degraus | 19% chegaram a 100% | investido em média 46% do reservado
Pior queda do patrimônio no caminho: -6.6%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 79 | 51.9 | 116.11 |
| stop_perda | 10 | 0.0 | -117.54 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-08 | 4 | 50.0 | -11.7 |
| 2026-09 | 23 | 43.5 | 23.42 |
| 2026-10 | 39 | 53.8 | 22.05 |
| 2026-11 | 23 | 34.8 | -35.19 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 89 |
| % de acerto | 46.1% |
| média por operação | +1.05% |
| ganho médio | +6.09 USDT (+5.20%) |
| perda média | -5.23 USDT (-2.50%) |
| fator de lucro | 0.99 |
| soma de pnl | -1.43 USDT |
| pior queda do patrimônio | -6.6% |

**e) Maré longa liberada no período**

25.6% dos dias (85 de 332 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

### suporte

Modo: `suporte` | mudança no config.py: `config atual (sem troca)`

#### suporte_DEV — `python backtest.py suporte --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[suporte] 2025-01-01 a 2025-12-31: 1000 -> 935.24 USDT (-6.5%)
Operações: 136 | acertos: 29% | média: -0.84% | duração: 1.0h a 504.0h (média 52.7h)
Escada: média de 1.3 degraus | 29% chegaram a 100% | investido em média 64% do reservado
Pior queda do patrimônio no caminho: -14.8%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 43 | 90.7 | 453.04 |
| stop_perda | 92 | 0.0 | -519.96 |
| tempo | 1 | 100.0 | 2.16 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 4 | 100.0 | 21.59 |
| 2025-02 | 10 | 10.0 | -63.62 |
| 2025-03 | 12 | 8.3 | -23.21 |
| 2025-04 | 15 | 20.0 | -15.59 |
| 2025-05 | 5 | 40.0 | 2.06 |
| 2025-06 | 17 | 11.8 | -8.92 |
| 2025-07 | 7 | 85.7 | 42.44 |
| 2025-08 | 13 | 30.8 | 6.78 |
| 2025-09 | 7 | 42.9 | 6.38 |
| 2025-10 | 15 | 33.3 | 42.32 |
| 2025-11 | 13 | 23.1 | -39.73 |
| 2025-12 | 18 | 33.3 | -35.26 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 136 |
| % de acerto | 29.4% |
| média por operação | -0.84% |
| ganho médio | +11.63 USDT (+3.99%) |
| perda média | -5.52 USDT (-2.86%) |
| fator de lucro | 0.88 |
| soma de pnl | -64.76 USDT |
| pior queda do patrimônio | -14.8% |

#### suporte_VAL — `python backtest.py suporte --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[suporte] 2026-01-01 a 2026-11-28: 1000 -> 914.47 USDT (-8.6%)
Operações: 84 | acertos: 31% | média: -0.97% | duração: 4.0h a 504.0h (média 84.2h)
Escada: média de 1.2 degraus | 21% chegaram a 100% | investido em média 61% do reservado
Pior queda do patrimônio no caminho: -11.7%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 24 | 95.8 | 199.79 |
| stop_perda | 58 | 3.4 | -286.31 |
| tempo | 2 | 50.0 | 0.99 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-01 | 14 | 35.7 | -8.39 |
| 2026-02 | 3 | 66.7 | 16.4 |
| 2026-03 | 1 | 100.0 | 5.38 |
| 2026-04 | 5 | 20.0 | -32.5 |
| 2026-05 | 7 | 14.3 | -18.9 |
| 2026-06 | 12 | 16.7 | -26.6 |
| 2026-07 | 5 | 40.0 | -4.98 |
| 2026-08 | 10 | 70.0 | 46.34 |
| 2026-09 | 4 | 75.0 | 24.57 |
| 2026-10 | 12 | 8.3 | -49.28 |
| 2026-11 | 11 | 9.1 | -37.57 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 84 |
| % de acerto | 31.0% |
| média por operação | -0.97% |
| ganho médio | +8.04 USDT (+3.03%) |
| perda média | -5.08 USDT (-2.77%) |
| fator de lucro | 0.71 |
| soma de pnl | -85.53 USDT |
| pior queda do patrimônio | -11.7% |

### suporte_mare

Modo: `suporte` | mudança no config.py: `MODOS["suporte"]: mare_longa=True`

#### suporte_mare_DEV — `python backtest.py suporte --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[suporte] 2025-01-01 a 2025-12-31: 1000 -> 1023.57 USDT (+2.4%)
Operações: 89 | acertos: 31% | média: -0.64% | duração: 1.0h a 359.0h (média 55.0h)
Escada: média de 1.3 degraus | 31% chegaram a 100% | investido em média 66% do reservado
Pior queda do patrimônio no caminho: -12.3%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 29 | 96.6 | 352.12 |
| stop_perda | 60 | 0.0 | -328.55 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 4 | 100.0 | 21.59 |
| 2025-02 | 10 | 10.0 | -63.62 |
| 2025-03 | 6 | 0.0 | -26.24 |
| 2025-04 | 1 | 0.0 | -2.44 |
| 2025-05 | 5 | 40.0 | 2.08 |
| 2025-06 | 17 | 11.8 | -9.02 |
| 2025-07 | 7 | 85.7 | 42.9 |
| 2025-08 | 13 | 30.8 | 6.85 |
| 2025-09 | 7 | 42.9 | 6.45 |
| 2025-10 | 15 | 33.3 | 42.78 |
| 2025-11 | 4 | 25.0 | 2.24 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 89 |
| % de acerto | 31.5% |
| média por operação | -0.64% |
| ganho médio | +12.78 USDT (+4.17%) |
| perda média | -5.48 USDT (-2.85%) |
| fator de lucro | 1.07 |
| soma de pnl | +23.57 USDT |
| pior queda do patrimônio | -12.3% |

**e) Maré longa liberada no período**

73.4% dos dias (268 de 365 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

#### suporte_mare_VAL — `python backtest.py suporte --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[suporte] 2026-01-01 a 2026-11-28: 1000 -> 936.24 USDT (-6.4%)
Operações: 27 | acertos: 19% | média: -1.71% | duração: 4.0h a 504.0h (média 108.3h)
Escada: média de 1.2 degraus | 22% chegaram a 100% | investido em média 61% do reservado
Pior queda do patrimônio no caminho: -10.1%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 6 | 83.3 | 43.68 |
| stop_perda | 20 | 0.0 | -106.08 |
| tempo | 1 | 0.0 | -1.36 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-09 | 4 | 75.0 | 25.16 |
| 2026-10 | 12 | 8.3 | -50.45 |
| 2026-11 | 11 | 9.1 | -38.46 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 27 |
| % de acerto | 18.5% |
| média por operação | -1.71% |
| ganho médio | +9.30 USDT (+3.14%) |
| perda média | -5.01 USDT (-2.81%) |
| fator de lucro | 0.42 |
| soma de pnl | -63.76 USDT |
| pior queda do patrimônio | -10.1% |

**e) Maré longa liberada no período**

25.6% dos dias (85 de 332 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

### romp20

Modo: `rompimento` | mudança no config.py: `config atual (dias=20, tudo de uma vez)`

#### romp20_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1201.02 USDT (+20.1%)
Operações: 57 | acertos: 46% | média: +1.05% | duração: 2.0h a 720.0h (média 55.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -22.8%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 29 | 86.2 | 606.89 |
| stop_perda | 27 | 0.0 | -436.47 |
| tempo | 1 | 100.0 | 30.61 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 6 | 33.3 | -61.05 |
| 2025-03 | 1 | 0.0 | -43.1 |
| 2025-05 | 1 | 100.0 | 10.5 |
| 2025-06 | 1 | 100.0 | 30.61 |
| 2025-07 | 18 | 38.9 | -41.22 |
| 2025-08 | 11 | 27.3 | -91.33 |
| 2025-09 | 9 | 55.6 | 132.26 |
| 2025-10 | 7 | 57.1 | 93.3 |
| 2025-11 | 2 | 100.0 | 139.02 |
| 2025-12 | 1 | 100.0 | 32.04 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 57 |
| % de acerto | 45.6% |
| média por operação | +1.05% |
| ganho médio | +27.25 USDT (+8.06%) |
| perda média | -16.37 USDT (-4.82%) |
| fator de lucro | 1.40 |
| soma de pnl | +201.02 USDT |
| pior queda do patrimônio | -22.8% |

#### romp20_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1002.50 USDT (+0.3%)
Operações: 31 | acertos: 45% | média: +0.01% | duração: 8.0h a 485.0h (média 69.9h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Ainda abertas no fim: NIGHT/USDT -0.4%
Pior queda do patrimônio no caminho: -16.0%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 18 | 77.8 | 333.8 |
| stop_perda | 13 | 0.0 | -330.1 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-04 | 1 | 0.0 | -6.2 |
| 2026-05 | 3 | 33.3 | 10.15 |
| 2026-06 | 1 | 0.0 | -60.26 |
| 2026-07 | 4 | 50.0 | -6.48 |
| 2026-08 | 3 | 66.7 | 116.5 |
| 2026-09 | 15 | 60.0 | 26.39 |
| 2026-10 | 3 | 0.0 | -51.23 |
| 2026-11 | 1 | 0.0 | -25.17 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 31 |
| % de acerto | 45.2% |
| média por operação | +0.01% |
| ganho médio | +26.11 USDT (+6.59%) |
| perda média | -21.29 USDT (-5.42%) |
| fator de lucro | 1.01 |
| soma de pnl | +3.70 USDT |
| pior queda do patrimônio | -16.0% |

### romp20_mare

Modo: `rompimento` | mudança no config.py: `MODOS["rompimento"]: mare_longa=True`

#### romp20_mare_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1030.84 USDT (+3.1%)
Operações: 55 | acertos: 44% | média: +0.26% | duração: 2.0h a 720.0h (média 55.9h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -22.8%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 27 | 85.2 | 436.71 |
| stop_perda | 27 | 0.0 | -436.47 |
| tempo | 1 | 100.0 | 30.61 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 6 | 33.3 | -61.05 |
| 2025-03 | 1 | 0.0 | -43.1 |
| 2025-05 | 1 | 100.0 | 10.5 |
| 2025-06 | 1 | 100.0 | 30.61 |
| 2025-07 | 18 | 38.9 | -41.22 |
| 2025-08 | 11 | 27.3 | -91.33 |
| 2025-09 | 9 | 55.6 | 132.26 |
| 2025-10 | 7 | 57.1 | 93.3 |
| 2025-11 | 1 | 100.0 | 0.87 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 55 |
| % de acerto | 43.6% |
| média por operação | +0.26% |
| ganho médio | +22.43 USDT (+6.83%) |
| perda média | -16.37 USDT (-4.82%) |
| fator de lucro | 1.06 |
| soma de pnl | +30.84 USDT |
| pior queda do patrimônio | -22.8% |

**e) Maré longa liberada no período**

73.4% dos dias (268 de 365 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

#### romp20_mare_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1097.80 USDT (+9.8%)
Operações: 21 | acertos: 52% | média: +1.29% | duração: 8.0h a 415.0h (média 53.4h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -13.3%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 12 | 91.7 | 347.58 |
| stop_perda | 9 | 0.0 | -249.78 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-08 | 3 | 66.7 | 124.3 |
| 2026-09 | 15 | 60.0 | 28.16 |
| 2026-10 | 3 | 0.0 | -54.66 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 21 |
| % de acerto | 52.4% |
| média por operação | +1.29% |
| ganho médio | +32.78 USDT (+7.78%) |
| perda média | -26.27 USDT (-5.86%) |
| fator de lucro | 1.37 |
| soma de pnl | +97.80 USDT |
| pior queda do patrimônio | -13.3% |

**e) Maré longa liberada no período**

25.6% dos dias (85 de 332 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

### romp55

Modo: `rompimento` | mudança no config.py: `MODOS["rompimento"]: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03)`

#### romp55_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1302.52 USDT (+30.3%)
Operações: 38 | acertos: 53% | média: +2.16% | duração: 6.0h a 197.0h (média 52.1h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -15.2%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 23 | 87.0 | 553.19 |
| stop_perda | 15 | 0.0 | -250.67 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 2 | 50.0 | -13.02 |
| 2025-05 | 2 | 50.0 | -4.04 |
| 2025-06 | 1 | 0.0 | -10.0 |
| 2025-07 | 10 | 50.0 | 55.03 |
| 2025-08 | 9 | 33.3 | -75.1 |
| 2025-09 | 6 | 66.7 | 78.92 |
| 2025-10 | 6 | 66.7 | 115.83 |
| 2025-11 | 2 | 100.0 | 154.9 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 38 |
| % de acerto | 52.6% |
| média por operação | +2.16% |
| ganho médio | +31.16 USDT (+8.19%) |
| perda média | -17.82 USDT (-4.55%) |
| fator de lucro | 1.94 |
| soma de pnl | +302.52 USDT |
| pior queda do patrimônio | -15.2% |

#### romp55_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1016.50 USDT (+1.7%)
Operações: 26 | acertos: 46% | média: +0.26% | duração: 5.0h a 485.0h (média 81.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Ainda abertas no fim: NIGHT/USDT -0.4%
Pior queda do patrimônio no caminho: -13.7%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 15 | 80.0 | 329.08 |
| stop_perda | 11 | 0.0 | -311.36 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-04 | 1 | 0.0 | -6.2 |
| 2026-05 | 3 | 33.3 | 10.15 |
| 2026-06 | 1 | 0.0 | -60.26 |
| 2026-08 | 4 | 50.0 | 103.55 |
| 2026-09 | 14 | 64.3 | 41.54 |
| 2026-10 | 3 | 0.0 | -71.07 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 26 |
| % de acerto | 46.2% |
| média por operação | +0.26% |
| ganho médio | +30.88 USDT (+7.79%) |
| perda média | -25.21 USDT (-6.18%) |
| fator de lucro | 1.05 |
| soma de pnl | +17.72 USDT |
| pior queda do patrimônio | -13.7% |

### romp55_mare

Modo: `rompimento` | mudança no config.py: `MODOS["rompimento"]: rompimento=dict(dias=55, ...) + mare_longa=True`

#### romp55_mare_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1148.59 USDT (+14.9%)
Operações: 37 | acertos: 51% | média: +1.16% | duração: 6.0h a 197.0h (média 53.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -15.2%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 22 | 86.4 | 399.26 |
| stop_perda | 15 | 0.0 | -250.67 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 2 | 50.0 | -13.02 |
| 2025-05 | 2 | 50.0 | -4.04 |
| 2025-06 | 1 | 0.0 | -10.0 |
| 2025-07 | 10 | 50.0 | 55.03 |
| 2025-08 | 9 | 33.3 | -75.1 |
| 2025-09 | 6 | 66.7 | 78.92 |
| 2025-10 | 6 | 66.7 | 115.83 |
| 2025-11 | 1 | 100.0 | 0.97 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 37 |
| % de acerto | 51.4% |
| média por operação | +1.16% |
| ganho médio | +24.70 USDT (+6.56%) |
| perda média | -17.82 USDT (-4.55%) |
| fator de lucro | 1.46 |
| soma de pnl | +148.59 USDT |
| pior queda do patrimônio | -15.2% |

**e) Maré longa liberada no período**

73.4% dos dias (268 de 365 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

#### romp55_mare_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1078.44 USDT (+7.8%)
Operações: 21 | acertos: 52% | média: +1.01% | duração: 5.0h a 415.0h (média 60.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -13.1%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 13 | 84.6 | 333.32 |
| stop_perda | 8 | 0.0 | -254.88 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-08 | 4 | 50.0 | 109.73 |
| 2026-09 | 14 | 64.3 | 44.02 |
| 2026-10 | 3 | 0.0 | -75.31 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 21 |
| % de acerto | 52.4% |
| média por operação | +1.01% |
| ganho médio | +33.57 USDT (+8.03%) |
| perda média | -29.09 USDT (-6.70%) |
| fator de lucro | 1.27 |
| soma de pnl | +78.44 USDT |
| pior queda do patrimônio | -13.1% |

**e) Maré longa liberada no período**

25.6% dos dias (85 de 332 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

### romp20_conf_mare

Modo: `rompimento` | mudança no config.py: `MODOS["rompimento"]: mare_longa=True + escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05)`

#### romp20_conf_mare_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 976.89 USDT (-2.3%)
Operações: 38 | acertos: 45% | média: -2.17% | duração: 4.0h a 720.0h (média 142.2h)
Escada: média de 1.6 degraus | 58% chegaram a 100% | investido em média 79% do reservado
Pior queda do patrimônio no caminho: -17.1%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 20 | 85.0 | 303.93 |
| stop_perda | 17 | 0.0 | -319.02 |
| tempo | 1 | 0.0 | -8.03 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 5 | 20.0 | -38.36 |
| 2025-02 | 1 | 0.0 | -43.81 |
| 2025-03 | 1 | 0.0 | -41.78 |
| 2025-05 | 2 | 50.0 | 4.26 |
| 2025-06 | 1 | 0.0 | -8.57 |
| 2025-07 | 10 | 60.0 | 11.31 |
| 2025-08 | 4 | 50.0 | 5.41 |
| 2025-09 | 6 | 50.0 | 21.48 |
| 2025-10 | 7 | 57.1 | 74.94 |
| 2025-11 | 1 | 0.0 | -7.98 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 38 |
| % de acerto | 44.7% |
| média por operação | -2.17% |
| ganho médio | +18.67 USDT (+5.98%) |
| perda média | -16.21 USDT (-8.76%) |
| fator de lucro | 0.93 |
| soma de pnl | -23.11 USDT |
| pior queda do patrimônio | -17.1% |

**e) Maré longa liberada no período**

73.4% dos dias (268 de 365 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

#### romp20_conf_mare_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1163.14 USDT (+16.3%)
Operações: 20 | acertos: 40% | média: +0.21% | duração: 16.0h a 421.0h (média 90.8h)
Escada: média de 1.7 degraus | 70% chegaram a 100% | investido em média 85% do reservado
Pior queda do patrimônio no caminho: -18.5%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por motivo de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 10 | 80.0 | 417.26 |
| stop_perda | 10 | 0.0 | -254.11 |

**c) Por mês de `fechou`**

| mês | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-08 | 2 | 100.0 | 155.1 |
| 2026-09 | 15 | 33.3 | 15.5 |
| 2026-10 | 3 | 33.3 | -7.47 |

**d) Métricas**

| métrica | valor |
|---|---|
| operações | 20 |
| % de acerto | 40.0% |
| média por operação | +0.21% |
| ganho médio | +53.03 USDT (+11.91%) |
| perda média | -21.76 USDT (-7.60%) |
| fator de lucro | 1.62 |
| soma de pnl | +163.14 USDT |
| pior queda do patrimônio | -18.5% |

**e) Maré longa liberada no período**

25.6% dos dias (85 de 332 dias com o BTC acima da média de 200 dias; 0 dia(s) sem leitura).

## 5. Erros

Nenhum erro: as 18 execuções terminaram com código 0 e geraram o arquivo de treino.

