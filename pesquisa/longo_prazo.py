#!/usr/bin/env python3
"""
Simulador de LONGO PRAZO com velas DIÁRIAS, separado do bot: não importa config.py, motor.py
nem tecnica.py, e não mexe em nenhum arquivo do bot. Serve pra testar hold e swing lento.

REGRAS DO MOTOR
  - velas diárias da Binance (ccxt), baixadas desde 2021-01-01 pra aquecer as médias de 200 dias;
  - o sinal é calculado com o FECHAMENTO do dia D e a ordem executa na ABERTURA do dia D+1;
  - taxa de 0,1% em toda compra e em toda venda;
  - caixa parado em USDT rende 0;
  - medo/ganância: histórico do alternative.me (reaproveita contexto.fng_historico).

Na abertura de um dia, a ordem de execução é: aportes -> vendas -> compras (assim uma venda
libera caixa pra uma compra do mesmo dia).

  python longo_prazo.py --teste     # só o teste de "não olhar o futuro" (sintético, sem rede)
  python longo_prazo.py --baixar    # só baixa/atualiza o cache de velas e de medo/ganância
  python longo_prazo.py --sem-rede  # usa o cache em resultados4/dados/ em vez de baixar de novo
  python longo_prazo.py             # teste + bateria + resultados4/RESULTADOS4.md

A bateria só roda se o teste de "não olhar o futuro" passar.
"""
import os, sys, traceback
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # acha a raiz do projeto
from sinal_tendencia import media_longa, comprado    # noqa: E402  (a regra dos 200 dias, na raiz)

RAIZ = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(RAIZ, "resultados4")
CACHE = os.path.join(RES, "dados")

TAXA = 0.001
DESDE = "2021-01-01"            # começo do download (aquecimento das médias)
DUPLA = ["BTC/USDT", "ETH/USDT"]
MAJORS = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
          "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"]
ONTEM = pd.Timestamp.now().normalize() - pd.Timedelta(days=1)   # ontem no fuso da máquina
PERIODOS = {
    "P2022": ("2022-01-01", "2022-12-31"),
    "P2023": ("2023-01-01", "2023-12-31"),
    "P2024": ("2024-01-01", "2024-12-31"),
    "P2025": ("2025-01-01", "2025-12-31"),
    "P2026": ("2026-01-01", ONTEM.strftime("%Y-%m-%d")),
    "TOTAL": ("2022-01-01", ONTEM.strftime("%Y-%m-%d")),
}
ERROS = []


def erro(quem, msg):
    ERROS.append((quem, msg))
    print(f"ERRO [{quem}]: {msg}", flush=True)


# ------------------------------------------------------------------ dados
def baixar_diario(ex, simbolo, desde_ms):
    linhas, passo = [], 86_400_000
    agora = ex.milliseconds()
    while desde_ms < agora:
        lote = ex.fetch_ohlcv(simbolo, "1d", since=desde_ms, limit=1000)
        if not lote:
            break
        linhas += lote
        desde_ms = lote[-1][0] + passo
    df = pd.DataFrame(linhas, columns=["data", "open", "high", "low", "close", "vol"]).drop_duplicates("data")
    idx = pd.DatetimeIndex(pd.to_datetime(df.pop("data"), unit="ms", utc=True))
    df.index = idx.tz_convert(None).normalize()
    return df.sort_index()


def carregar(moedas, baixar=True):
    """Velas diárias de cada moeda, com cache em resultados4/dados/."""
    os.makedirs(CACHE, exist_ok=True)
    dados = {}
    ex = None
    for s in moedas:
        arq = os.path.join(CACHE, s.replace("/", "_") + ".csv")
        if os.path.exists(arq) and not baixar:
            df = pd.read_csv(arq, index_col=0, parse_dates=True)
        else:
            try:
                if ex is None:
                    import ccxt
                    ex = ccxt.binance({"enableRateLimit": True})
                    ex.load_markets()
                print(f"baixando {s}...", flush=True)
                df = baixar_diario(ex, s, int(pd.Timestamp(DESDE, tz="UTC").timestamp() * 1000))
                df.to_csv(arq)
            except Exception as e:
                if os.path.exists(arq):
                    erro("dados", f"{s}: falhou o download ({e}); usando o cache")
                    df = pd.read_csv(arq, index_col=0, parse_dates=True)
                else:
                    erro("dados", f"{s}: sem dados ({e})")
                    continue
        dados[s] = indicadores(df)
    return dados


def carregar_fng(baixar=True):
    arq = os.path.join(CACHE, "fng.csv")
    if baixar or not os.path.exists(arq):
        try:
            sys.path.insert(0, RAIZ)
            from contexto import fng_historico
            s = fng_historico()
            s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
            s = s[~s.index.duplicated(keep="last")].sort_index()
            os.makedirs(CACHE, exist_ok=True)
            s.to_csv(arq)
            return s
        except Exception as e:
            erro("dados", f"medo/ganância: falhou o download ({e})")
    if os.path.exists(arq):
        d = pd.read_csv(arq, index_col=0, parse_dates=True)
        return d.iloc[:, 0]
    erro("dados", "medo/ganância: sem histórico (a estratégia H1 vai aportar sempre 20 USDT)")
    return pd.Series(dtype=float)


def indicadores(df):
    """Tudo olhando SÓ pra trás. As colunas "_ant" excluem o próprio dia D."""
    d = df.copy().astype(float)
    d["sma200"] = media_longa(d.close, 200)                  # sinal_tendencia: inclui o fechamento de D
    d["max50_ant"] = d.high.rolling(50).max().shift(1)       # maior máxima dos 50 dias ANTERIORES
    d["min20_ant"] = d.low.rolling(20).min().shift(1)        # menor mínima dos 20 dias ANTERIORES
    d["ret50"] = d.close / d.close.shift(50) - 1             # alta em 50 dias, até o fechamento de D
    tr = pd.concat([d.high - d.low, (d.high - d.close.shift()).abs(),
                    (d.low - d.close.shift()).abs()], axis=1).max(axis=1)
    d["atr14"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    return d


# ------------------------------------------------------------------ carteira
@dataclass
class Ordem:
    acao: str                      # "aportar" | "comprar" | "vender"
    moeda: str = None
    bolso: str = "geral"
    valor: float = None            # USDT; em "comprar", None = todo o caixa do bolso
    fracao: float = 1.0            # em "vender"
    decidido_em: object = None

    def chave(self):
        """O conteúdo da DECISÃO (sem nada de execução) — é isso que o teste compara."""
        v = None if self.valor is None else round(float(self.valor), 9)
        return (self.decidido_em, self.acao, self.moeda, self.bolso, v, round(float(self.fracao), 9))


@dataclass
class Posicao:
    moeda: str
    bolso: str
    unidades: float
    custo: float                   # USDT que saiu do caixa (taxa inclusa)
    entrada: object
    preco_entrada: float
    max_close: float


@dataclass
class Carteira:
    taxa: float = TAXA
    caixa: dict = field(default_factory=dict)
    pos: dict = field(default_factory=dict)
    aportado: float = 0.0
    aportes: int = 0
    compras: int = 0
    vendas: int = 0
    fechadas: list = field(default_factory=list)

    def saldo(self, bolso):
        return self.caixa.get(bolso, 0.0)

    def aportar(self, bolso, valor):
        self.caixa[bolso] = self.saldo(bolso) + valor
        self.aportado += valor
        self.aportes += 1

    def comprar(self, moeda, bolso, valor, preco, dia):
        valor = min(valor, self.saldo(bolso))
        if valor <= 1e-9 or not preco or preco != preco:
            return None
        u = valor * (1 - self.taxa) / preco
        self.caixa[bolso] = self.saldo(bolso) - valor
        p = self.pos.get(moeda)
        if p is None:
            self.pos[moeda] = Posicao(moeda, bolso, u, valor, dia, preco, preco)
        else:
            p.unidades += u
            p.custo += valor
            p.preco_entrada = p.custo / p.unidades if p.unidades else preco
        self.compras += 1
        return valor

    def vender(self, moeda, fracao, preco, dia):
        p = self.pos.get(moeda)
        if p is None or not preco or preco != preco:
            return None
        u = p.unidades * fracao
        recebido = u * preco * (1 - self.taxa)
        custo = p.custo * fracao
        self.caixa[p.bolso] = self.saldo(p.bolso) + recebido
        self.vendas += 1
        self.fechadas.append({
            "moeda": moeda, "abriu": p.entrada, "fechou": dia,
            "dias": (dia - p.entrada).days, "preco_entrada": p.preco_entrada, "preco_saida": preco,
            "custo": custo, "recebido": recebido, "pnl": recebido - custo,
            "lucro_pct": recebido / custo - 1 if custo else 0.0})
        if fracao >= 1.0 - 1e-12:
            del self.pos[moeda]
        else:
            p.unidades -= u
            p.custo -= custo
        return recebido

    def investido(self, precos):
        return sum(p.unidades * precos.get(m, 0.0) for m, p in self.pos.items())

    def patrimonio(self, precos):
        return sum(self.caixa.values()) + self.investido(precos)

    def foto(self):
        """Estado completo (usado pelo teste de não olhar o futuro)."""
        return (tuple(sorted((k, round(v, 9)) for k, v in self.caixa.items() if abs(v) > 1e-12)),
                tuple(sorted((m, round(p.unidades, 9), round(p.custo, 9), str(p.entrada))
                             for m, p in self.pos.items())),
                round(self.aportado, 9), self.aportes, self.compras, self.vendas, len(self.fechadas))


# ------------------------------------------------------------------ visão do dia D
class Visao:
    """O que a estratégia pode ver: só o dia D (cujas colunas olham todas pra trás).
    Pedir qualquer coisa depois de D levanta erro."""

    def __init__(self, dados, fng, dia):
        self._dados, self._fng, self.dia = dados, fng, dia

    def linha(self, moeda):
        df = self._dados.get(moeda)
        if df is None or self.dia not in df.index:
            return None
        return df.loc[self.dia]

    def fng(self, dia=None):
        d = self.dia if dia is None else pd.Timestamp(dia)
        if d > self.dia:
            raise AssertionError(f"a estratégia tentou ler o medo/ganância de {d}, depois do dia {self.dia}")
        if self._fng is None or not len(self._fng):
            return None
        s = self._fng[self._fng.index <= d]
        return float(s.iloc[-1]) if len(s) else None

    def precos(self, moedas):
        saida = {}
        for m in moedas:
            r = self.linha(m)
            if r is not None:
                saida[m] = float(r.close)
        return saida


# ------------------------------------------------------------------ motor
def calendario(dados):
    idx = dados["BTC/USDT"].index
    return pd.DatetimeIndex(sorted(idx))


def executar(cart, ordens, dia, dados, execucoes):
    """Abertura do dia: aportes, depois vendas, depois compras."""
    def abertura(m):
        df = dados.get(m)
        if df is None or dia not in df.index:
            return None
        v = float(df.loc[dia, "open"])
        return v if v == v and v > 0 else None

    for o in [x for x in ordens if x.acao == "aportar"]:
        cart.aportar(o.bolso, o.valor)
        execucoes.append({"dia": dia, "acao": "aportar", "moeda": "", "bolso": o.bolso,
                          "preco": "", "valor": round(o.valor, 6)})
    for o in [x for x in ordens if x.acao == "vender"]:
        pr = abertura(o.moeda)
        if pr is None:
            erro("motor", f"{dia.date()}: sem abertura pra vender {o.moeda}")
            continue
        r = cart.vender(o.moeda, o.fracao, pr, dia)
        if r is not None:
            execucoes.append({"dia": dia, "acao": "vender", "moeda": o.moeda, "bolso": o.bolso,
                              "preco": round(pr, 8), "valor": round(r, 6)})
    for o in [x for x in ordens if x.acao == "comprar"]:
        pr = abertura(o.moeda)
        if pr is None:
            erro("motor", f"{dia.date()}: sem abertura pra comprar {o.moeda}")
            continue
        valor = cart.saldo(o.bolso) if o.valor is None else o.valor
        g = cart.comprar(o.moeda, o.bolso, valor, pr, dia)
        if g is not None:
            execucoes.append({"dia": dia, "acao": "comprar", "moeda": o.moeda, "bolso": o.bolso,
                              "preco": round(pr, 8), "valor": round(g, 6)})


def simular(estr, dados, fng, ini, fim):
    """Roda uma estratégia num período. Devolve curva, carteira, decisões e execuções."""
    cal = calendario(dados)
    ini, fim = pd.Timestamp(ini), pd.Timestamp(fim)
    i0 = int(cal.searchsorted(ini, side="left"))
    i1 = int(cal.searchsorted(fim, side="right")) - 1
    if i0 <= 0 or i1 < i0:
        raise ValueError(f"período {ini.date()}..{fim.date()} sem dias úteis de dados (ou sem aquecimento)")
    dias = cal[i0:i1 + 1]
    cart = Carteira()
    decisoes, execucoes, fotos, curva = [], [], {}, []
    universo = list(estr.universo)

    # decisão "do primeiro dia": tomada no FECHAMENTO do dia anterior ao período
    pend = estr.decidir(Visao(dados, fng, cal[i0 - 1]), cart, dias[0], primeira=True)
    for o in pend:
        o.decidido_em = cal[i0 - 1]
        decisoes.append(o.chave())

    for k, d in enumerate(dias):
        fotos[d] = cart.foto()                       # estado na abertura, ANTES de executar
        executar(cart, pend, d, dados, execucoes)
        v = Visao(dados, fng, d)
        precos = v.precos(universo)
        for m, p in cart.pos.items():                # trailing: maior fechamento desde a compra
            if m in precos:
                p.max_close = max(p.max_close, precos[m])
        curva.append({"dia": d, "patrimonio": cart.patrimonio(precos),
                      "investido": cart.investido(precos), "caixa": sum(cart.caixa.values()),
                      "aportado": cart.aportado})
        prox = dias[k + 1] if k + 1 < len(dias) else None
        pend = []
        if prox is not None:
            pend = estr.decidir(v, cart, prox)
            for o in pend:
                o.decidido_em = d
                decisoes.append(o.chave())
    return dict(curva=pd.DataFrame(curva).set_index("dia"), cart=cart,
                decisoes=decisoes, execucoes=execucoes, fotos=fotos, dias=dias)


# ------------------------------------------------------------------ estratégias
class Estrategia:
    nome = sigla = regra = ""
    universo = DUPLA

    def decidir(self, v, cart, prox, primeira=False):
        return []


class ComprarSegurar(Estrategia):
    sigla, nome = "R1", "comprar_segurar"
    regra = ("1000 USDT na abertura do primeiro dia do período, metade em BTC e metade em ETH. "
             "Nunca mais mexe.")

    def decidir(self, v, cart, prox, primeira=False):
        if not primeira:
            return []
        return ([Ordem("aportar", valor=1000.0)]
                + [Ordem("comprar", m, valor=500.0) for m in self.universo])


class AporteSemanal(Estrategia):
    sigla, nome = "R2", "aporte_semanal"
    regra = "20 USDT na abertura de toda segunda-feira, metade em BTC e metade em ETH. Nunca vende."

    def quanto(self, v):
        return 20.0

    def decidir(self, v, cart, prox, primeira=False):
        if prox is None or prox.weekday() != 0:
            return []
        total = self.quanto(v)
        return ([Ordem("aportar", valor=total)]
                + [Ordem("comprar", m, valor=total / 2) for m in self.universo])


class AporteMedo(AporteSemanal):
    sigla, nome = "H1", "aporte_medo"
    regra = ("Igual à R2, mas o aporte da segunda vira 40 USDT quando o medo/ganância do domingo "
             "anterior (o fechamento do dia D que gera a ordem) for 25 ou menos; senão, 20 USDT.")

    def quanto(self, v):
        f = v.fng()
        return 40.0 if f is not None and f <= 25 else 20.0


class Tendencia200(Estrategia):
    sigla, nome = "H2", "tendencia200"
    regra = ("Começa com 1000 USDT, 500 no bolso do BTC e 500 no do ETH (os bolsos não se misturam). "
             "Em cada bolso: comprado enquanto o fechamento está ACIMA da média simples de 200 dias, "
             "em USDT enquanto está abaixo. Entra com todo o caixa do bolso.")

    def decidir(self, v, cart, prox, primeira=False):
        ordens = []
        if primeira:
            ordens += [Ordem("aportar", bolso=m, valor=500.0) for m in self.universo]
        for m in self.universo:
            r = v.linha(m)
            acima = None if r is None else comprado(r.close, r.sma200)
            if acima is None:
                continue
            tem = m in cart.pos
            if acima and not tem and (primeira or cart.saldo(m) > 1e-9):
                ordens.append(Ordem("comprar", m, bolso=m, valor=None))
            elif not acima and tem:
                ordens.append(Ordem("vender", m, bolso=m, fracao=1.0))
        return ordens


class AporteTendencia(Estrategia):
    sigla, nome = "H3", "aporte_tendencia"
    regra = ("20 USDT toda segunda, 10 pro bolso do BTC e 10 pro do ETH. A parte de cada moeda só é "
             "comprada se ela estiver acima da média de 200 dias; senão fica em USDT no bolso dela. "
             "Quando volta pra cima da média, compra com TODO o USDT guardado do bolso; quando cai "
             "abaixo, vende tudo da moeda e volta a guardar.")

    def decidir(self, v, cart, prox, primeira=False):
        ordens = []
        aporte = prox is not None and prox.weekday() == 0
        if aporte:
            ordens += [Ordem("aportar", bolso=m, valor=10.0) for m in self.universo]
        for m in self.universo:
            r = v.linha(m)
            acima = None if r is None else comprado(r.close, r.sma200)
            if acima is None:
                continue
            tem = m in cart.pos
            if not acima and tem:
                ordens.append(Ordem("vender", m, bolso=m, fracao=1.0))
            elif acima and (aporte or cart.saldo(m) > 1e-9):
                ordens.append(Ordem("comprar", m, bolso=m, valor=None))
        return ordens


class Tartaruga(Estrategia):
    sigla, nome = "S1", "tartaruga"
    universo = MAJORS
    max_pos, fatia, inicial = 4, 0.25, 1000.0
    regra = ("Universo fixo de 11 majors, começa com 1000 USDT, no máximo 4 posições, cada uma com "
             "25% do patrimônio marcado no fechamento do dia do sinal. COMPRA quando o fechamento "
             "passa da maior máxima dos 50 dias anteriores E está acima da média de 200 dias. "
             "VENDE quando o fechamento cai abaixo da menor mínima dos 20 dias anteriores. "
             "Mais sinais que vagas: escolhe as de maior alta em 50 dias.")

    def sair(self, v, r, p):
        return False if pd.isna(r.min20_ant) else bool(r.close < r.min20_ant)

    def decidir(self, v, cart, prox, primeira=False):
        ordens = []
        if primeira:
            ordens.append(Ordem("aportar", valor=self.inicial))
        saindo = set()
        for m, p in list(cart.pos.items()):
            r = v.linha(m)
            if r is not None and self.sair(v, r, p):
                ordens.append(Ordem("vender", m, fracao=1.0))
                saindo.add(m)
        vagas = self.max_pos - (len(cart.pos) - len(saindo))
        if vagas <= 0:
            return ordens
        cand = []
        for m in self.universo:
            if m in cart.pos:
                continue
            r = v.linha(m)
            if r is None or pd.isna(r.max50_ant) or pd.isna(r.sma200) or pd.isna(r.ret50):
                continue
            if r.close > r.max50_ant and r.close > r.sma200:
                cand.append((float(r.ret50), m))
        if not cand:
            return ordens
        pat = cart.patrimonio(v.precos(self.universo)) + (self.inicial if primeira else 0.0)
        for _, m in sorted(cand, key=lambda c: (-c[0], c[1]))[:vagas]:
            ordens.append(Ordem("comprar", m, valor=pat * self.fatia))
        return ordens


class TartarugaAtr(Tartaruga):
    sigla, nome = "S2", "tartaruga_atr"
    regra = ("Igual à S1 na compra. A VENDA passa a ser por trilha: sai quando o fechamento cai mais "
             "que 3x o ATR(14) diário abaixo do MAIOR FECHAMENTO desde a compra.")

    def sair(self, v, r, p):
        return False if pd.isna(r.atr14) else bool(r.close < p.max_close - 3.0 * float(r.atr14))


ESTRATEGIAS = [ComprarSegurar, AporteSemanal, AporteMedo, Tendencia200, AporteTendencia,
               Tartaruga, TartarugaAtr]
COM_OPERACOES = {"S1", "S2"}


# ------------------------------------------------------------------ métricas
def variacao_btc(dados, ini, fim):
    df = dados["BTC/USDT"]
    g = df[(df.index >= pd.Timestamp(ini)) & (df.index <= pd.Timestamp(fim))]
    if not len(g):
        return None
    return float(g.close.iloc[-1] / g.open.iloc[0] - 1)


def metricas(r, dados, ini, fim, sigla):
    """Métricas pedidas. "Pior queda" = maior recuo da curva de patrimônio em relação ao seu
    próprio topo até ali (nas estratégias de aporte o topo também sobe com os aportes)."""
    c, cart = r["curva"], r["cart"]
    pat = c.patrimonio
    final = float(pat.iloc[-1])
    aportado = cart.aportado
    fechadas = pd.DataFrame(cart.fechadas) if cart.fechadas else pd.DataFrame()
    m = {
        "total aportado": f"{aportado:.2f}",
        "valor final": f"{final:.2f}",
        "retorno s/ aportado": f"{final / aportado - 1:+.1%}" if aportado else "—",
        "pior queda do patrimônio": f"{float((pat / pat.cummax() - 1).min()):.1%}",
        "% do tempo comprado": f"{float((c.investido > 1e-9).mean()):.1%}",
        "% médio do patrimônio investido": f"{float((c.investido / pat.where(pat > 0)).mean()):.1%}",
        "aportes": cart.aportes,
        "compras": cart.compras,
        "vendas": cart.vendas,
        "operações fechadas": len(cart.fechadas),
        "posições abertas no fim": len(cart.pos),
        "variação do BTC no período": f"{variacao_btc(dados, ini, fim):+.1%}",
    }
    if sigla in COM_OPERACOES:
        if len(fechadas):
            g = fechadas.loc[fechadas.pnl > 0, "pnl"]
            p = fechadas.loc[fechadas.pnl <= 0, "pnl"]
            fator = (g.sum() / abs(p.sum())) if len(p) and p.sum() != 0 else (float("inf") if len(g) else None)
            m["% de acerto"] = f"{(fechadas.pnl > 0).mean():.1%}"
            m["fator de lucro"] = "—" if fator is None else ("∞" if fator == float("inf") else f"{fator:.2f}")
            m["soma de pnl"] = f"{fechadas.pnl.sum():+.2f}"
            m["duração média (dias)"] = f"{fechadas.dias.mean():.0f}"
        else:
            m.update({"% de acerto": "—", "fator de lucro": "—", "soma de pnl": "—",
                      "duração média (dias)": "—"})
    return m


def por_moeda(cart):
    if not cart.fechadas:
        return None
    f = pd.DataFrame(cart.fechadas)
    g = f.groupby("moeda")
    t = pd.DataFrame({"operações": g.size(),
                      "% de acerto": (g["pnl"].apply(lambda s: (s > 0).mean()) * 100).round(1),
                      "pnl": g["pnl"].sum().round(2)}).reset_index()
    return t.sort_values("pnl", ascending=False).reset_index(drop=True)


# ------------------------------------------------------------------ teste de não olhar o futuro
def serie_sintetica(n, semente, base=100.0):
    """Preços inventados, deterministas, com tendências e viradas (pra as estratégias operarem)."""
    g = np.random.default_rng(semente)
    passo = g.normal(0.0015, 0.03, n) + 0.05 * np.sin(np.arange(n) / 55.0)
    close = base * np.exp(np.cumsum(passo))
    abre = close * (1 + g.normal(0, 0.004, n))
    alto = np.maximum(abre, close) * (1 + np.abs(g.normal(0, 0.01, n)))
    baixo = np.minimum(abre, close) * (1 - np.abs(g.normal(0, 0.01, n)))
    return abre, alto, baixo, close


def dados_sinteticos(n=1200, inicio="2021-01-01", estragar_de=None, semente=0):
    """Velas sintéticas das 11 moedas. Com estragar_de=i, tudo do dia i em diante vira outra coisa
    (preços multiplicados e embaralhados) — o passado fica igualzinho."""
    dias = pd.date_range(inicio, periods=n, freq="D")
    dados, fng = {}, None
    for k, m in enumerate(MAJORS):
        a, h, l, c = serie_sintetica(n, 1000 + k + semente)
        if estragar_de is not None:
            i = estragar_de
            g = np.random.default_rng(7777 + k)
            fator = 3.0 + g.random(n - i) * 40.0
            c2 = c[i:] * fator
            a2 = a[i:] * fator[::-1]
            h2 = np.maximum(a2, c2) * 1.05
            l2 = np.minimum(a2, c2) * 0.95
            a, h, l, c = a.copy(), h.copy(), l.copy(), c.copy()
            a[i:], h[i:], l[i:], c[i:] = a2, h2, l2, c2
        dados[m] = indicadores(pd.DataFrame({"open": a, "high": h, "low": l, "close": c,
                                             "vol": 1000.0}, index=dias))
    v = np.resize([12, 18, 24, 25, 31, 47, 63, 80, 22, 19], n).astype(float)
    if estragar_de is not None:
        v = v.copy()
        v[estragar_de:] = 99.0
    fng = pd.Series(v, index=dias, name="fng")
    return dados, fng


def teste_sem_futuro(verboso=True):
    """Prova, com dados inventados, que nenhuma decisão que vale pro dia D usa dados de D ou depois.

    Monta duas realidades iguais até o dia T-1 e completamente diferentes de T em diante, roda as
    duas e exige que (1) todas as decisões tomadas antes do fechamento de T-1 sejam idênticas — são
    elas que mandam na ordem executada na abertura de T — e (2) o estado da carteira na abertura de
    T, antes de executar, seja idêntico. Também exige que as duas realidades REALMENTE divirjam
    depois, senão o teste não estaria provando nada.
    """
    linhas, ok = [], True
    n, inicio = 1200, "2021-01-01"
    dias = pd.date_range(inicio, periods=n, freq="D")
    ini, fim = "2022-01-01", dias[-1]
    bons, _ = dados_sinteticos(n, inicio)

    # (0) os indicadores sozinhos não podem mudar no passado quando o futuro muda
    for corte in (700, 900, 1100):
        ruins, _ = dados_sinteticos(n, inicio, estragar_de=corte)
        for m in MAJORS:
            a, b = bons[m].iloc[:corte], ruins[m].iloc[:corte]
            if not a.equals(b):
                col = [c for c in a.columns if not a[c].equals(b[c])]
                linhas.append(f"FALHOU  indicadores de {m} mudaram antes do dia {corte}: {col}")
                ok = False
    if ok:
        linhas.append(f"ok  indicadores: mexer no futuro (dias {700}, {900}, {1100} em diante) "
                      f"não mudou nenhuma coluna do passado, nas {len(MAJORS)} moedas")

    # (1) e (2): o simulador inteiro, estratégia por estratégia
    for corte in (700, 900, 1100):
        ruins, fng_r = dados_sinteticos(n, inicio, estragar_de=corte)
        bons_, fng_b = dados_sinteticos(n, inicio)
        dT = dias[corte]
        for Classe in ESTRATEGIAS:
            e = Classe()
            try:
                a = simular(e, bons_, fng_b, ini, fim)
                b = simular(Classe(), ruins, fng_r, ini, fim)
            except Exception as exc:
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: erro ao simular: {exc}")
                ok = False
                continue
            da = [x for x in a["decisoes"] if x[0] < dT]
            db = [x for x in b["decisoes"] if x[0] < dT]
            if da != db:
                dif = next((i for i, (x, y) in enumerate(zip(da, db)) if x != y), min(len(da), len(db)))
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: decisões diferentes "
                              f"({len(da)} vs {len(db)}), 1ª divergência em {dif}")
                ok = False
                continue
            if dT not in a["fotos"] or dT not in b["fotos"]:
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: o dia do corte ficou fora do "
                              "período simulado (o teste não provaria nada)")
                ok = False
                continue
            if a["fotos"][dT] != b["fotos"][dT]:
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: carteira diferente na abertura de {dT.date()}")
                ok = False
                continue
            if not da:
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: nenhuma decisão antes do corte "
                              "(o teste não provaria nada)")
                ok = False
                continue
            fa = [x for x in a["decisoes"] if x[0] >= dT]
            fb = [x for x in b["decisoes"] if x[0] >= dT]
            if fa == fb and a["curva"].patrimonio.iloc[-1] == b["curva"].patrimonio.iloc[-1]:
                linhas.append(f"FALHOU  {e.sigla} corte {dT.date()}: estragar o futuro não mudou "
                              "NADA depois do corte — o teste está cego")
                ok = False
                continue
            if verboso:
                linhas.append(f"ok  {e.sigla} {e.nome:<18} corte {dT.date()}: "
                              f"{len(da)} decisões idênticas antes do corte e carteira idêntica na "
                              f"abertura de {dT.date()}; depois do corte divergiu "
                              f"({len(fa)} vs {len(fb)} decisões)")
    return ok, linhas


# ------------------------------------------------------------------ bateria + relatório
def tabela(df):
    if df is None or len(df) == 0:
        return "_sem dados_"
    out = ["| " + " | ".join(str(c) for c in df.columns) + " |",
           "|" + "|".join(["---"] * len(df.columns)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(out)


def bateria(dados, fng):
    saida = {}
    for Classe in ESTRATEGIAS:
        e = Classe()
        chave = f"{e.sigla}_{e.nome}"
        pasta = os.path.join(RES, chave)
        os.makedirs(pasta, exist_ok=True)
        for per, (a, b) in PERIODOS.items():
            print(f"simulando {chave} em {per}...", flush=True)
            try:
                r = simular(Classe(), dados, fng, a, b)
            except Exception as exc:
                erro(f"{chave}/{per}", f"{exc}\n{traceback.format_exc()}")
                saida[(e.sigla, per)] = None
                continue
            r["curva"].round(4).to_csv(os.path.join(pasta, f"{per}_curva.csv"))
            pd.DataFrame(r["execucoes"]).to_csv(os.path.join(pasta, f"{per}_execucoes.csv"), index=False)
            if r["cart"].fechadas:
                pd.DataFrame(r["cart"].fechadas).round(6).to_csv(
                    os.path.join(pasta, f"{per}_operacoes.csv"), index=False)
            saida[(e.sigla, per)] = dict(r=r, m=metricas(r, dados, a, b, e.sigla),
                                         moedas=por_moeda(r["cart"]))
    return saida


def relatorio(res, teste_ok, teste_linhas, dados):
    import ccxt
    P = ["# Resultados 4 — simulador de longo prazo (velas diárias)\n",
         f"Gerado em: **{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**  ",
         f"ccxt: **{ccxt.__version__}** | pandas: **{pd.__version__}** | numpy: **{np.__version__}** | "
         f"python: **{sys.version.split()[0]}**  ",
         "Simulador: `longo_prazo.py` (separado do bot; não importa `config.py`, `motor.py` nem `tecnica.py`)  ",
         "Máquina: NixOS, tudo rodado dentro do `nix-shell` do projeto (`~/cripto_bot`)\n",
         "## 1. Regras do motor\n",
         "- Velas **diárias** da Binance via ccxt, baixadas desde **2021-01-01** (aquecimento das médias de 200 dias).\n"
         "- O sinal é calculado com o **fechamento do dia D**; a ordem executa na **abertura do dia D+1**.\n"
         "- Na abertura de um dia a ordem de execução é: aportes → vendas → compras.\n"
         "- Taxa de **0,1%** em toda compra e em toda venda.\n"
         "- Caixa parado em USDT rende **0**.\n"
         "- Medo/ganância: histórico do alternative.me (`contexto.fng_historico`), lido sempre até o dia D.\n"
         "- *Pior queda do patrimônio* = maior recuo da curva de patrimônio em relação ao próprio topo até ali; "
         "nas estratégias de aporte o topo também sobe conforme o dinheiro entra.\n"
         "- *Retorno sobre o aportado* = valor final ÷ total aportado − 1.\n",
         "### Períodos\n",
         tabela(pd.DataFrame([{"período": k, "de": a, "até": b} for k, (a, b) in PERIODOS.items()])) + "\n",
         "### Estratégias\n"]
    for Classe in ESTRATEGIAS:
        e = Classe()
        P.append(f"- **{e.sigla} `{e.nome}`** — {e.regra}")
    P.append("\nUniverso das S1/S2: " + ", ".join(f"`{m}`" for m in MAJORS) + "\n")

    P.append("## 2. Tabela-resumo (retorno sobre o aportado / pior queda do patrimônio)\n")
    linhas = []
    for Classe in ESTRATEGIAS:
        e = Classe()
        linha = {"estratégia": f"{e.sigla} {e.nome}"}
        for per in PERIODOS:
            d = res.get((e.sigla, per))
            linha[per] = "—" if not d else f"{d['m']['retorno s/ aportado']} / {d['m']['pior queda do patrimônio']}"
        linhas.append(linha)
    P.append(tabela(pd.DataFrame(linhas)) + "\n")

    P.append("### BTC/USDT em cada período (fechamento do último dia ÷ abertura do primeiro)\n")
    P.append(tabela(pd.DataFrame([{"período": p, "de": a, "até": b,
                                   "variação do BTC": f"{variacao_btc(dados, a, b):+.1%}"}
                                  for p, (a, b) in PERIODOS.items()])) + "\n")

    P.append("## 3. Cada estratégia\n")
    for Classe in ESTRATEGIAS:
        e = Classe()
        P.append(f"### {e.sigla} `{e.nome}`\n")
        P.append(f"{e.regra}\n")
        chaves, linhas = None, []
        for per in PERIODOS:
            d = res.get((e.sigla, per))
            if not d:
                continue
            chaves = chaves or list(d["m"])
            linhas.append({"período": per, **d["m"]})
        P.append(tabela(pd.DataFrame(linhas)) + "\n" if linhas else "_nenhuma simulação concluída_\n")
        if e.sigla in COM_OPERACOES:
            P.append(f"#### Operações por moeda — {e.sigla}\n")
            for per in PERIODOS:
                d = res.get((e.sigla, per))
                P.append(f"**{per}**\n")
                if not d or d["moedas"] is None:
                    P.append("_nenhuma operação fechada no período_\n")
                else:
                    P.append(tabela(d["moedas"]) + "\n")

    P.append("## 4. Teste de \"não olhar o futuro\"\n")
    P.append(teste_sem_futuro.__doc__.strip() + "\n")
    P.append(f"Resultado: **{'PASSOU' if teste_ok else 'FALHOU'}**\n")
    P.append("```\n" + "\n".join(teste_linhas) + "\n```\n")

    P.append("## 5. Erros\n")
    if ERROS:
        for quem, msg in ERROS:
            P.append(f"- **{quem}**:\n\n```\n{msg}\n```\n")
    else:
        P.append(f"Nenhum erro: as {len(ESTRATEGIAS) * len(PERIODOS)} simulações "
                 f"({len(ESTRATEGIAS)} estratégias × {len(PERIODOS)} períodos) terminaram sem exceção.\n")

    os.makedirs(RES, exist_ok=True)
    destino = os.path.join(RES, "RESULTADOS4.md")
    open(destino, "w", encoding="utf-8").write("\n".join(P) + "\n")
    print(f"gravado: {destino} ({os.path.getsize(destino)} bytes)")


def main():
    args = sys.argv[1:]
    if "--teste" in args:
        ok, linhas = teste_sem_futuro()
        print("\n".join(linhas))
        print("\nTESTE SEM FUTURO:", "PASSOU" if ok else "FALHOU")
        return 0 if ok else 1

    print("== teste de não olhar o futuro (sintético, sem rede) ==", flush=True)
    ok, linhas = teste_sem_futuro()
    print("\n".join(linhas))
    if not ok:
        print("\nTESTE FALHOU: a bateria não vai rodar.")
        return 1
    print("TESTE PASSOU\n", flush=True)

    baixar = "--sem-rede" not in args
    dados = carregar(MAJORS, baixar=baixar)
    fng = carregar_fng(baixar=baixar)
    if "--baixar" in args:
        return 0
    faltando = [m for m in MAJORS if m not in dados]
    if faltando:
        erro("dados", f"moedas sem velas: {faltando}")
    if "BTC/USDT" not in dados:
        print("sem BTC/USDT, impossível simular")
        return 1
    res = bateria(dados, fng)
    relatorio(res, ok, linhas, dados)
    return 0


if __name__ == "__main__":
    sys.exit(main())
