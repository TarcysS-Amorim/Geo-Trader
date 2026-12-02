"""Todos os ajustes do bot ficam aqui."""
import os

C = {
    "exchange": "binance",
    "moeda_base": "USDT",
    "taxa": 0.001,                 # 0,1% por compra/venda
    "funding_lotado": 0.0005,      # 0,05% a cada 8h = muita gente alavancada apostando na alta
    # notícias embutidas (plano B quando o HEIMDALL não mandar nada): "lexico", "ollama" ou "claude"
    "ia_noticias": os.getenv("IA_NOTICIAS", "lexico"),
    "ollama_url": os.getenv("OLLAMA_URL", "http://localhost:11434"),
    "ollama_modelo": os.getenv("OLLAMA_MODELO", "qwen2.5:3b"),
    "claude_modelo": os.getenv("CLAUDE_MODELO", "claude-haiku-5-5"),
    "coingecko_key": os.getenv("COINGECKO_API_KEY", ""),
    # pasta onde o HEIMDALL entrega as análises (.txt) por SSH
    "inbox": os.getenv("BOT_INBOX", "inbox"),
    "inbox_validade_h": 2,         # sem arquivo novo há 2h = HEIMDALL fora do ar, usa o plano B
}

TRAVAS = {
    "capital": {"papel": 1000.0, "demo": 1000.0, "real": 50.0},  # USDT que o bot pode usar
    "perda_dia_max": 0.05,     # day+swing perderam 5% do capital no dia -> vende day/swing e para até amanhã
    "max_ops_dia": 30,         # no máximo 30 posições novas por dia
    "perdas_seguidas": 3,      # 3 perdas seguidas...
    "pausa_min": 120,          # ...pausa de 2 horas
    "stop_na_exchange": True,  # deixa um stop de emergência na Binance caso o bot/internet caia
    "ordem_min": 6.0,          # menor compra que o bot faz (a Binance exige ~5 USDT)
    "arquivo_parar": "PARAR",
}

# Cada modo tem sua fatia do dinheiro e suas regras.
#  tf / tf_tendencia ... tamanho das velas do gatilho e da tendência
#  janela_topo ......... quantas velas olhar pra trás pra medir "quanto caiu do topo"
#  stop_atr / trailing_atr: distância dos stops em "oscilações médias" (ATR)
#  risco_min ........... nota mínima do cenário global (-1 péssimo ... +1 ótimo)
#  fng_max ............. só compra se o medo/ganância estiver ATÉ esse valor (None = ignora)
#  fund_min ............ nota mínima de fundamentos do projeto (0 a 1)
#  escada .............. compra aos poucos: "fracao" do dinheiro por degrau, até "degraus" degraus,
#                        cada um "distancia_atr" oscilações abaixo do anterior
#  mare_min ............ não compra se o BTC caiu mais que isso nas últimas 72h (ex.: -0.06 = -6%)
#  mare_longa .......... True = só compra com o BTC acima da média de 200 dias (fechamento do dia
#                        anterior); sem conseguir calcular, bloqueia. False = filtro desligado
#  rompimento .......... modo "comprar força": nível = maior máxima dos últimos "dias" dias já
#                        fechados; só entra com volume >= "volume_min" x a média das últimas 20
#                        velas e no máximo "max_esticado" acima do nível
#  fundo ............... quando considera que achou o fundo, compra o RESTO (100% do reservado):
#                        RSI esteve abaixo de "rsi" e teve vela de pânico (volume >= "volume" x a média)
#                        nas últimas "janela" velas, a vela fechou acima da máxima da anterior,
#                        e o preço ainda está perto (até "perto_atr") da mínima
MODOS = {
    "day": dict(
        fatia=0.30, top_n=15, max_posicoes=2, tf="5m", tf_tendencia="1h",
        media_curta=50, media_longa=200, janela_tendencia=48, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=25, janela_topo=48, queda_min=0.02,
        stop_atr=3.0, liga_trailing=0.008, trailing_atr=2.0, max_horas=8, espera_horas=2,
        risco_min=-0.6, fng_max=None, fund_min=0.2, mare_longa=False,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=1.5),
        fundo=dict(janela=12, rsi=20, volume=2.0, perto_atr=1.5)),
    "swing": dict(
        fatia=0.50, top_n=30, max_posicoes=3, tf="1h", tf_tendencia="1d",
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.08,
        stop_atr=4.0, liga_trailing=0.03, trailing_atr=3.0, max_horas=24 * 14, espera_horas=24,
        risco_min=-0.5, fng_max=80, fund_min=0.4, mare_longa=False,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=2.0),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5)),
    # COMPRAR FORÇA: o contrário do swing. Em vez de esperar a queda, entra quando o preço ROMPE
    # pra cima a maior máxima dos últimos 20 dias com volume acima do normal, ainda sem estar
    # esticado. Entra com tudo de uma vez e segura com stop móvel largo.
    "rompimento": dict(
        fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",
        universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
                       "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],
        media_curta=50, media_longa=200, janela_tendencia=90, acima_media_longa=True,
        rsi_periodo=14, rsi_compra=30, janela_topo=168, queda_min=0.0,
        stop_atr=4.0, liga_trailing=0.05, trailing_atr=4.0, max_horas=24 * 30, espera_horas=24,
        risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,
        rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),
        escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0),
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False),
    "hold": dict(
        fatia=0.20, universo_fixo=["BTC/USDT", "ETH/USDT"], max_posicoes=2, tf="1d", tf_tendencia="1w",
        media_curta=50, media_longa=200, janela_tendencia=104, acima_media_longa=False,
        rsi_periodo=14, rsi_compra=35, janela_topo=365, queda_min=0.35,
        stop_atr=8.0, liga_trailing=0.40, trailing_atr=6.0, max_horas=24 * 540, espera_horas=24 * 30,
        risco_min=-0.3, fng_max=25, fund_min=0.7, mare_longa=False,
        escada=dict(fracao=0.2, degraus=3, distancia_atr=1.5),
        fundo=dict(janela=14, rsi=28, volume=1.8, perto_atr=1.5)),
    # PERFIL CONSERVADOR: só projetos muito consolidados, só em tendência de baixa, só encostado numa
    # zona de suporte (mínimas que já seguraram o preço várias vezes), só depois de passar pelo comitê
    # global. Compra METADE no suporte; a outra metade só se o suporte segurar e o preço subir "confirma".
    # Nada de colocar 100% enquanto cai. Se o suporte quebrar, sai (stop logo abaixo da zona).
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
        fundo=dict(janela=24, rsi=22, volume=2.0, perto_atr=1.5), usa_fundo=False),
}
for _nome, _m in MODOS.items():
    _m["nome"] = _nome

# Modos que o trader ao vivo roda. Pra trocar o swing pelo perfil conservador: ["suporte", "hold"]
# (o modo "rompimento" existe e dá pra testar no backtest, mas ainda não roda ao vivo)
ATIVOS = ["rompimento", "hold"]

FORA = {"USDC", "FDUSD", "TUSD", "DAI", "BUSD", "USDP", "USDE", "USD1", "EUR", "EURI", "PAXG",
        "WBTC", "WBETH", "BFUSD", "XUSD", "AEUR", "USDT", "PYUSD", "RLUSD", "USDS", "U", "RWUSD", "SOXLB"}
