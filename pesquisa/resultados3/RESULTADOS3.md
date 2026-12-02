# Resultados da bateria 3 — modo rompimento em 5 períodos

Gerado em: **2026-11-29 16:42:09**  
ccxt: **4.5.92** | pandas: **2.3.3** | python: **3.13.17**  
Máquina: NixOS, tudo rodado dentro do `nix-shell` do projeto (`~/cripto_bot`)  
Capital inicial de cada execução: **1000 USDT**

Períodos:

| período | de | até |
|---|---|---|
| P2022 | 2022-01-01 | 2022-12-31 |
| P2023 | 2023-01-01 | 2023-12-31 |
| P2024 | 2024-01-01 | 2024-12-31 |
| DEV | 2025-01-01 | 2025-12-31 |
| VAL | 2026-01-01 | 2026-11-28 |

## 1. Base de todos os testes — `MODOS["rompimento"]` do `config.py` usado

Trocado em todos os testes (ocorrência inteira, conferida como única no arquivo):

```python
rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03)
```

Entrada tudo de uma vez (`escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)`) e `mare_longa=False`, exceto onde o teste diz outra coisa.

Cópia literal do dict no `config.py` de base da bateria:

```python
    "rompimento": dict(
        fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.0,
        stop_atr=4.0, liga_trailing=0.05, trailing_atr=4.0, max_horas=24 * 30, espera_horas=24,
        risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,
        rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
        escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False)
```

Taxa de base: `C["taxa"] = 0.001`

### Trocas de cada teste

| teste | mudança no `config.py` | períodos |
|---|---|---|
| base | só a base (universo padrão: top 20 por volume atual) | P2022, P2023, P2024, DEV, VAL |
| majors | base + universo_fixo com 11 majors em MODOS["rompimento"] | P2022, P2023, P2024, DEV, VAL |
| majors_mare | base + universo_fixo com 11 majors + mare_longa=True | P2022, P2023, P2024, DEV, VAL |
| base_taxa2 | base + C["taxa"]=0.002 (custo dobrado), universo padrão | DEV, VAL |

## 2. Tabela-resumo (resultado % / fator de lucro)

Cada célula: **resultado do período** / **fator de lucro**. `—` = período não rodado neste teste.

| teste | P2022 | P2023 | P2024 | DEV | VAL |
|---|---|---|---|---|---|
| base | -0.4% / 0.00 | -2.0% / 0.96 | -8.2% / 0.91 | +36.1% / 2.09 | +3.1% / 1.08 |
| majors | +0.0% / — | -25.5% / 0.52 | +1.2% / 1.02 | +3.1% / 1.10 | -2.9% / 0.72 |
| majors_mare | +0.0% / — | -22.6% / 0.56 | +4.4% / 1.06 | +3.1% / 1.10 | -4.0% / 0.56 |
| base_taxa2 | — | — | — | +32.2% / 1.95 | +0.9% / 1.02 |

### Mesma tabela, só o nº de operações

| teste | P2022 | P2023 | P2024 | DEV | VAL |
|---|---|---|---|---|---|
| base | 1 | 46 | 77 | 39 | 28 |
| majors | 0 | 48 | 58 | 35 | 13 |
| majors_mare | 0 | 44 | 57 | 35 | 10 |
| base_taxa2 | — | — | — | 39 | 28 |

## 3. BTC/USDT em cada período (velas diárias da Binance via ccxt)

Variação % = fechamento do último dia ÷ abertura do primeiro dia − 1.

| período | de | até | dias | abertura | fechamento | variação % | máxima | mínima |
|---|---|---|---|---|---|---|---|---|
| P2022 | 2022-01-01 | 2022-12-31 | 365 | 46216.93 | 16542.4 | -64.21 | 48189.84 | 15476.0 |
| P2023 | 2023-01-01 | 2023-12-31 | 365 | 16541.77 | 42283.58 | 155.62 | 44700.0 | 16499.01 |
| P2024 | 2024-01-01 | 2024-12-31 | 366 | 42283.58 | 93576.0 | 121.31 | 108353.0 | 38555.0 |
| DEV | 2025-01-01 | 2025-12-31 | 365 | 93576.0 | 87648.22 | -6.33 | 126199.63 | 74508.0 |
| VAL | 2026-01-01 | 2026-11-28 | 332 | 87648.21 | 59373.34 | -32.26 | 97924.49 | 55130.0 |

### Maré longa liberada (BTC acima da média de 200 dias), usada no teste `majors_mare`

| período | de | até | dias | dias liberados | % dias liberados | dias sem leitura |
|---|---|---|---|---|---|---|
| P2022 | 2022-01-01 | 2022-12-31 | 365 | 0 | 0.0 | 0 |
| P2023 | 2023-01-01 | 2023-12-31 | 365 | 293 | 80.3 | 0 |
| P2024 | 2024-01-01 | 2024-12-31 | 366 | 293 | 80.1 | 0 |
| DEV | 2025-01-01 | 2025-12-31 | 365 | 268 | 73.4 | 0 |
| VAL | 2026-01-01 | 2026-11-28 | 332 | 85 | 25.6 | 0 |

## 4. Execuções

### Teste `base`

Modo: `rompimento` | mudança no `config.py`: só a base (universo padrão: top 20 por volume atual)

Conferência da troca (saída do script `trocar.py` + `conferir.py`):

```
OK  base: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),  ->  rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
OK  base: 0 troca(s) alem da base
  ok  rompimento = {'dias': 55, 'volume_min': 1.5, 'max_esticado': 0.03}
  ok  escada = {'fracao': 1.0, 'degraus': 1, 'distancia_atr': 2.0}
  ok  mare_longa = False
  ok  universo_fixo = None
  ok  top_n = 20
  ok  taxa = 0.001
CONFERIDO: config.py esta certo para o teste base (modo rompimento)
```

`diff config.py.base3 config.py`: sem diferença (a base já é o config de partida).

#### base_P2022 — `python backtest.py rompimento --inicio 2022-01-01 --fim 2022-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2022-01-01 a 2022-12-31: 1000 -> 995.92 USDT (-0.4%)
Operações: 1 | acertos: 0% | média: -0.98% | duração: 15.0h a 15.0h (média 15.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -3.0%
Comparação — só comprar BTC e segurar: -64.5%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 1 |
| % de acerto | 0.0% |
| média por operação | -0.98% (-4.08 USDT) |
| ganho médio | — |
| perda média | -4.08 USDT (-0.98%) |
| fator de lucro | 0.00 |
| soma de pnl | -4.08 USDT |
| pior queda do patrimônio | -3.0% |
| variação do BTC no período | -64.21% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| NEAR/USDT | 1 | 0.0 | -4.08 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **-4.08 USDT** de um pnl total de **-4.08 USDT** → **100.0%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| NEAR/USDT | 2022-01-13 10:00 | 2022-01-14 01:00 | -4.08 | -0.98% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2022-01 | 1 | 0.0 | -4.08 |

#### base_P2023 — `python backtest.py rompimento --inicio 2023-01-01 --fim 2023-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2023-01-01 a 2023-12-31: 1000 -> 980.13 USDT (-2.0%)
Operações: 46 | acertos: 37% | média: +0.18% | duração: 1.0h a 244.0h (média 53.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -22.7%
Comparação — só comprar BTC e segurar: +155.8%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 46 |
| % de acerto | 37.0% |
| média por operação | +0.18% (-0.43 USDT) |
| ganho médio | +28.46 USDT (+8.71%) |
| perda média | -17.37 USDT (-4.82%) |
| fator de lucro | 0.96 |
| soma de pnl | -19.87 USDT |
| pior queda do patrimônio | -22.7% |
| variação do BTC no período | +155.62% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| OP/USDT | 5 | 40.0 | 39.55 |
| SUI/USDT | 1 | 100.0 | 32.9 |
| DOGE/USDT | 1 | 100.0 | 27.24 |
| NEAR/USDT | 1 | 100.0 | 25.6 |
| SOL/USDT | 5 | 40.0 | 15.82 |
| ZEC/USDT | 1 | 100.0 | 6.31 |
| TRX/USDT | 5 | 20.0 | -6.93 |
| BNB/USDT | 3 | 33.3 | -16.28 |
| ETH/USDT | 7 | 28.6 | -19.33 |
| XRP/USDT | 1 | 0.0 | -22.86 |
| LINK/USDT | 5 | 40.0 | -33.97 |
| BTC/USDT | 11 | 27.3 | -67.91 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+188.08 USDT** de um pnl total de **-19.87 USDT** → **-946.5%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| OP/USDT | 2023-01-20 14:00 | 2023-01-21 07:00 | 68.75 | +18.57% | stop_movel |
| SOL/USDT | 2023-10-30 06:00 | 2023-11-01 16:00 | 64.63 | +26.10% | stop_movel |
| SOL/USDT | 2023-12-20 12:00 | 2023-12-22 04:00 | 54.7 | +16.23% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2023-01 | 2 | 50.0 | 55.89 |
| 2023-02 | 4 | 25.0 | -15.23 |
| 2023-03 | 6 | 16.7 | -71.05 |
| 2023-04 | 4 | 75.0 | 48.94 |
| 2023-05 | 1 | 100.0 | 22.83 |
| 2023-06 | 1 | 0.0 | -22.86 |
| 2023-07 | 1 | 0.0 | -13.59 |
| 2023-09 | 1 | 0.0 | -3.99 |
| 2023-10 | 2 | 0.0 | -10.44 |
| 2023-11 | 9 | 22.2 | -70.91 |
| 2023-12 | 15 | 53.3 | 60.54 |

#### base_P2024 — `python backtest.py rompimento --inicio 2024-01-01 --fim 2024-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2024-01-01 a 2024-12-31: 1000 -> 917.91 USDT (-8.2%)
Operações: 77 | acertos: 40% | média: -0.16% | duração: 1.0h a 313.0h (média 54.2h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -19.1%
Comparação — só comprar BTC e segurar: +120.3%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 77 |
| % de acerto | 40.3% |
| média por operação | -0.16% (-1.07 USDT) |
| ganho médio | +26.54 USDT (+8.38%) |
| perda média | -19.67 USDT (-5.92%) |
| fator de lucro | 0.91 |
| soma de pnl | -82.09 USDT |
| pior queda do patrimônio | -19.1% |
| variação do BTC no período | +121.31% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| BNB/USDT | 6 | 83.3 | 199.86 |
| ADA/USDT | 2 | 50.0 | 84.46 |
| ZEC/USDT | 3 | 66.7 | 54.13 |
| ETH/USDT | 5 | 80.0 | 46.71 |
| XRP/USDT | 2 | 50.0 | 41.77 |
| BTC/USDT | 11 | 36.4 | 7.02 |
| ENA/USDT | 3 | 66.7 | -4.34 |
| NEAR/USDT | 5 | 20.0 | -26.94 |
| UNI/USDT | 4 | 25.0 | -29.93 |
| SUI/USDT | 7 | 71.4 | -33.36 |
| TAO/USDT | 1 | 0.0 | -50.16 |
| OP/USDT | 2 | 0.0 | -62.94 |
| PEPE/USDT | 5 | 20.0 | -72.47 |
| TRX/USDT | 9 | 11.1 | -75.86 |
| SOL/USDT | 7 | 28.6 | -78.67 |
| LINK/USDT | 5 | 20.0 | -81.37 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+272.84 USDT** de um pnl total de **-82.09 USDT** → **-332.4%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| BNB/USDT | 2024-03-06 07:00 | 2024-03-14 10:00 | 123.5 | +38.12% | stop_movel |
| ADA/USDT | 2024-11-20 06:00 | 2024-11-22 23:00 | 85.84 | +29.18% | stop_movel |
| XRP/USDT | 2024-12-01 15:00 | 2024-12-01 23:00 | 63.5 | +18.89% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024-01 | 6 | 16.7 | -88.24 |
| 2024-02 | 11 | 63.6 | 84.18 |
| 2024-03 | 17 | 29.4 | -62.25 |
| 2024-05 | 3 | 33.3 | -4.62 |
| 2024-06 | 1 | 100.0 | 27.32 |
| 2024-07 | 1 | 0.0 | -19.85 |
| 2024-08 | 3 | 33.3 | -4.62 |
| 2024-09 | 1 | 0.0 | -21.73 |
| 2024-10 | 4 | 0.0 | -57.2 |
| 2024-11 | 12 | 50.0 | 115.36 |
| 2024-12 | 18 | 50.0 | -50.45 |

#### base_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1360.73 USDT (+36.1%)
Operações: 39 | acertos: 54% | média: +2.43% | duração: 6.0h a 197.0h (média 52.1h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -15.1%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 39 |
| % de acerto | 53.8% |
| média por operação | +2.43% (+9.25 USDT) |
| ganho médio | +32.96 USDT (+8.41%) |
| perda média | -18.41 USDT (-4.55%) |
| fator de lucro | 2.09 |
| soma de pnl | +360.73 USDT |
| pior queda do patrimônio | -15.1% |
| variação do BTC no período | -6.33% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ZEC/USDT | 6 | 66.7 | 272.42 |
| BNB/USDT | 10 | 60.0 | 52.96 |
| ENA/USDT | 1 | 100.0 | 46.33 |
| ETH/USDT | 6 | 50.0 | 45.16 |
| BTC/USDT | 2 | 50.0 | 6.64 |
| NEAR/USDT | 1 | 100.0 | 4.2 |
| SUI/USDT | 1 | 100.0 | 3.79 |
| SOL/USDT | 4 | 25.0 | -13.54 |
| TRX/USDT | 6 | 33.3 | -23.78 |
| LINK/USDT | 2 | 50.0 | -33.45 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+359.73 USDT** de um pnl total de **+360.73 USDT** → **99.7%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ZEC/USDT | 2025-10-08 14:00 | 2025-10-10 03:00 | 153.44 | +38.45% | stop_movel |
| ZEC/USDT | 2025-11-05 15:00 | 2025-11-07 17:00 | 143.57 | +35.39% | stop_movel |
| ETH/USDT | 2025-07-11 02:00 | 2025-07-18 12:00 | 62.73 | +17.50% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 2 | 50.0 | -13.02 |
| 2025-05 | 2 | 50.0 | -4.04 |
| 2025-06 | 1 | 0.0 | -10.0 |
| 2025-07 | 10 | 50.0 | 55.03 |
| 2025-08 | 10 | 40.0 | -32.52 |
| 2025-09 | 6 | 66.7 | 82.45 |
| 2025-10 | 6 | 66.7 | 121.0 |
| 2025-11 | 2 | 100.0 | 161.82 |

#### base_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1030.65 USDT (+3.1%)
Operações: 28 | acertos: 43% | média: +0.42% | duração: 5.0h a 485.0h (média 77.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -12.7%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 28 |
| % de acerto | 42.9% |
| média por operação | +0.42% (+1.09 USDT) |
| ganho médio | +35.18 USDT (+8.96%) |
| perda média | -24.47 USDT (-5.98%) |
| fator de lucro | 1.08 |
| soma de pnl | +30.65 USDT |
| pior queda do patrimônio | -12.7% |
| variação do BTC no período | -32.26% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ZEC/USDT | 6 | 50.0 | 85.91 |
| UNI/USDT | 4 | 75.0 | 74.83 |
| ENA/USDT | 1 | 100.0 | 55.54 |
| SOL/USDT | 1 | 100.0 | 14.39 |
| BNB/USDT | 1 | 100.0 | 13.63 |
| TRX/USDT | 3 | 33.3 | 11.51 |
| ADA/USDT | 1 | 0.0 | -5.12 |
| BTC/USDT | 1 | 0.0 | -9.88 |
| OP/USDT | 1 | 0.0 | -12.4 |
| NEAR/USDT | 2 | 50.0 | -25.84 |
| ETH/USDT | 2 | 0.0 | -28.03 |
| LINK/USDT | 2 | 50.0 | -30.9 |
| PEPE/USDT | 1 | 0.0 | -49.58 |
| ONDO/USDT | 2 | 0.0 | -63.43 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+240.24 USDT** de um pnl total de **+30.65 USDT** → **783.8%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ZEC/USDT | 2026-08-21 02:00 | 2026-08-22 01:00 | 143.4 | +35.07% | stop_movel |
| ENA/USDT | 2026-09-24 21:00 | 2026-09-27 19:00 | 55.54 | +15.16% | stop_movel |
| UNI/USDT | 2026-09-17 13:00 | 2026-09-18 09:00 | 41.3 | +12.07% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-04 | 1 | 0.0 | -6.2 |
| 2026-05 | 3 | 33.3 | 10.15 |
| 2026-06 | 1 | 0.0 | -60.26 |
| 2026-08 | 4 | 50.0 | 103.55 |
| 2026-09 | 15 | 60.0 | 60.37 |
| 2026-10 | 4 | 0.0 | -76.97 |

### Teste `majors`

Modo: `rompimento` | mudança no `config.py`: base + universo_fixo com 11 majors em MODOS["rompimento"]

Conferência da troca (saída do script `trocar.py` + `conferir.py`):

```
OK  base: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),  ->  rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
OK  majors: 1 troca(s) alem da base
  -         fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
  +         fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
  +         universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
  +                        "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
  ok  rompimento = {'dias': 55, 'volume_min': 1.5, 'max_esticado': 0.03}
  ok  escada = {'fracao': 1.0, 'degraus': 1, 'distancia_atr': 2.0}
  ok  mare_longa = False
  ok  universo_fixo = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 'ADA/USDT', 'LINK/USDT', 'LTC/USDT', 'TRX/USDT', 'AVAX/USDT', 'DOT/USDT']
  ok  top_n = 20
  ok  taxa = 0.001
CONFERIDO: config.py esta certo para o teste majors (modo rompimento)
```

`diff config.py.base3 config.py`:

```diff
71a72,73
>         universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
>                        "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
```

#### majors_P2022 — `python backtest.py rompimento --inicio 2022-01-01 --fim 2022-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2022-01-01 a 2022-12-31: 1000 -> 1000.00 USDT (+0.0%)
Nenhuma operação: os filtros não deixaram entrar nesse período.
Pior queda do patrimônio no caminho: 0.0%
Comparação — só comprar BTC e segurar: -64.5%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

_nenhuma operação fechada no período_

**c) Por moeda**

_nenhuma operação fechada no período_

**d) Concentração nas 3 melhores operações**

_nenhuma operação fechada no período_

**e) Por mês de fechamento**

_nenhuma operação fechada no período_

#### majors_P2023 — `python backtest.py rompimento --inicio 2023-01-01 --fim 2023-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2023-01-01 a 2023-12-31: 1000 -> 745.27 USDT (-25.5%)
Operações: 48 | acertos: 27% | média: -1.34% | duração: 1.0h a 244.0h (média 51.7h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -25.5%
Comparação — só comprar BTC e segurar: +155.8%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 48 |
| % de acerto | 27.1% |
| média por operação | -1.34% (-5.31 USDT) |
| ganho médio | +21.22 USDT (+8.16%) |
| perda média | -15.16 USDT (-4.87%) |
| fator de lucro | 0.52 |
| soma de pnl | -254.73 USDT |
| pior queda do patrimônio | -25.5% |
| variação do BTC no período | +155.62% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| AVAX/USDT | 2 | 50.0 | 14.4 |
| ADA/USDT | 2 | 50.0 | -0.17 |
| SOL/USDT | 7 | 28.6 | -2.07 |
| TRX/USDT | 5 | 20.0 | -5.77 |
| BNB/USDT | 3 | 33.3 | -13.41 |
| ETH/USDT | 7 | 28.6 | -15.91 |
| XRP/USDT | 1 | 0.0 | -19.02 |
| LINK/USDT | 5 | 40.0 | -25.65 |
| DOT/USDT | 1 | 0.0 | -40.77 |
| BTC/USDT | 11 | 27.3 | -54.18 |
| LTC/USDT | 4 | 0.0 | -92.19 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+144.68 USDT** de um pnl total de **-254.73 USDT** → **-56.8%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| SOL/USDT | 2023-12-20 12:00 | 2023-12-22 04:00 | 54.28 | +16.23% | stop_movel |
| SOL/USDT | 2023-10-30 06:00 | 2023-11-01 16:00 | 53.77 | +26.10% | stop_movel |
| ETH/USDT | 2023-04-04 08:00 | 2023-04-14 12:00 | 36.63 | +10.48% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2023-01 | 3 | 0.0 | -69.64 |
| 2023-02 | 4 | 0.0 | -64.61 |
| 2023-03 | 6 | 16.7 | -59.11 |
| 2023-04 | 4 | 75.0 | 40.72 |
| 2023-05 | 1 | 100.0 | 18.99 |
| 2023-06 | 1 | 0.0 | -19.02 |
| 2023-07 | 1 | 0.0 | -11.31 |
| 2023-09 | 1 | 0.0 | -3.32 |
| 2023-10 | 2 | 0.0 | -8.68 |
| 2023-11 | 9 | 22.2 | -58.99 |
| 2023-12 | 16 | 37.5 | -19.75 |

#### majors_P2024 — `python backtest.py rompimento --inicio 2024-01-01 --fim 2024-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2024-01-01 a 2024-12-31: 1000 -> 1012.45 USDT (+1.2%)
Operações: 58 | acertos: 38% | média: +0.48% | duração: 1.0h a 313.0h (média 59.6h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -21.1%
Comparação — só comprar BTC e segurar: +120.3%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 58 |
| % de acerto | 37.9% |
| média por operação | +0.48% (+0.21 USDT) |
| ganho médio | +32.86 USDT (+9.52%) |
| perda média | -19.74 USDT (-5.05%) |
| fator de lucro | 1.02 |
| soma de pnl | +12.45 USDT |
| pior queda do patrimônio | -21.1% |
| variação do BTC no período | +121.31% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| BNB/USDT | 7 | 85.7 | 239.88 |
| ADA/USDT | 2 | 50.0 | 106.15 |
| XRP/USDT | 2 | 50.0 | 31.13 |
| ETH/USDT | 6 | 66.7 | 31.04 |
| BTC/USDT | 11 | 36.4 | 13.82 |
| DOT/USDT | 3 | 0.0 | -7.18 |
| LTC/USDT | 3 | 33.3 | -25.94 |
| SOL/USDT | 6 | 33.3 | -69.89 |
| TRX/USDT | 8 | 12.5 | -74.14 |
| LINK/USDT | 6 | 16.7 | -115.95 |
| AVAX/USDT | 4 | 25.0 | -116.46 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+303.24 USDT** de um pnl total de **+12.45 USDT** → **2436.4%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| BNB/USDT | 2024-03-06 07:00 | 2024-03-14 10:00 | 142.12 | +38.12% | stop_movel |
| ADA/USDT | 2024-11-20 06:00 | 2024-11-22 23:00 | 107.56 | +29.18% | stop_movel |
| XRP/USDT | 2024-12-01 15:00 | 2024-12-01 23:00 | 53.56 | +18.89% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024-01 | 5 | 20.0 | -48.2 |
| 2024-02 | 10 | 60.0 | 68.03 |
| 2024-03 | 14 | 28.6 | 5.0 |
| 2024-04 | 1 | 0.0 | -22.94 |
| 2024-06 | 1 | 100.0 | 29.46 |
| 2024-07 | 1 | 0.0 | -21.4 |
| 2024-08 | 2 | 0.0 | -47.9 |
| 2024-09 | 1 | 0.0 | -22.43 |
| 2024-10 | 2 | 0.0 | -7.61 |
| 2024-11 | 10 | 50.0 | 104.69 |
| 2024-12 | 11 | 45.5 | -24.26 |

#### majors_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1031.12 USDT (+3.1%)
Operações: 35 | acertos: 49% | média: +0.22% | duração: 6.0h a 197.0h (média 52.2h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -17.2%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 35 |
| % de acerto | 48.6% |
| média por operação | +0.22% (+0.89 USDT) |
| ganho médio | +19.37 USDT (+5.24%) |
| perda média | -16.56 USDT (-4.52%) |
| fator de lucro | 1.10 |
| soma de pnl | +31.12 USDT |
| pior queda do patrimônio | -17.2% |
| variação do BTC no período | -6.33% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ETH/USDT | 6 | 50.0 | 42.21 |
| BNB/USDT | 10 | 60.0 | 40.34 |
| AVAX/USDT | 3 | 66.7 | 24.3 |
| BTC/USDT | 2 | 50.0 | 6.62 |
| SOL/USDT | 4 | 25.0 | -8.51 |
| LTC/USDT | 2 | 50.0 | -11.71 |
| LINK/USDT | 2 | 50.0 | -29.3 |
| TRX/USDT | 6 | 33.3 | -32.83 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+139.40 USDT** de um pnl total de **+31.12 USDT** → **448.0%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ETH/USDT | 2025-07-11 02:00 | 2025-07-18 12:00 | 62.49 | +17.50% | stop_movel |
| SOL/USDT | 2025-09-09 03:00 | 2025-09-14 20:00 | 39.65 | +9.89% | stop_movel |
| AVAX/USDT | 2025-09-17 19:00 | 2025-09-19 03:00 | 37.26 | +7.46% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 1 | 0.0 | -16.75 |
| 2025-05 | 2 | 50.0 | -4.02 |
| 2025-06 | 1 | 0.0 | -9.96 |
| 2025-07 | 10 | 50.0 | 54.82 |
| 2025-08 | 10 | 30.0 | -98.41 |
| 2025-09 | 7 | 71.4 | 89.96 |
| 2025-10 | 4 | 75.0 | 15.47 |

#### majors_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 970.77 USDT (-2.9%)
Operações: 13 | acertos: 38% | média: -0.68% | duração: 8.0h a 485.0h (média 148.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -6.6%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 13 |
| % de acerto | 38.5% |
| média por operação | -0.68% (-2.25 USDT) |
| ganho médio | +14.69 USDT (+3.73%) |
| perda média | -12.84 USDT (-3.44%) |
| fator de lucro | 0.72 |
| soma de pnl | -29.23 USDT |
| pior queda do patrimônio | -6.6% |
| variação do BTC no período | -32.26% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| LTC/USDT | 1 | 100.0 | 20.73 |
| BNB/USDT | 1 | 100.0 | 12.84 |
| TRX/USDT | 3 | 33.3 | 11.48 |
| ADA/USDT | 1 | 0.0 | -4.02 |
| SOL/USDT | 2 | 50.0 | -6.91 |
| BTC/USDT | 1 | 0.0 | -8.68 |
| ETH/USDT | 2 | 0.0 | -25.79 |
| LINK/USDT | 2 | 50.0 | -28.88 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+56.55 USDT** de um pnl total de **-29.23 USDT** → **-193.5%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| TRX/USDT | 2026-05-03 02:00 | 2026-05-23 07:00 | 22.08 | +5.13% | stop_movel |
| LTC/USDT | 2026-09-23 23:00 | 2026-09-25 09:00 | 20.73 | +5.46% | stop_movel |
| SOL/USDT | 2026-09-18 11:00 | 2026-09-23 11:00 | 13.74 | +3.75% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-04 | 1 | 0.0 | -6.2 |
| 2026-05 | 2 | 50.0 | 17.68 |
| 2026-09 | 7 | 57.1 | -7.36 |
| 2026-10 | 3 | 0.0 | -33.35 |

### Teste `majors_mare`

Modo: `rompimento` | mudança no `config.py`: base + universo_fixo com 11 majors + mare_longa=True

Conferência da troca (saída do script `trocar.py` + `conferir.py`):

```
OK  base: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),  ->  rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
OK  majors_mare: 2 troca(s) alem da base
  -         fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
  +         fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
  +         universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
  +                        "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
  -         risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,
  +         risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=True,
  ok  rompimento = {'dias': 55, 'volume_min': 1.5, 'max_esticado': 0.03}
  ok  escada = {'fracao': 1.0, 'degraus': 1, 'distancia_atr': 2.0}
  ok  mare_longa = True
  ok  universo_fixo = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 'ADA/USDT', 'LINK/USDT', 'LTC/USDT', 'TRX/USDT', 'AVAX/USDT', 'DOT/USDT']
  ok  top_n = 20
  ok  taxa = 0.001
CONFERIDO: config.py esta certo para o teste majors_mare (modo rompimento)
```

`diff config.py.base3 config.py`:

```diff
71a72,73
>         universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
>                        "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
75c77
<         risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,
---
>         risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=True,
```

#### majors_mare_P2022 — `python backtest.py rompimento --inicio 2022-01-01 --fim 2022-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2022-01-01 a 2022-12-31: 1000 -> 1000.00 USDT (+0.0%)
Nenhuma operação: os filtros não deixaram entrar nesse período.
Pior queda do patrimônio no caminho: 0.0%
Comparação — só comprar BTC e segurar: -64.5%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

_nenhuma operação fechada no período_

**c) Por moeda**

_nenhuma operação fechada no período_

**d) Concentração nas 3 melhores operações**

_nenhuma operação fechada no período_

**e) Por mês de fechamento**

_nenhuma operação fechada no período_

#### majors_mare_P2023 — `python backtest.py rompimento --inicio 2023-01-01 --fim 2023-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2023-01-01 a 2023-12-31: 1000 -> 774.06 USDT (-22.6%)
Operações: 44 | acertos: 30% | média: -1.21% | duração: 1.0h a 244.0h (média 55.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -23.3%
Comparação — só comprar BTC e segurar: +155.8%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 44 |
| % de acerto | 29.5% |
| média por operação | -1.21% (-5.13 USDT) |
| ganho médio | +21.95 USDT (+8.16%) |
| perda média | -16.49 USDT (-5.14%) |
| fator de lucro | 0.56 |
| soma de pnl | -225.94 USDT |
| pior queda do patrimônio | -23.3% |
| variação do BTC no período | +155.62% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| AVAX/USDT | 2 | 50.0 | 14.96 |
| TRX/USDT | 2 | 50.0 | 6.38 |
| ADA/USDT | 2 | 50.0 | -0.18 |
| SOL/USDT | 7 | 28.6 | -2.15 |
| BNB/USDT | 3 | 33.3 | -13.57 |
| ETH/USDT | 7 | 28.6 | -16.45 |
| XRP/USDT | 1 | 0.0 | -19.47 |
| LINK/USDT | 5 | 40.0 | -26.72 |
| DOT/USDT | 1 | 0.0 | -42.35 |
| BTC/USDT | 11 | 27.3 | -55.73 |
| LTC/USDT | 3 | 0.0 | -70.66 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+149.72 USDT** de um pnl total de **-225.94 USDT** → **-66.3%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| SOL/USDT | 2023-12-20 12:00 | 2023-12-22 04:00 | 56.38 | +16.23% | stop_movel |
| SOL/USDT | 2023-10-30 06:00 | 2023-11-01 16:00 | 55.84 | +26.10% | stop_movel |
| ETH/USDT | 2023-04-04 08:00 | 2023-04-14 12:00 | 37.5 | +10.48% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2023-01 | 2 | 0.0 | -47.58 |
| 2023-02 | 4 | 0.0 | -66.15 |
| 2023-03 | 6 | 16.7 | -60.51 |
| 2023-04 | 4 | 75.0 | 41.68 |
| 2023-05 | 1 | 100.0 | 19.44 |
| 2023-06 | 1 | 0.0 | -19.47 |
| 2023-07 | 1 | 0.0 | -11.57 |
| 2023-11 | 9 | 22.2 | -61.27 |
| 2023-12 | 16 | 37.5 | -20.51 |

Maré longa liberada em 80.3% dos dias do período (293 de 365 dias; 0 sem leitura).

#### majors_mare_P2024 — `python backtest.py rompimento --inicio 2024-01-01 --fim 2024-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2024-01-01 a 2024-12-31: 1000 -> 1043.61 USDT (+4.4%)
Operações: 57 | acertos: 39% | média: +0.61% | duração: 1.0h a 313.0h (média 60.4h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -18.6%
Comparação — só comprar BTC e segurar: +120.3%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 57 |
| % de acerto | 38.6% |
| média por operação | +0.61% (+0.77 USDT) |
| ganho médio | +33.35 USDT (+9.52%) |
| perda média | -19.72 USDT (-4.99%) |
| fator de lucro | 1.06 |
| soma de pnl | +43.61 USDT |
| pior queda do patrimônio | -18.6% |
| variação do BTC no período | +121.31% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| BNB/USDT | 7 | 85.7 | 240.55 |
| ADA/USDT | 2 | 50.0 | 109.46 |
| XRP/USDT | 2 | 50.0 | 32.08 |
| ETH/USDT | 6 | 66.7 | 30.34 |
| BTC/USDT | 11 | 36.4 | 14.67 |
| DOT/USDT | 3 | 0.0 | -7.18 |
| LTC/USDT | 3 | 33.3 | -26.04 |
| TRX/USDT | 7 | 14.3 | -45.41 |
| SOL/USDT | 6 | 33.3 | -69.28 |
| AVAX/USDT | 4 | 25.0 | -117.5 |
| LINK/USDT | 6 | 16.7 | -118.1 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+308.20 USDT** de um pnl total de **+43.61 USDT** → **706.8%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| BNB/USDT | 2024-03-06 07:00 | 2024-03-14 10:00 | 142.12 | +38.12% | stop_movel |
| ADA/USDT | 2024-11-20 06:00 | 2024-11-22 23:00 | 110.88 | +29.18% | stop_movel |
| XRP/USDT | 2024-12-01 15:00 | 2024-12-01 23:00 | 55.2 | +18.89% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2024-01 | 5 | 20.0 | -48.2 |
| 2024-02 | 10 | 60.0 | 68.03 |
| 2024-03 | 14 | 28.6 | 5.0 |
| 2024-04 | 1 | 0.0 | -22.94 |
| 2024-06 | 1 | 100.0 | 29.46 |
| 2024-07 | 1 | 0.0 | -21.4 |
| 2024-08 | 1 | 0.0 | -18.29 |
| 2024-09 | 1 | 0.0 | -23.12 |
| 2024-10 | 2 | 0.0 | -7.84 |
| 2024-11 | 10 | 50.0 | 107.92 |
| 2024-12 | 11 | 45.5 | -25.01 |

Maré longa liberada em 80.1% dos dias do período (293 de 366 dias; 0 sem leitura).

#### majors_mare_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1031.12 USDT (+3.1%)
Operações: 35 | acertos: 49% | média: +0.22% | duração: 6.0h a 197.0h (média 52.2h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -17.2%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 35 |
| % de acerto | 48.6% |
| média por operação | +0.22% (+0.89 USDT) |
| ganho médio | +19.37 USDT (+5.24%) |
| perda média | -16.56 USDT (-4.52%) |
| fator de lucro | 1.10 |
| soma de pnl | +31.12 USDT |
| pior queda do patrimônio | -17.2% |
| variação do BTC no período | -6.33% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ETH/USDT | 6 | 50.0 | 42.21 |
| BNB/USDT | 10 | 60.0 | 40.34 |
| AVAX/USDT | 3 | 66.7 | 24.3 |
| BTC/USDT | 2 | 50.0 | 6.62 |
| SOL/USDT | 4 | 25.0 | -8.51 |
| LTC/USDT | 2 | 50.0 | -11.71 |
| LINK/USDT | 2 | 50.0 | -29.3 |
| TRX/USDT | 6 | 33.3 | -32.83 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+139.40 USDT** de um pnl total de **+31.12 USDT** → **448.0%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ETH/USDT | 2025-07-11 02:00 | 2025-07-18 12:00 | 62.49 | +17.50% | stop_movel |
| SOL/USDT | 2025-09-09 03:00 | 2025-09-14 20:00 | 39.65 | +9.89% | stop_movel |
| AVAX/USDT | 2025-09-17 19:00 | 2025-09-19 03:00 | 37.26 | +7.46% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 1 | 0.0 | -16.75 |
| 2025-05 | 2 | 50.0 | -4.02 |
| 2025-06 | 1 | 0.0 | -9.96 |
| 2025-07 | 10 | 50.0 | 54.82 |
| 2025-08 | 10 | 30.0 | -98.41 |
| 2025-09 | 7 | 71.4 | 89.96 |
| 2025-10 | 4 | 75.0 | 15.47 |

Maré longa liberada em 73.4% dos dias do período (268 de 365 dias; 0 sem leitura).

#### majors_mare_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 959.76 USDT (-4.0%)
Operações: 10 | acertos: 40% | média: -1.13% | duração: 8.0h a 415.0h (média 113.4h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -6.6%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 10 |
| % de acerto | 40.0% |
| média por operação | -1.13% (-4.02 USDT) |
| ganho médio | +12.70 USDT (+3.38%) |
| perda média | -15.18 USDT (-4.14%) |
| fator de lucro | 0.56 |
| soma de pnl | -40.24 USDT |
| pior queda do patrimônio | -6.6% |
| variação do BTC no período | -32.26% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| LTC/USDT | 1 | 100.0 | 20.49 |
| BNB/USDT | 1 | 100.0 | 12.7 |
| ADA/USDT | 1 | 0.0 | -3.97 |
| SOL/USDT | 2 | 50.0 | -6.83 |
| BTC/USDT | 1 | 0.0 | -8.59 |
| ETH/USDT | 2 | 0.0 | -25.49 |
| LINK/USDT | 2 | 50.0 | -28.55 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+46.77 USDT** de um pnl total de **-40.24 USDT** → **-116.2%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| LTC/USDT | 2026-09-23 23:00 | 2026-09-25 09:00 | 20.49 | +5.46% | stop_movel |
| SOL/USDT | 2026-09-18 11:00 | 2026-09-23 11:00 | 13.58 | +3.75% | stop_movel |
| BNB/USDT | 2026-09-05 04:00 | 2026-09-05 23:00 | 12.7 | +2.93% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-09 | 7 | 57.1 | -7.27 |
| 2026-10 | 3 | 0.0 | -32.97 |

Maré longa liberada em 25.6% dos dias do período (85 de 332 dias; 0 sem leitura).

### Teste `base_taxa2`

Modo: `rompimento` | mudança no `config.py`: base + C["taxa"]=0.002 (custo dobrado), universo padrão

Conferência da troca (saída do script `trocar.py` + `conferir.py`):

```
OK  base: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),  ->  rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
OK  base_taxa2: 1 troca(s) alem da base
  -     "taxa": 0.001,                 # 0,1% por compra/venda
  +     "taxa": 0.002,                 # 0,2% por compra/venda (custo dobrado: escorregao de preco)
  ok  rompimento = {'dias': 55, 'volume_min': 1.5, 'max_esticado': 0.03}
  ok  escada = {'fracao': 1.0, 'degraus': 1, 'distancia_atr': 2.0}
  ok  mare_longa = False
  ok  universo_fixo = None
  ok  top_n = 20
  ok  taxa = 0.002
CONFERIDO: config.py esta certo para o teste base_taxa2 (modo rompimento)
```

`diff config.py.base3 config.py`:

```diff
7c7
<     "taxa": 0.001,                 # 0,1% por compra/venda
---
>     "taxa": 0.002,                 # 0,2% por compra/venda (custo dobrado: escorregao de preco)
```

#### base_taxa2_DEV — `python backtest.py rompimento --inicio 2025-01-01 --fim 2025-12-31`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2025-01-01 a 2025-12-31: 1000 -> 1321.79 USDT (+32.2%)
Operações: 39 | acertos: 54% | média: +2.23% | duração: 6.0h a 197.0h (média 52.1h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -15.5%
Comparação — só comprar BTC e segurar: -7.2%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 39 |
| % de acerto | 53.8% |
| média por operação | +2.23% (+8.25 USDT) |
| ganho médio | +31.51 USDT (+8.19%) |
| perda média | -18.88 USDT (-4.74%) |
| fator de lucro | 1.95 |
| soma de pnl | +321.79 USDT |
| pior queda do patrimônio | -15.5% |
| variação do BTC no período | -6.33% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ZEC/USDT | 6 | 66.7 | 259.91 |
| ENA/USDT | 1 | 100.0 | 44.99 |
| BNB/USDT | 10 | 60.0 | 43.65 |
| ETH/USDT | 6 | 50.0 | 40.32 |
| BTC/USDT | 2 | 50.0 | 4.91 |
| NEAR/USDT | 1 | 100.0 | 3.65 |
| SUI/USDT | 1 | 100.0 | 3.28 |
| SOL/USDT | 4 | 25.0 | -16.75 |
| TRX/USDT | 6 | 33.3 | -27.96 |
| LINK/USDT | 2 | 50.0 | -34.21 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+348.71 USDT** de um pnl total de **+321.79 USDT** → **108.4%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ZEC/USDT | 2025-10-08 14:00 | 2025-10-10 03:00 | 148.55 | +38.17% | stop_movel |
| ZEC/USDT | 2025-11-05 15:00 | 2025-11-07 17:00 | 138.51 | +35.12% | stop_movel |
| ETH/USDT | 2025-07-11 02:00 | 2025-07-18 12:00 | 61.65 | +17.27% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2025-01 | 2 | 50.0 | -14.24 |
| 2025-05 | 2 | 50.0 | -5.66 |
| 2025-06 | 1 | 0.0 | -10.8 |
| 2025-07 | 10 | 50.0 | 46.94 |
| 2025-08 | 10 | 40.0 | -38.96 |
| 2025-09 | 6 | 66.7 | 76.58 |
| 2025-10 | 6 | 66.7 | 112.59 |
| 2025-11 | 2 | 100.0 | 155.35 |

#### base_taxa2_VAL — `python backtest.py rompimento --inicio 2026-01-01 --fim 2026-11-28`

**a) Resumo impresso pelo backtest (cópia literal)**

```
[rompimento] 2026-01-01 a 2026-11-28: 1000 -> 1009.43 USDT (+0.9%)
Operações: 28 | acertos: 43% | média: +0.22% | duração: 5.0h a 485.0h (média 77.0h)
Escada: média de 1.0 degraus | 100% chegaram a 100% | investido em média 100% do reservado
Pior queda do patrimônio no caminho: -13.0%
Comparação — só comprar BTC e segurar: -32.4%
Detalhes: backtest_rompimento.csv | treino: treino_backtest_rompimento.txt (notícias, geopolítica e fundamentos não têm histórico)
```

**b) Métricas**

| métrica | valor |
|---|---|
| nº de operações | 28 |
| % de acerto | 42.9% |
| média por operação | +0.22% (+0.34 USDT) |
| ganho médio | +34.03 USDT (+8.74%) |
| perda média | -24.94 USDT (-6.17%) |
| fator de lucro | 1.02 |
| soma de pnl | +9.43 USDT |
| pior queda do patrimônio | -13.0% |
| variação do BTC no período | -32.26% |

**c) Por moeda (ordenada por soma de pnl)**

| moeda | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| ZEC/USDT | 6 | 50.0 | 81.04 |
| UNI/USDT | 4 | 75.0 | 70.53 |
| ENA/USDT | 1 | 100.0 | 53.8 |
| SOL/USDT | 1 | 100.0 | 13.4 |
| BNB/USDT | 1 | 100.0 | 12.57 |
| TRX/USDT | 3 | 33.3 | 9.03 |
| ADA/USDT | 1 | 0.0 | -5.76 |
| BTC/USDT | 1 | 0.0 | -10.39 |
| OP/USDT | 1 | 0.0 | -12.85 |
| NEAR/USDT | 2 | 50.0 | -27.57 |
| ETH/USDT | 2 | 0.0 | -28.98 |
| LINK/USDT | 2 | 50.0 | -32.26 |
| PEPE/USDT | 1 | 0.0 | -49.29 |
| ONDO/USDT | 2 | 0.0 | -63.84 |

**d) Concentração nas 3 melhores operações**

Soma das 3 melhores: **+235.61 USDT** de um pnl total de **+9.43 USDT** → **2498.1%** do total.

| moeda | abriu | fechou | pnl | lucro % | motivo |
|---|---|---|---|---|---|
| ZEC/USDT | 2026-08-21 02:00 | 2026-08-22 01:00 | 141.76 | +34.80% | stop_movel |
| ENA/USDT | 2026-09-24 21:00 | 2026-09-27 19:00 | 53.8 | +14.93% | stop_movel |
| UNI/USDT | 2026-09-17 13:00 | 2026-09-18 09:00 | 40.04 | +11.84% | stop_movel |

**e) Por mês de fechamento**

| mês | nº de operações | % de acerto | soma de pnl |
|---|---|---|---|
| 2026-04 | 1 | 0.0 | -7.02 |
| 2026-05 | 3 | 33.3 | 8.02 |
| 2026-06 | 1 | 0.0 | -60.83 |
| 2026-08 | 4 | 50.0 | 99.53 |
| 2026-09 | 15 | 60.0 | 48.02 |
| 2026-10 | 4 | 0.0 | -78.28 |

## 5. Erros

Nenhum erro: as 17 execuções terminaram com código de saída 0.

Observação (não é erro) — execuções que não fecharam nenhuma operação (código de saída 0), e por isso não geraram `backtest_rompimento.csv` nem `treino_backtest_rompimento.txt`:

```
majors_P2022: backtest_rompimento.csv nao foi gerado
majors_P2022: treino_backtest_rompimento.txt nao foi gerado (nenhuma operacao?)
majors_mare_P2022: backtest_rompimento.csv nao foi gerado
majors_mare_P2022: treino_backtest_rompimento.txt nao foi gerado (nenhuma operacao?)
```

