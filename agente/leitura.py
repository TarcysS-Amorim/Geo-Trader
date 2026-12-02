#!/usr/bin/env python3
"""
LEITURA DE MERCADO — a única porta do agente para a Binance, e ela só lê.

De propósito NÃO importa o `Mercado` do tendencia_viva.py: aquele objeto sabe comprar e vender,
e o agente não pode ter esse poder nem por engano. Aqui existem duas funções, `velas_fechadas`
e `preco`, montadas sobre as rotas PÚBLICAS do ccxt — sem chave de API, sem `.env`, sem
assinatura. As funções de regra (`quadro_diario`, `decidir`) vêm de módulos puros, que só fazem
conta.
"""
from config import C, TENDENCIA
from sinal_tendencia import decidir, media_longa          # noqa: F401  (puro: só faz conta)
from tendencia_viva import agora_utc, quadro_diario       # puro: recorta velas já fechadas


class Leitura:
    """Velas diárias e preço, público. Não tem (e não pode ganhar) método que mande ordem."""

    def __init__(self, exchange=None):
        if exchange is None:
            import ccxt
            exchange = getattr(ccxt, C["exchange"])({"enableRateLimit": True})
        self.ex = exchange

    def velas_fechadas(self, simbolo, n):
        """Velas diárias JÁ FECHADAS (a de hoje, ainda aberta, é descartada)."""
        cruas = self.ex.fetch_ohlcv(simbolo, "1d", limit=n + 5)
        return quadro_diario(cruas, agora_utc().normalize())

    def preco(self, simbolo):
        t = self.ex.fetch_ticker(simbolo)
        return float(t.get("last") or t.get("close"))


def decisao_hoje(diario):
    """A MESMA decisão do bot, pra o relatório não contar uma história diferente da do bot."""
    alvo, data, fech, media = decidir(diario, TENDENCIA["media"])
    return {"alvo": None if alvo is None else ("comprado" if alvo else "USDT"),
            "vela": None if data is None else str(data.date()),
            "fechamento": fech, "media": media}
