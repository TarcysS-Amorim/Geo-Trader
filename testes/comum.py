#!/usr/bin/env python3
"""
Peças compartilhadas pelos testes. Tudo aqui é OFFLINE: ou dado inventado por uma semente fixa,
ou as velas diárias congeladas em testes/dados_fixos/ (900 dias de BTC e ETH, commitadas no git
justamente pra o teste dar sempre o mesmo resultado).

Nada aqui fala com a Binance, lê o `.env` ou escreve nos arquivos de verdade do bot: o `Caixa`
troca o diretório de trabalho por uma pasta temporária antes de cada teste.
"""
import io
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager, redirect_stdout

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(1, os.path.join(RAIZ, "pesquisa"))   # o longo_prazo.py mora em pesquisa/

import tendencia_viva as tv                                   # noqa: E402
from config import C, TENDENCIA                               # noqa: E402
from sinal_tendencia import comprado, decidir                 # noqa: E402,F401  (os testes usam)
from longo_prazo import Tendencia200, indicadores, simular     # noqa: E402

CACHE = os.path.join(RAIZ, "testes", "dados_fixos")


# ----------------------------------------------------------------- dublê da Binance
class MercadoFalso:
    """Faz o papel da Binance, sem rede. O "hoje" é escolhido pelo teste: só as velas de dias
    ANTERIORES a ele ficam visíveis, igual ao Mercado de verdade."""

    def __init__(self, dados, hoje, modo="papel"):
        self.dados, self.hoje, self.modo = dados, pd.Timestamp(hoje), modo
        self.ordens = []

    def velas_fechadas(self, simbolo, n):
        df = self.dados[simbolo]
        return df[df.index < self.hoje]

    def preco(self, simbolo):
        """Preço "agora": a abertura do dia de hoje — é nela que o simulador também executa."""
        df = self.dados[simbolo]
        if self.hoje in df.index:
            return float(df.loc[self.hoje, "open"])
        ate = df[df.index < self.hoje]
        return float(ate["close"].iloc[-1])

    def minimo(self, simbolo):
        return 6.0

    def saldo_livre(self, moeda):
        return float("inf")

    def comprar(self, simbolo, valor):
        preco = self.preco(simbolo) * (1 + tv.ESCORREGAO)
        qtd = valor * (1 - C["taxa"]) / preco
        self.ordens.append(("compra", simbolo, self.hoje, valor))
        return preco, qtd, valor

    def vender(self, simbolo, qtd):
        preco = self.preco(simbolo) * (1 - tv.ESCORREGAO)
        recebido = qtd * preco * (1 - C["taxa"])
        self.ordens.append(("venda", simbolo, self.hoje, recebido))
        return preco, qtd, recebido


class MercadoQuebrado(MercadoFalso):
    """A Binance fora do ar: toda consulta de vela explode. Usado pra provar que o bot registra o
    erro, avisa e segue vivo. A mensagem traz de propósito um caminho e algo com cara de chave,
    pra o teste conferir que isso não chega no celular."""

    def velas_fechadas(self, simbolo, n):
        raise RuntimeError("timeout falando com a Binance; lido de /home/alguem/cripto_bot/.env "
                           "apiKey=ABCDEF0123456789ABCDEF0123456789ABCD")  # gitleaks:allow (isca do teste)


class Caixa:
    """Pasta temporária: o estado, o log e o csv do teste não encostam nos arquivos de verdade."""

    def __enter__(self):
        self.antes = os.getcwd()
        self.pasta = tempfile.mkdtemp(prefix="teste_tendencia_")
        os.chdir(self.pasta)
        return self

    def __exit__(self, *a):
        os.chdir(self.antes)
        shutil.rmtree(self.pasta, ignore_errors=True)


@contextmanager
def sem_aporte():
    """Desliga o aporte semanal da H3 durante o teste (a H2 pura) e devolve o valor no fim."""
    antes = TENDENCIA["aporte_semanal_papel"]
    TENDENCIA["aporte_semanal_papel"] = 0
    try:
        yield
    finally:
        TENDENCIA["aporte_semanal_papel"] = antes


def quieto(fn, *a, **kw):
    """Roda a função engolindo o que ela imprime. Devolve (resultado, texto impresso)."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        r = fn(*a, **kw)
    return r, buf.getvalue()


# ----------------------------------------------------------------- dados
def sintetico(n=900, inicio="2021-01-01", estragar_de=None, semente=3):
    """Velas diárias inventadas, com subidas e descidas que cruzam a média várias vezes."""
    dias = pd.date_range(inicio, periods=n, freq="D")
    dados = {}
    for k, s in enumerate(TENDENCIA["moedas"]):
        g = np.random.default_rng(500 + k + semente)
        passo = g.normal(0.0008, 0.025, n) + 0.06 * np.sin(np.arange(n) / 70.0)
        close = 100 * np.exp(np.cumsum(passo))
        if estragar_de is not None:
            i = estragar_de
            close = close.copy()
            close[i:] = close[i:] * (5.0 + np.random.default_rng(99 + k).random(n - i) * 30.0)
        abre = close * 1.001
        dados[s] = pd.DataFrame({"open": abre, "high": np.maximum(abre, close) * 1.01,
                                 "low": np.minimum(abre, close) * 0.99, "close": close,
                                 "vol": 1000.0}, index=dias)
    return dias, dados


def historico():
    """As velas diárias congeladas em testes/dados_fixos/ (não baixa nada)."""
    dados = {}
    for s in TENDENCIA["moedas"]:
        arq = os.path.join(CACHE, s.replace("/", "_") + ".csv")
        if not os.path.exists(arq):
            return None
        dados[s] = pd.read_csv(arq, index_col=0, parse_dates=True)
    return dados


def dia_de_cada_decisao(dados, dias, desde=300):
    """Acha um dia em que a regra manda COMPRAR e, depois dele, um em que manda VENDER."""
    s0 = list(TENDENCIA["moedas"])[0]
    acima = indicadores(dados[s0])["close"] > indicadores(dados[s0])["sma200"]
    dia_compra = next(d for d in dias[desde:] if acima.get(d) == True)        # noqa: E712
    depois = dias[dias.get_loc(dia_compra):]
    dia_venda = next(d for d in depois if acima.get(d) == False)              # noqa: E712
    return dia_compra, dia_venda


def estado_h2_por_dia(dados, ini, fim):
    """Pra cada dia e cada moeda, se a H2 do longo_prazo.py está comprada depois da abertura.
    O simulador quer os quadros já com as colunas de indicador."""
    com_ind = {s: indicadores(df) for s, df in dados.items()}
    r = simular(Tendencia200(), com_ind, pd.Series(dtype=float), ini, fim)
    tem = {s: False for s in TENDENCIA["moedas"]}
    por_dia = {}
    eventos = {}
    for x in r["execucoes"]:
        eventos.setdefault(pd.Timestamp(x["dia"]), []).append(x)
    for d in r["dias"]:
        for x in eventos.get(d, []):
            if x["acao"] == "comprar":
                tem[x["moeda"]] = True
            elif x["acao"] == "vender":
                tem[x["moeda"]] = False
        por_dia[d] = dict(tem)
    return por_dia
