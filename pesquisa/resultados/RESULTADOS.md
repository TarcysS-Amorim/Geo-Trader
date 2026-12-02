# Resultados dos backtests

Gerado em: **2026-11-28 22:35:10**  
ccxt: **4.5.92** | pandas: **2.3.3**  
Máquina: NixOS, execução dentro do nix-shell do projeto (`~/cripto_bot`)

## 1. Parâmetros dos modos (cópia literal do `config.py.original`)

### `MODOS["day"]`

```python
    "day": dict(
        fatia=0.30, top_n=15, max_posicoes=2, tf="5m", tf_tendencia="1h",
        media_curta=50, media_longa=200, janela_tendencia=48, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=25, janela_topo=48, queda_min=0.02,
        stop_atr=3.0, liga_trailing=0.008, trailing_atr=2.0, max_horas=8, espera_horas=2,
        risco_min=-0.6, fng_max=None, fund_min=0.2,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=1.5),
        fundo=dict(janela=12, rsi=20, volume=2.0, perto_atr=1.5))
```

### `MODOS["swing"]`

```python
    "swing": dict(
        fatia=0.50, top_n=30, max_posicoes=3, tf="1h", tf_tendencia="1d",
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.08,
        stop_atr=4.0, liga_trailing=0.03, trailing_atr=3.0, max_horas=24 * 14, espera_horas=24,
        risco_min=-0.5, fng_max=80, fund_min=0.4,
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
        risco_min=-0.3, fng_max=75, fund_min=0.75, mare_min=-0.06,
        escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05),
        suporte=dict(janela=365, pivo=5, agrupar=0.03, toques_min=2, perto=0.015, quebra=0.01, stop_abaixo=0.02),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False)
```

### `MODOS["hold"]`

```python
    "hold": dict(
        fatia=0.20, universo_fixo=["BTC/USDT", "ETH/USDT"], max_posicoes=2, tf="1d", tf_tendencia="1w",
        media_curta=50, media_longa=200, janela_tendencia=104, acima_media_longa=False,
        rsi_periodo=14, rsi_compra=35, janela_topo=365, queda_min=0.35,
        stop_atr=8.0, liga_trailing=0.40, trailing_atr=6.0, max_horas=24 * 540, espera_horas=24 * 30,
        risco_min=-0.3, fng_max=25, fund_min=0.7,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=1.5),
        fundo=dict(janela=14, rsi=28, volume=1.8, perto_atr=1.5))
```

## 2. Tabela-resumo

| teste | dias | resultado % | operações | % de acerto | média por operação | pior queda | BTC comprar-e-segurar | posições abertas no fim |
|---|---|---|---|---|---|---|---|---|
| day_30 | 30 | -4.6% | 21 | 42.9% | -0.51% | -5.8% | -23.4% | 0 |
| day_90 | 90 | -8.4% | 114 | 47.4% | -0.08% | -16.0% | -23.7% | 0 |
| swing_180 | 180 | +2.6% | 129 | 44.2% | +1.25% | -9.2% | -16.4% | 2 (INIT/USDT -2.8%, PEPE/USDT +0.3%) |
| swing_365 | 365 | +0.0% | 142 | 43.7% | +1.09% | -9.2% | -34.8% | 2 (INIT/USDT -2.8%, PEPE/USDT +0.3%) |
| swing_730 | 730 | -17.8% | 320 | 41.9% | +0.86% | -28.8% | -38.8% | 2 (INIT/USDT -2.8%, PEPE/USDT +0.3%) |
| suporte_180 | 180 | -3.7% | 51 | 31.4% | -0.89% | -10.1% | -16.4% | 0 |
| suporte_365 | 365 | -11.9% | 102 | 31.4% | -0.95% | -14.7% | -34.8% | 0 |
| suporte_730 | 730 | -14.5% | 220 | 30.0% | -0.89% | -19.0% | -38.8% | 0 |
| hold_1500 | 1500 | +83.0% | 5 | 60.0% | +56.41% | -32.3% | +209.2% | 0 |
| swing_730_2degraus | 730 | -18.3% | 315 | 42.5% | +0.66% | -28.1% | -38.8% | 2 (INIT/USDT -2.8%, PEPE/USDT +0.3%) |
| swing_730_tudo | 730 | -19.4% | 305 | 40.7% | -0.06% | -49.0% | -38.8% | 2 (INIT/USDT -2.8%, PEPE/USDT +0.3%) |
| suporte_730_conf2 | 730 | -8.0% | 226 | 28.8% | -0.69% | -22.7% | -38.8% | 0 |
| suporte_730_conf8 | 730 | -9.7% | 221 | 37.1% | -0.68% | -15.3% | -38.8% | 0 |
| suporte_730_tudo | 730 | -17.7% | 221 | 38.0% | -0.19% | -26.4% | -38.8% | 0 |

## 3. BTC/USDT por trimestre (velas diárias da Binance via ccxt)

Fonte: velas diárias de BTC/USDT na Binance, via ccxt (`resultados/scripts/btc_trimestres.py`).  
Variação % = fechamento do último dia do trimestre ÷ abertura do primeiro dia do trimestre − 1. A variação é sempre do trimestre inteiro; os testes de 730 dias começam em 2024-11-29 e o `hold_1500` em 2022-10-20, dentro do primeiro trimestre listado de cada um.

| trimestre | primeiro dia | último dia | dias | abertura | fechamento | variação % | máxima | mínima | coberto por | trimestre parcial |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022Q4 | 2022-10-01 | 2022-12-31 | 92 | 19422.61 | 16542.4 | -14.83 | 21480.65 | 15476.0 | hold_1500 | nao |
| 2023Q1 | 2023-01-01 | 2023-03-31 | 90 | 16541.77 | 28465.36 | 72.08 | 29184.68 | 16499.01 | hold_1500 | nao |
| 2023Q2 | 2023-04-01 | 2023-06-30 | 91 | 28465.36 | 30472.0 | 7.05 | 31431.94 | 24800.0 | hold_1500 | nao |
| 2023Q3 | 2023-07-01 | 2023-09-30 | 92 | 30471.99 | 26962.56 | -11.52 | 31804.2 | 24901.0 | hold_1500 | nao |
| 2023Q4 | 2023-10-01 | 2023-12-31 | 92 | 26962.57 | 42283.58 | 56.82 | 44700.0 | 26538.66 | hold_1500 | nao |
| 2024Q1 | 2024-01-01 | 2024-03-31 | 91 | 42283.58 | 71280.01 | 68.58 | 73777.0 | 38555.0 | hold_1500 | nao |
| 2024Q2 | 2024-04-01 | 2024-06-30 | 91 | 71280.0 | 62772.01 | -11.94 | 72797.99 | 56552.82 | hold_1500 | nao |
| 2024Q3 | 2024-07-01 | 2024-09-30 | 92 | 62772.01 | 63327.59 | 0.89 | 70079.99 | 49000.0 | hold_1500 | nao |
| 2024Q4 | 2024-10-01 | 2024-12-31 | 92 | 63327.6 | 93576.0 | 47.76 | 108353.0 | 58946.0 | hold_1500 + testes de 730 dias | nao |
| 2025Q1 | 2025-01-01 | 2025-03-31 | 90 | 93576.0 | 82550.01 | -11.78 | 109588.0 | 76606.0 | hold_1500 + testes de 730 dias | nao |
| 2025Q2 | 2025-04-01 | 2025-06-30 | 91 | 82550.0 | 107146.5 | 29.8 | 111980.0 | 74508.0 | hold_1500 + testes de 730 dias | nao |
| 2025Q3 | 2025-07-01 | 2025-09-30 | 92 | 107146.51 | 114048.93 | 6.44 | 124474.0 | 105100.19 | hold_1500 + testes de 730 dias | nao |
| 2025Q4 | 2025-10-01 | 2025-12-31 | 92 | 114048.94 | 87648.22 | -23.15 | 126199.63 | 80600.0 | hold_1500 + testes de 730 dias | nao |
| 2026Q1 | 2026-01-01 | 2026-03-31 | 90 | 87648.21 | 68284.48 | -22.09 | 97924.49 | 60000.0 | hold_1500 + testes de 730 dias | nao |
| 2026Q2 | 2026-04-01 | 2026-06-30 | 91 | 68284.49 | 58624.71 | -14.15 | 82850.0 | 58115.01 | hold_1500 + testes de 730 dias | nao |
| 2026Q3 | 2026-07-01 | 2026-09-30 | 92 | 58624.71 | 83623.6 | 42.64 | 87395.67 | 57800.19 | hold_1500 + testes de 730 dias | nao |
| 2026Q4 | 2026-10-01 | 2026-11-29 | 60 | 83623.59 | 59222.57 | -29.18 | 87220.0 | 55130.0 | hold_1500 + testes de 730 dias | sim |

## 4. Testes

### day_30

Comando: `python backtest.py day 30`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[day] 30 dias: 1000 -> 953.79 USDT (-4.6%)
Operações: 21 | acertos: 43% | média: -0.51% | duração: 0.2h a 8.0h (média 1.9h)
Escada: média de 1.8 degraus | 14% chegaram a 100% | investido em média 47% do reservado
Pior queda do patrimônio no caminho: -5.8%
Comparação — só comprar BTC e segurar: -23.4%
Detalhes: backtest_day.csv | treino: treino_backtest_day.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 7 | 71.4 | 1.57 |
| False | 2 | 6 | 66.7 | 1.22 |
| False | 3 | 5 | 0.0 | -17.13 |
| True | 1 | 3 | 0.0 | -31.87 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 16 | 56.2 | -3.57 |
| stop_perda | 4 | 0.0 | -21.15 |
| tempo | 1 | 0.0 | -21.49 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026Q4 | 21 | 42.9 | -46.21 |

### day_90

Comando: `python backtest.py day 90`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[day] 90 dias: 1000 -> 915.69 USDT (-8.4%)
Operações: 114 | acertos: 47% | média: -0.08% | duração: 0.2h a 8.0h (média 2.2h)
Escada: média de 1.7 degraus | 16% chegaram a 100% | investido em média 45% do reservado
Pior queda do patrimônio no caminho: -16.0%
Comparação — só comprar BTC e segurar: -23.7%
Detalhes: backtest_day.csv | treino: treino_backtest_day.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 46 | 69.6 | 36.39 |
| False | 2 | 28 | 50.0 | -6.23 |
| False | 3 | 22 | 4.5 | -101.18 |
| True | 1 | 14 | 35.7 | -18.71 |
| True | 2 | 4 | 50.0 | 5.43 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 98 | 54.1 | 1.93 |
| stop_perda | 14 | 0.0 | -68.22 |
| tempo | 2 | 50.0 | -18.02 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026Q3 | 64 | 56.2 | 21.79 |
| 2026Q4 | 50 | 36.0 | -106.1 |

### swing_180

Comando: `python backtest.py swing 180`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[swing] 180 dias: 1000 -> 1026.05 USDT (+2.6%)
Operações: 129 | acertos: 44% | média: +1.25% | duração: 3.0h a 145.0h (média 39.7h)
Escada: média de 1.7 degraus | 16% chegaram a 100% | investido em média 45% do reservado
Ainda abertas no fim: INIT/USDT -2.8%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -9.2%
Comparação — só comprar BTC e segurar: -16.4%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 54 | 64.8 | 125.48 |
| False | 2 | 28 | 42.9 | 84.51 |
| False | 3 | 26 | 11.5 | -184.28 |
| True | 1 | 17 | 35.3 | 23.5 |
| True | 2 | 4 | 25.0 | -21.75 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 116 | 49.1 | 183.42 |
| stop_perda | 13 | 0.0 | -155.97 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026Q2 | 10 | 30.0 | -41.1 |
| 2026Q3 | 41 | 48.8 | 78.1 |
| 2026Q4 | 78 | 43.6 | -9.56 |

### swing_365

Comando: `python backtest.py swing 365`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[swing] 365 dias: 1000 -> 1000.19 USDT (+0.0%)
Operações: 142 | acertos: 44% | média: +1.09% | duração: 3.0h a 145.0h (média 39.2h)
Escada: média de 1.6 degraus | 19% chegaram a 100% | investido em média 47% do reservado
Ainda abertas no fim: INIT/USDT -2.8%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -9.2%
Comparação — só comprar BTC e segurar: -34.8%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 57 | 64.9 | 123.94 |
| False | 2 | 31 | 41.9 | 83.47 |
| False | 3 | 27 | 11.1 | -191.42 |
| True | 1 | 22 | 36.4 | 25.77 |
| True | 2 | 5 | 20.0 | -40.21 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 128 | 48.4 | 160.35 |
| stop_perda | 14 | 0.0 | -158.8 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q4 | 2 | 0.0 | -21.61 |
| 2026Q1 | 4 | 50.0 | -14.77 |
| 2026Q2 | 17 | 35.3 | -28.89 |
| 2026Q3 | 41 | 48.8 | 76.13 |
| 2026Q4 | 78 | 43.6 | -9.32 |

### swing_730

Comando: `python backtest.py swing 730`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[swing] 730 dias: 1000 -> 822.10 USDT (-17.8%)
Operações: 320 | acertos: 42% | média: +0.86% | duração: 3.0h a 336.0h (média 41.2h)
Escada: média de 1.7 degraus | 18% chegaram a 100% | investido em média 47% do reservado
Ainda abertas no fim: INIT/USDT -2.8%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -28.8%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 124 | 66.1 | 277.85 |
| False | 2 | 74 | 35.1 | 41.65 |
| False | 3 | 65 | 12.3 | -335.73 |
| True | 1 | 48 | 33.3 | -108.25 |
| True | 2 | 8 | 25.0 | -46.74 |
| True | 3 | 1 | 0.0 | -5.56 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 284 | 47.2 | 169.65 |
| stop_perda | 35 | 0.0 | -346.11 |
| tempo | 1 | 0.0 | -0.32 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024Q4 | 30 | 30.0 | -58.66 |
| 2025Q1 | 56 | 32.1 | -102.15 |
| 2025Q2 | 4 | 25.0 | -10.61 |
| 2025Q3 | 57 | 43.9 | -59.74 |
| 2025Q4 | 33 | 57.6 | 35.35 |
| 2026Q1 | 4 | 50.0 | -12.14 |
| 2026Q2 | 17 | 35.3 | -23.74 |
| 2026Q3 | 41 | 48.8 | 62.58 |
| 2026Q4 | 78 | 43.6 | -7.66 |

### suporte_180

Comando: `python backtest.py suporte 180`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[suporte] 180 dias: 1000 -> 963.20 USDT (-3.7%)
Operações: 51 | acertos: 31% | média: -0.89% | duração: 4.0h a 504.0h (média 94.8h)
Escada: média de 1.2 degraus | 24% chegaram a 100% | investido em média 62% do reservado
Pior queda do patrimônio no caminho: -10.1%
Comparação — só comprar BTC e segurar: -16.4%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 39 | 15.4 | -125.19 |
| True | 2 | 12 | 83.3 | 88.39 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 15 | 93.3 | 130.18 |
| stop_perda | 34 | 2.9 | -168.02 |
| tempo | 2 | 50.0 | 1.04 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026Q2 | 9 | 22.2 | -14.77 |
| 2026Q3 | 19 | 63.2 | 69.44 |
| 2026Q4 | 23 | 8.7 | -91.48 |

### suporte_365

Comando: `python backtest.py suporte 365`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[suporte] 365 dias: 1000 -> 881.24 USDT (-11.9%)
Operações: 102 | acertos: 31% | média: -0.95% | duração: 4.0h a 504.0h (média 83.1h)
Escada: média de 1.2 degraus | 23% chegaram a 100% | investido em média 61% do reservado
Pior queda do patrimônio no caminho: -14.7%
Comparação — só comprar BTC e segurar: -34.8%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 79 | 21.5 | -215.92 |
| True | 2 | 23 | 65.2 | 97.16 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 30 | 93.3 | 231.98 |
| stop_perda | 69 | 2.9 | -353.91 |
| tempo | 3 | 66.7 | 3.18 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q4 | 18 | 33.3 | -36.33 |
| 2026Q1 | 18 | 44.4 | 12.9 |
| 2026Q2 | 24 | 16.7 | -75.17 |
| 2026Q3 | 19 | 63.2 | 63.53 |
| 2026Q4 | 23 | 8.7 | -83.69 |

### suporte_730

Comando: `python backtest.py suporte 730`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[suporte] 730 dias: 1000 -> 855.24 USDT (-14.5%)
Operações: 220 | acertos: 30% | média: -0.89% | duração: 1.0h a 504.0h (média 64.7h)
Escada: média de 1.3 degraus | 26% chegaram a 100% | investido em média 63% do reservado
Pior queda do patrimônio no caminho: -19.0%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 163 | 16.0 | -560.2 |
| True | 2 | 57 | 70.2 | 415.44 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 67 | 92.5 | 639.88 |
| stop_perda | 150 | 1.3 | -787.73 |
| tempo | 3 | 66.7 | 3.08 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q1 | 26 | 23.1 | -65.23 |
| 2025Q2 | 37 | 18.9 | -22.45 |
| 2025Q3 | 27 | 48.1 | 55.59 |
| 2025Q4 | 46 | 30.4 | -32.68 |
| 2026Q1 | 18 | 44.4 | 12.52 |
| 2026Q2 | 24 | 16.7 | -72.95 |
| 2026Q3 | 19 | 63.2 | 61.66 |
| 2026Q4 | 23 | 8.7 | -81.22 |

### hold_1500

Comando: `python backtest.py hold 1500`  
Mudança no config.py: `nenhuma (config atual)`

**a) Resumo impresso pelo backtest**

```
[hold] 1500 dias: 1000 -> 1830.21 USDT (+83.0%)
Operações: 5 | acertos: 60% | média: +56.41% | duração: 2208.0h a 11880.0h (média 6043.2h)
Escada: média de 2.6 degraus | 60% chegaram a 100% | investido em média 76% do reservado
Pior queda do patrimônio no caminho: -32.3%
Comparação — só comprar BTC e segurar: +209.2%
Detalhes: backtest_hold.csv | treino: treino_backtest_hold.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 2 | 2 | 100.0 | 437.49 |
| True | 3 | 3 | 33.3 | 392.72 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 4 | 75.0 | 1044.66 |
| stop_perda | 1 | 0.0 | -214.45 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024Q1 | 1 | 100.0 | 360.63 |
| 2025Q1 | 1 | 100.0 | 76.86 |
| 2025Q4 | 1 | 100.0 | 778.73 |
| 2026Q1 | 1 | 0.0 | -171.56 |
| 2026Q4 | 1 | 0.0 | -214.45 |

### swing_730_2degraus

Comando: `python backtest.py swing 730`  
Mudança no config.py: `MODOS["swing"]: escada=dict(fracao=0.2, degraus=2, distancia_atr=2.0)`

**a) Resumo impresso pelo backtest**

```
[swing] 730 dias: 1000 -> 816.50 USDT (-18.3%)
Operações: 315 | acertos: 43% | média: +0.66% | duração: 3.0h a 336.0h (média 43.5h)
Escada: média de 1.5 degraus | 18% chegaram a 100% | investido em média 43% do reservado
Ainda abertas no fim: INIT/USDT -2.8%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -28.1%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 123 | 69.1 | 298.81 |
| False | 2 | 135 | 24.4 | -268.78 |
| True | 1 | 44 | 31.8 | -140.37 |
| True | 2 | 13 | 15.4 | -72.05 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 248 | 54.0 | 363.72 |
| stop_perda | 66 | 0.0 | -545.78 |
| tempo | 1 | 0.0 | -0.33 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024Q4 | 30 | 33.3 | -60.63 |
| 2025Q1 | 55 | 34.5 | -85.07 |
| 2025Q2 | 4 | 25.0 | -16.83 |
| 2025Q3 | 56 | 41.1 | -54.39 |
| 2025Q4 | 32 | 56.2 | 28.71 |
| 2026Q1 | 4 | 50.0 | -15.2 |
| 2026Q2 | 16 | 31.2 | -37.13 |
| 2026Q3 | 41 | 48.8 | 68.99 |
| 2026Q4 | 77 | 46.8 | -10.84 |

### swing_730_tudo

Comando: `python backtest.py swing 730`  
Mudança no config.py: `MODOS["swing"]: escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)`

**a) Resumo impresso pelo backtest**

```
[swing] 730 dias: 1000 -> 805.96 USDT (-19.4%)
Operações: 305 | acertos: 41% | média: -0.06% | duração: 2.0h a 336.0h (média 46.2h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Ainda abertas no fim: INIT/USDT -2.8%, PEPE/USDT +0.3%
Pior queda do patrimônio no caminho: -49.0%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_swing.csv | treino: treino_backtest_swing.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| True | 1 | 305 | 40.7 | -187.59 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 203 | 60.1 | 1472.54 |
| stop_perda | 100 | 0.0 | -1687.85 |
| tempo | 2 | 100.0 | 27.72 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024Q4 | 28 | 28.6 | -69.76 |
| 2025Q1 | 54 | 29.6 | -262.96 |
| 2025Q2 | 4 | 25.0 | -27.17 |
| 2025Q3 | 52 | 44.2 | -65.22 |
| 2025Q4 | 27 | 63.0 | 239.93 |
| 2026Q1 | 4 | 50.0 | -23.23 |
| 2026Q2 | 17 | 35.3 | -135.72 |
| 2026Q3 | 38 | 52.6 | 291.6 |
| 2026Q4 | 81 | 38.3 | -135.05 |

### suporte_730_conf2

Comando: `python backtest.py suporte 730`  
Mudança no config.py: `MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.02)`

**a) Resumo impresso pelo backtest**

```
[suporte] 730 dias: 1000 -> 919.54 USDT (-8.0%)
Operações: 226 | acertos: 29% | média: -0.69% | duração: 1.0h a 504.0h (média 60.2h)
Escada: média de 1.6 degraus | 56% chegaram a 100% | investido em média 78% do reservado
Pior queda do patrimônio no caminho: -22.7%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 100 | 0.0 | -495.3 |
| True | 2 | 126 | 51.6 | 414.84 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 68 | 92.6 | 998.19 |
| stop_perda | 155 | 0.0 | -1087.04 |
| tempo | 3 | 66.7 | 8.38 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q1 | 25 | 8.0 | -122.67 |
| 2025Q2 | 39 | 30.8 | 42.89 |
| 2025Q3 | 29 | 55.2 | 200.66 |
| 2025Q4 | 43 | 23.3 | -67.49 |
| 2026Q1 | 20 | 30.0 | -23.45 |
| 2026Q2 | 25 | 20.0 | -94.19 |
| 2026Q3 | 19 | 57.9 | 95.19 |
| 2026Q4 | 26 | 11.5 | -111.38 |

### suporte_730_conf8

Comando: `python backtest.py suporte 730`  
Mudança no config.py: `MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.08)`

**a) Resumo impresso pelo backtest**

```
[suporte] 730 dias: 1000 -> 903.10 USDT (-9.7%)
Operações: 221 | acertos: 37% | média: -0.68% | duração: 1.0h a 504.0h (média 61.9h)
Escada: média de 1.1 degraus | 12% chegaram a 100% | investido em média 56% do reservado
Pior queda do patrimônio no caminho: -15.3%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| False | 1 | 194 | 29.4 | -432.61 |
| True | 2 | 27 | 92.6 | 335.71 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 84 | 95.2 | 556.72 |
| stop_perda | 134 | 0.0 | -657.11 |
| tempo | 3 | 66.7 | 3.5 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q1 | 26 | 23.1 | -76.31 |
| 2025Q2 | 38 | 31.6 | -13.5 |
| 2025Q3 | 29 | 51.7 | 45.99 |
| 2025Q4 | 44 | 43.2 | 10.92 |
| 2026Q1 | 18 | 44.4 | 7.24 |
| 2026Q2 | 24 | 25.0 | -48.66 |
| 2026Q3 | 19 | 68.4 | 52.49 |
| 2026Q4 | 23 | 13.0 | -75.07 |

### suporte_730_tudo

Comando: `python backtest.py suporte 730`  
Mudança no config.py: `MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=1.0, confirma=0.05)`

**a) Resumo impresso pelo backtest**

```
[suporte] 730 dias: 1000 -> 822.67 USDT (-17.7%)
Operações: 221 | acertos: 38% | média: -0.19% | duração: 1.0h a 504.0h (média 61.9h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -26.4%
Comparação — só comprar BTC e segurar: -38.8%
Detalhes: backtest_suporte.csv | treino: treino_backtest_suporte.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Por `completo` + `degraus_feitos`**

| completo | degraus_feitos | operações | % de acerto | soma de pnl |
|---|---|---|---|---|
| True | 1 | 221 | 38.0 | -177.33 |

**c) Por `motivo` de saída**

| motivo | operações | % de acerto | soma de pnl |
|---|---|---|---|
| stop_movel | 84 | 97.6 | 1075.0 |
| stop_perda | 134 | 0.0 | -1258.9 |
| tempo | 3 | 66.7 | 6.58 |

**d) Por trimestre de `fechou`**

| trimestre | operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025Q1 | 26 | 26.9 | -129.45 |
| 2025Q2 | 38 | 31.6 | -49.8 |
| 2025Q3 | 29 | 55.2 | 115.21 |
| 2025Q4 | 44 | 43.2 | -0.54 |
| 2026Q1 | 18 | 44.4 | 14.56 |
| 2026Q2 | 24 | 25.0 | -93.29 |
| 2026Q3 | 19 | 68.4 | 103.28 |
| 2026Q4 | 23 | 13.0 | -137.29 |

## 5. Erros

**Ocorrência na execução da bateria (não afetou nenhum resultado):** na primeira execução, o script
`resultados/scripts/rodar.sh` abortou logo depois de aplicar a troca do `swing_730_2degraus`, antes de
rodar o backtest, porque o `set -e` do script somado ao `diff` (que retorna código 1 quando o config
difere do original, como é esperado nas variantes) encerrou o laço. Os 9 testes base já tinham
terminado e foram mantidos; o script foi corrigido e as 5 variantes rodaram em seguida, cada uma com a
sua troca aplicada e conferida (ver `resultados/<teste>/config_diff.txt`). Logs: `resultados/bateria.log`
e `resultados/bateria_variantes.log`.

Nenhum erro: os 14 testes rodaram e geraram o arquivo de treino.

