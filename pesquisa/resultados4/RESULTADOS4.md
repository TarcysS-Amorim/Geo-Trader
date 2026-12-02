# Resultados 4 — simulador de longo prazo (velas diárias)

Gerado em: **2026-11-29 23:00:59**  
ccxt: **4.5.92** | pandas: **2.3.3** | numpy: **2.4.4** | python: **3.13.17**  
Simulador: `longo_prazo.py` (separado do bot; não importa `config.py`, `motor.py` nem `tecnica.py`)  
Máquina: NixOS, tudo rodado dentro do `nix-shell` do projeto (`~/cripto_bot`)

## 1. Regras do motor

- Velas **diárias** da Binance via ccxt, baixadas desde **2021-01-01** (aquecimento das médias de 200 dias).
- O sinal é calculado com o **fechamento do dia D**; a ordem executa na **abertura do dia D+1**.
- Na abertura de um dia a ordem de execução é: aportes → vendas → compras.
- Taxa de **0,1%** em toda compra e em toda venda.
- Caixa parado em USDT rende **0**.
- Medo/ganância: histórico do alternative.me (`contexto.fng_historico`), lido sempre até o dia D.
- *Pior queda do patrimônio* = maior recuo da curva de patrimônio em relação ao próprio topo até ali; nas estratégias de aporte o topo também sobe conforme o dinheiro entra.
- *Retorno sobre o aportado* = valor final ÷ total aportado − 1.

### Períodos

| período | de | até |
|---|---|---|
| P2022 | 2022-01-01 | 2022-12-31 |
| P2023 | 2023-01-01 | 2023-12-31 |
| P2024 | 2024-01-01 | 2024-12-31 |
| P2025 | 2025-01-01 | 2025-12-31 |
| P2026 | 2026-01-01 | 2026-11-28 |
| TOTAL | 2022-01-01 | 2026-11-28 |

### Estratégias

- **R1 `comprar_segurar`** — 1000 USDT na abertura do primeiro dia do período, metade em BTC e metade em ETH. Nunca mais mexe.
- **R2 `aporte_semanal`** — 20 USDT na abertura de toda segunda-feira, metade em BTC e metade em ETH. Nunca vende.
- **H1 `aporte_medo`** — Igual à R2, mas o aporte da segunda vira 40 USDT quando o medo/ganância do domingo anterior (o fechamento do dia D que gera a ordem) for 25 ou menos; senão, 20 USDT.
- **H2 `tendencia200`** — Começa com 1000 USDT, 500 no bolso do BTC e 500 no do ETH (os bolsos não se misturam). Em cada bolso: comprado enquanto o fechamento está ACIMA da média simples de 200 dias, em USDT enquanto está abaixo. Entra com todo o caixa do bolso.
- **H3 `aporte_tendencia`** — 20 USDT toda segunda, 10 pro bolso do BTC e 10 pro do ETH. A parte de cada moeda só é comprada se ela estiver acima da média de 200 dias; senão fica em USDT no bolso dela. Quando volta pra cima da média, compra com TODO o USDT guardado do bolso; quando cai abaixo, vende tudo da moeda e volta a guardar.
- **S1 `tartaruga`** — Universo fixo de 11 majors, começa com 1000 USDT, no máximo 4 posições, cada uma com 25% do patrimônio marcado no fechamento do dia do sinal. COMPRA quando o fechamento passa da maior máxima dos 50 dias anteriores E está acima da média de 200 dias. VENDE quando o fechamento cai abaixo da menor mínima dos 20 dias anteriores. Mais sinais que vagas: escolhe as de maior alta em 50 dias.
- **S2 `tartaruga_atr`** — Igual à S1 na compra. A VENDA passa a ser por trilha: sai quando o fechamento cai mais que 3x o ATR(14) diário abaixo do MAIOR FECHAMENTO desde a compra.

Universo das S1/S2: `BTC/USDT`, `ETH/USDT`, `BNB/USDT`, `SOL/USDT`, `XRP/USDT`, `ADA/USDT`, `LINK/USDT`, `LTC/USDT`, `TRX/USDT`, `AVAX/USDT`, `DOT/USDT`

## 2. Tabela-resumo (retorno sobre o aportado / pior queda do patrimônio)

| estratégia | P2022 | P2023 | P2024 | P2025 | P2026 | TOTAL |
|---|---|---|---|---|---|---|
| R1 comprar_segurar | -65.9% / -68.9% | +123.0% / -21.8% | +83.6% / -35.4% | -8.7% / -42.8% | -38.5% / -46.4% | -13.4% / -68.9% |
| R2 aporte_semanal | -32.5% / -39.9% | +41.6% / -11.2% | +31.3% / -20.6% | -3.4% / -29.5% | -20.7% / -26.7% | +7.3% / -53.5% |
| H1 aporte_medo | -31.5% / -37.6% | +42.9% / -11.2% | +31.3% / -20.6% | -3.8% / -25.5% | -19.1% / -28.5% | +10.2% / -51.3% |
| H2 tendencia200 | -8.1% / -9.9% | +72.0% / -19.6% | +65.1% / -25.2% | -9.9% / -29.9% | -1.4% / -20.5% | +136.5% / -30.3% |
| H3 aporte_tendencia | -0.6% / -7.7% | +31.0% / -11.2% | +19.0% / -14.6% | -5.3% / -21.3% | -4.2% / -9.8% | +48.5% / -27.3% |
| S1 tartaruga | -21.3% / -26.2% | +65.2% / -33.5% | +7.6% / -43.6% | -29.9% / -30.7% | -9.6% / -20.4% | -18.7% / -54.3% |
| S2 tartaruga_atr | -27.5% / -27.8% | +78.1% / -29.2% | +18.0% / -38.1% | -10.1% / -18.0% | +6.6% / -11.1% | +38.1% / -39.4% |

### BTC/USDT em cada período (fechamento do último dia ÷ abertura do primeiro)

| período | de | até | variação do BTC |
|---|---|---|---|
| P2022 | 2022-01-01 | 2022-12-31 | -64.2% |
| P2023 | 2023-01-01 | 2023-12-31 | +155.6% |
| P2024 | 2024-01-01 | 2024-12-31 | +121.3% |
| P2025 | 2025-01-01 | 2025-12-31 | -6.3% |
| P2026 | 2026-01-01 | 2026-11-28 | -32.3% |
| TOTAL | 2022-01-01 | 2026-11-28 | +28.5% |

## 3. Cada estratégia

### R1 `comprar_segurar`

1000 USDT na abertura do primeiro dia do período, metade em BTC e metade em ETH. Nunca mais mexe.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1000.00 | 341.31 | -65.9% | -68.9% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | -64.2% |
| P2023 | 1000.00 | 2229.71 | +123.0% | -21.8% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | +155.6% |
| P2024 | 1000.00 | 1836.06 | +83.6% | -35.4% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | +121.3% |
| P2025 | 1000.00 | 912.57 | -8.7% | -42.8% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | -6.3% |
| P2026 | 1000.00 | 615.27 | -38.5% | -46.4% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | -32.3% |
| TOTAL | 1000.00 | 865.53 | -13.4% | -68.9% | 100.0% | 100.0% | 1 | 2 | 0 | 0 | 2 | +28.5% |

### R2 `aporte_semanal`

20 USDT na abertura de toda segunda-feira, metade em BTC e metade em ETH. Nunca vende.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1040.00 | 702.04 | -32.5% | -39.9% | 99.5% | 100.0% | 52 | 104 | 0 | 0 | 2 | -64.2% |
| P2023 | 1040.00 | 1472.71 | +41.6% | -11.2% | 99.7% | 100.0% | 52 | 104 | 0 | 0 | 2 | +155.6% |
| P2024 | 1060.00 | 1392.08 | +31.3% | -20.6% | 100.0% | 100.0% | 53 | 106 | 0 | 0 | 2 | +121.3% |
| P2025 | 1040.00 | 1004.66 | -3.4% | -29.5% | 98.6% | 100.0% | 52 | 104 | 0 | 0 | 2 | -6.3% |
| P2026 | 940.00 | 745.63 | -20.7% | -26.7% | 98.8% | 100.0% | 47 | 94 | 0 | 0 | 2 | -32.3% |
| TOTAL | 5120.00 | 5492.23 | +7.3% | -53.5% | 99.9% | 100.0% | 256 | 512 | 0 | 0 | 2 | +28.5% |

### H1 `aporte_medo`

Igual à R2, mas o aporte da segunda vira 40 USDT quando o medo/ganância do domingo anterior (o fechamento do dia D que gera a ordem) for 25 ou menos; senão, 20 USDT.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1560.00 | 1068.00 | -31.5% | -37.6% | 99.5% | 100.0% | 52 | 104 | 0 | 0 | 2 | -64.2% |
| P2023 | 1060.00 | 1515.04 | +42.9% | -11.2% | 99.7% | 100.0% | 52 | 104 | 0 | 0 | 2 | +155.6% |
| P2024 | 1060.00 | 1392.08 | +31.3% | -20.6% | 100.0% | 100.0% | 53 | 106 | 0 | 0 | 2 | +121.3% |
| P2025 | 1200.00 | 1154.42 | -3.8% | -25.5% | 98.6% | 100.0% | 52 | 104 | 0 | 0 | 2 | -6.3% |
| P2026 | 1360.00 | 1100.89 | -19.1% | -28.5% | 98.8% | 100.0% | 47 | 94 | 0 | 0 | 2 | -32.3% |
| TOTAL | 6240.00 | 6876.59 | +10.2% | -51.3% | 99.9% | 100.0% | 256 | 512 | 0 | 0 | 2 | +28.5% |

### H2 `tendencia200`

Começa com 1000 USDT, 500 no bolso do BTC e 500 no do ETH (os bolsos não se misturam). Em cada bolso: comprado enquanto o fechamento está ACIMA da média simples de 200 dias, em USDT enquanto está abaixo. Entra com todo o caixa do bolso.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1000.00 | 919.18 | -8.1% | -9.9% | 2.5% | 1.2% | 2 | 2 | 2 | 2 | 0 | -64.2% |
| P2023 | 1000.00 | 1719.84 | +72.0% | -19.6% | 80.5% | 79.0% | 2 | 6 | 4 | 4 | 2 | +155.6% |
| P2024 | 1000.00 | 1651.27 | +65.1% | -25.2% | 80.3% | 75.3% | 2 | 10 | 8 | 8 | 2 | +121.3% |
| P2025 | 1000.00 | 901.42 | -9.9% | -29.9% | 75.9% | 59.7% | 2 | 16 | 16 | 16 | 0 | -6.3% |
| P2026 | 1000.00 | 985.53 | -1.4% | -20.5% | 25.6% | 25.0% | 2 | 2 | 2 | 2 | 0 | -32.3% |
| TOTAL | 1000.00 | 2364.64 | +136.5% | -30.3% | 53.5% | 49.6% | 2 | 32 | 32 | 32 | 0 | +28.5% |

### H3 `aporte_tendencia`

20 USDT toda segunda, 10 pro bolso do BTC e 10 pro do ETH. A parte de cada moeda só é comprada se ela estiver acima da média de 200 dias; senão fica em USDT no bolso dela. Quando volta pra cima da média, compra com TODO o USDT guardado do bolso; quando cai abaixo, vende tudo da moeda e volta a guardar.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1040.00 | 1033.56 | -0.6% | -7.7% | 1.9% | 0.9% | 104 | 2 | 2 | 2 | 0 | -64.2% |
| P2023 | 1040.00 | 1362.87 | +31.0% | -11.2% | 80.5% | 79.2% | 104 | 86 | 4 | 4 | 2 | +155.6% |
| P2024 | 1060.00 | 1261.08 | +19.0% | -14.6% | 80.3% | 75.3% | 106 | 89 | 8 | 8 | 2 | +121.3% |
| P2025 | 1040.00 | 984.85 | -5.3% | -21.3% | 74.5% | 58.6% | 104 | 72 | 16 | 16 | 0 | -6.3% |
| P2026 | 940.00 | 900.91 | -4.2% | -9.8% | 25.6% | 25.3% | 94 | 25 | 2 | 2 | 0 | -32.3% |
| TOTAL | 5120.00 | 7601.90 | +48.5% | -27.3% | 53.4% | 49.1% | 512 | 274 | 32 | 32 | 0 | +28.5% |

### S1 `tartaruga`

Universo fixo de 11 majors, começa com 1000 USDT, no máximo 4 posições, cada uma com 25% do patrimônio marcado no fechamento do dia do sinal. COMPRA quando o fechamento passa da maior máxima dos 50 dias anteriores E está acima da média de 200 dias. VENDE quando o fechamento cai abaixo da menor mínima dos 20 dias anteriores. Mais sinais que vagas: escolhe as de maior alta em 50 dias.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período | % de acerto | fator de lucro | soma de pnl | duração média (dias) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1000.00 | 787.41 | -21.3% | -26.2% | 34.2% | 11.2% | 1 | 5 | 5 | 5 | 0 | -64.2% | 0.0% | 0.00 | -212.59 | 31 |
| P2023 | 1000.00 | 1652.31 | +65.2% | -33.5% | 76.2% | 62.8% | 1 | 19 | 15 | 15 | 4 | +155.6% | 20.0% | 0.19 | -213.12 | 39 |
| P2024 | 1000.00 | 1076.10 | +7.6% | -43.6% | 93.7% | 65.2% | 1 | 19 | 16 | 16 | 3 | +121.3% | 37.5% | 0.42 | -232.36 | 39 |
| P2025 | 1000.00 | 700.88 | -29.9% | -30.7% | 72.1% | 41.0% | 1 | 16 | 16 | 16 | 0 | -6.3% | 31.2% | 0.30 | -299.12 | 37 |
| P2026 | 1000.00 | 904.32 | -9.6% | -20.4% | 51.8% | 29.4% | 1 | 11 | 11 | 11 | 0 | -32.3% | 27.3% | 0.51 | -95.68 | 35 |
| TOTAL | 1000.00 | 813.16 | -18.7% | -54.3% | 66.8% | 44.3% | 1 | 67 | 67 | 67 | 0 | +28.5% | 34.3% | 0.88 | -186.84 | 47 |

#### Operações por moeda — S1

**P2022**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| LTC/USDT | 1 | 0.0 | -5.38 |
| BNB/USDT | 1 | 0.0 | -38.81 |
| XRP/USDT | 1 | 0.0 | -38.94 |
| LINK/USDT | 1 | 0.0 | -64.08 |
| TRX/USDT | 1 | 0.0 | -65.38 |

**P2023**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| ETH/USDT | 2 | 50.0 | 11.08 |
| TRX/USDT | 2 | 50.0 | 9.06 |
| BNB/USDT | 1 | 0.0 | -18.31 |
| BTC/USDT | 4 | 25.0 | -29.14 |
| SOL/USDT | 1 | 0.0 | -29.56 |
| ADA/USDT | 1 | 0.0 | -51.27 |
| LTC/USDT | 2 | 0.0 | -51.5 |
| XRP/USDT | 2 | 0.0 | -53.48 |

**P2024**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| ETH/USDT | 2 | 50.0 | 35.24 |
| TRX/USDT | 3 | 66.7 | 20.31 |
| BTC/USDT | 2 | 50.0 | 8.67 |
| BNB/USDT | 2 | 50.0 | 4.37 |
| SOL/USDT | 2 | 50.0 | -51.31 |
| XRP/USDT | 2 | 0.0 | -73.3 |
| LINK/USDT | 2 | 0.0 | -87.17 |
| LTC/USDT | 1 | 0.0 | -89.16 |

**P2025**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| ETH/USDT | 2 | 50.0 | 41.33 |
| TRX/USDT | 2 | 100.0 | 25.24 |
| BTC/USDT | 2 | 50.0 | 5.34 |
| LINK/USDT | 1 | 0.0 | -2.8 |
| BNB/USDT | 2 | 0.0 | -29.61 |
| AVAX/USDT | 1 | 0.0 | -66.74 |
| XRP/USDT | 2 | 50.0 | -74.01 |
| LTC/USDT | 2 | 0.0 | -81.31 |
| SOL/USDT | 2 | 0.0 | -116.56 |

**P2026**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| LINK/USDT | 1 | 100.0 | 50.78 |
| BTC/USDT | 1 | 100.0 | 20.52 |
| ETH/USDT | 1 | 0.0 | -0.47 |
| AVAX/USDT | 1 | 0.0 | -25.88 |
| TRX/USDT | 4 | 25.0 | -35.57 |
| SOL/USDT | 1 | 0.0 | -40.7 |
| BNB/USDT | 2 | 0.0 | -64.37 |

**TOTAL**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| BTC/USDT | 10 | 60.0 | 190.07 |
| TRX/USDT | 13 | 53.8 | 161.07 |
| SOL/USDT | 7 | 28.6 | 90.13 |
| ETH/USDT | 7 | 42.9 | 81.75 |
| LINK/USDT | 5 | 40.0 | 47.12 |
| ADA/USDT | 1 | 0.0 | -40.37 |
| AVAX/USDT | 2 | 0.0 | -108.89 |
| BNB/USDT | 8 | 12.5 | -149.29 |
| LTC/USDT | 7 | 14.3 | -185.07 |
| XRP/USDT | 7 | 14.3 | -273.35 |

### S2 `tartaruga_atr`

Igual à S1 na compra. A VENDA passa a ser por trilha: sai quando o fechamento cai mais que 3x o ATR(14) diário abaixo do MAIOR FECHAMENTO desde a compra.

| período | total aportado | valor final | retorno s/ aportado | pior queda do patrimônio | % do tempo comprado | % médio do patrimônio investido | aportes | compras | vendas | operações fechadas | posições abertas no fim | variação do BTC no período | % de acerto | fator de lucro | soma de pnl | duração média (dias) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2022 | 1000.00 | 725.27 | -27.5% | -27.8% | 30.7% | 8.4% | 1 | 6 | 6 | 6 | 0 | -64.2% | 0.0% | 0.00 | -274.73 | 21 |
| P2023 | 1000.00 | 1780.76 | +78.1% | -29.2% | 77.0% | 56.5% | 1 | 20 | 16 | 16 | 4 | +155.6% | 43.8% | 0.36 | -126.30 | 35 |
| P2024 | 1000.00 | 1180.36 | +18.0% | -38.1% | 88.0% | 56.6% | 1 | 21 | 20 | 20 | 1 | +121.3% | 50.0% | 1.39 | +144.84 | 35 |
| P2025 | 1000.00 | 898.73 | -10.1% | -18.0% | 55.6% | 37.8% | 1 | 16 | 16 | 16 | 0 | -6.3% | 43.8% | 0.67 | -101.27 | 34 |
| P2026 | 1000.00 | 1065.56 | +6.6% | -11.1% | 48.2% | 24.3% | 1 | 10 | 10 | 10 | 0 | -32.3% | 40.0% | 1.70 | +65.56 | 32 |
| TOTAL | 1000.00 | 1380.53 | +38.1% | -39.4% | 61.1% | 37.5% | 1 | 71 | 71 | 71 | 0 | +28.5% | 46.5% | 1.28 | +380.53 | 38 |

#### Operações por moeda — S2

**P2022**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| XRP/USDT | 1 | 0.0 | -17.88 |
| BNB/USDT | 1 | 0.0 | -28.86 |
| TRX/USDT | 1 | 0.0 | -65.38 |
| LINK/USDT | 1 | 0.0 | -68.33 |
| LTC/USDT | 2 | 0.0 | -94.27 |

**P2023**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| TRX/USDT | 4 | 75.0 | 22.75 |
| BTC/USDT | 3 | 33.3 | 21.82 |
| ETH/USDT | 2 | 100.0 | 11.47 |
| BNB/USDT | 1 | 0.0 | -20.02 |
| SOL/USDT | 1 | 0.0 | -33.53 |
| LINK/USDT | 1 | 0.0 | -33.73 |
| LTC/USDT | 2 | 50.0 | -34.84 |
| XRP/USDT | 2 | 0.0 | -60.22 |

**P2024**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| ADA/USDT | 1 | 100.0 | 182.63 |
| BTC/USDT | 3 | 66.7 | 133.29 |
| BNB/USDT | 1 | 100.0 | 51.78 |
| TRX/USDT | 4 | 75.0 | 30.38 |
| SOL/USDT | 2 | 50.0 | -11.88 |
| ETH/USDT | 3 | 33.3 | -31.03 |
| LINK/USDT | 2 | 50.0 | -38.75 |
| XRP/USDT | 2 | 0.0 | -74.35 |
| LTC/USDT | 2 | 0.0 | -97.22 |

**P2025**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| BNB/USDT | 2 | 50.0 | 32.17 |
| TRX/USDT | 2 | 100.0 | 31.68 |
| ETH/USDT | 3 | 33.3 | 10.88 |
| LINK/USDT | 1 | 100.0 | 10.45 |
| BTC/USDT | 2 | 50.0 | 5.0 |
| XRP/USDT | 2 | 50.0 | -11.95 |
| AVAX/USDT | 1 | 0.0 | -12.63 |
| SOL/USDT | 1 | 0.0 | -63.84 |
| LTC/USDT | 2 | 0.0 | -103.03 |

**P2026**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| LINK/USDT | 1 | 100.0 | 61.55 |
| BTC/USDT | 1 | 100.0 | 36.93 |
| ETH/USDT | 1 | 100.0 | 25.17 |
| TRX/USDT | 4 | 25.0 | -7.28 |
| SOL/USDT | 1 | 0.0 | -18.04 |
| BNB/USDT | 2 | 0.0 | -32.77 |

**TOTAL**

| moeda | operações | % de acerto | pnl |
|---|---|---|---|
| BTC/USDT | 9 | 66.7 | 305.29 |
| SOL/USDT | 6 | 33.3 | 238.45 |
| ADA/USDT | 1 | 100.0 | 225.92 |
| ETH/USDT | 9 | 66.7 | 65.69 |
| BNB/USDT | 8 | 37.5 | 51.5 |
| LINK/USDT | 7 | 57.1 | 49.84 |
| TRX/USDT | 15 | 60.0 | 24.18 |
| AVAX/USDT | 1 | 0.0 | -18.21 |
| XRP/USDT | 7 | 14.3 | -171.85 |
| LTC/USDT | 8 | 12.5 | -390.29 |

## 4. Teste de "não olhar o futuro"

Prova, com dados inventados, que nenhuma decisão que vale pro dia D usa dados de D ou depois.

Monta duas realidades iguais até o dia T-1 e completamente diferentes de T em diante, roda as
duas e exige que (1) todas as decisões tomadas antes do fechamento de T-1 sejam idênticas — são
elas que mandam na ordem executada na abertura de T — e (2) o estado da carteira na abertura de
T, antes de executar, seja idêntico. Também exige que as duas realidades REALMENTE divirjam
depois, senão o teste não estaria provando nada.

Resultado: **PASSOU**

```
ok  indicadores: mexer no futuro (dias 700, 900, 1100 em diante) não mudou nenhuma coluna do passado, nas 11 moedas
ok  R1 comprar_segurar    corte 2022-12-02: 3 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (0 vs 0 decisões)
ok  R2 aporte_semanal     corte 2022-12-02: 144 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (213 vs 213 decisões)
ok  H1 aporte_medo        corte 2022-12-02: 144 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (213 vs 213 decisões)
ok  H2 tendencia200       corte 2022-12-02: 6 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (6 vs 84 decisões)
ok  H3 aporte_tendencia   corte 2022-12-02: 139 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (213 vs 300 decisões)
ok  S1 tartaruga          corte 2022-12-02: 13 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (14 vs 18 decisões)
ok  S2 tartaruga_atr      corte 2022-12-02: 17 decisões idênticas antes do corte e carteira idêntica na abertura de 2022-12-02; depois do corte divergiu (18 vs 14 decisões)
ok  R1 comprar_segurar    corte 2023-06-20: 3 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (0 vs 0 decisões)
ok  R2 aporte_semanal     corte 2023-06-20: 231 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (126 vs 126 decisões)
ok  H1 aporte_medo        corte 2023-06-20: 231 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (126 vs 126 decisões)
ok  H2 tendencia200       corte 2023-06-20: 8 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (4 vs 44 decisões)
ok  H3 aporte_tendencia   corte 2023-06-20: 237 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (115 vs 162 decisões)
ok  S1 tartaruga          corte 2023-06-20: 23 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (4 vs 14 decisões)
ok  S2 tartaruga_atr      corte 2023-06-20: 31 decisões idênticas antes do corte e carteira idêntica na abertura de 2023-06-20; depois do corte divergiu (4 vs 18 decisões)
ok  R1 comprar_segurar    corte 2024-01-06: 3 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (0 vs 0 decisões)
ok  R2 aporte_semanal     corte 2024-01-06: 315 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (42 vs 42 decisões)
ok  H1 aporte_medo        corte 2024-01-06: 315 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (42 vs 42 decisões)
ok  H2 tendencia200       corte 2024-01-06: 10 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (2 vs 2 decisões)
ok  H3 aporte_tendencia   corte 2024-01-06: 298 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (54 vs 58 decisões)
ok  S1 tartaruga          corte 2024-01-06: 23 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (4 vs 8 decisões)
ok  S2 tartaruga_atr      corte 2024-01-06: 31 decisões idênticas antes do corte e carteira idêntica na abertura de 2024-01-06; depois do corte divergiu (4 vs 12 decisões)
```

## 5. Erros

Nenhum erro: as 42 simulações (7 estratégias × 6 períodos) terminaram sem exceção.

