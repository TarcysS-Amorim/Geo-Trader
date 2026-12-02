"""Regras de dinheiro compartilhadas pelo backtest e pelo trader ao vivo:
comitê, escada de compras, fundo, saídas, contabilidade e arquivo de treino."""
import csv, json, os, time
from dataclasses import dataclass, field, asdict
import numpy as np
from config_modos import C, TRAVAS


# ---------- comitê ----------
def aprovado(m, g, mo):
    """Devolve (ok, motivo)."""
    if mo.get("veto"):
        return False, "noticia_grave"
    if g.get("choque") and m["nome"] != "hold":
        return False, "choque_geopolitico"
    if g.get("risco") is not None and g["risco"] < m["risco_min"]:
        return False, "cenario_ruim"
    f = g.get("fng")
    if m["nome"] == "hold" and f is None:
        return False, "sem_leitura_de_medo"
    if f is not None and m["fng_max"] is not None and f > m["fng_max"]:
        return False, "euforia"
    if mo.get("fund") is not None and mo["fund"] < m["fund_min"]:
        return False, "fundamentos_fracos"
    if mo.get("funding") is not None and mo["funding"] > C["funding_lotado"]:
        return False, "alavancagem_lotada"
    if m.get("mare_min") is not None and g.get("mare") is not None and g["mare"] < m["mare_min"]:
        return False, "btc_derretendo"
    # maré longa: só compra com o BTC acima da média de 200 dias. Sem leitura (None) = bloqueia.
    if m.get("mare_longa") and not g.get("btc_acima_200"):
        return False, "btc_abaixo_media_200"
    return True, ""


def multiplicador(m, g):  # cenário bom = mão um pouco maior; ruim = mão menor
    return 1.0 if m["nome"] == "hold" else float(np.clip(1 + 0.5 * (g.get("risco") or 0), 0.3, 1.3))


# ---------- posição com escada ----------
@dataclass
class Posicao:
    modo: str
    simbolo: str
    qtd: float
    entrada: float          # preço médio
    stop: float
    topo: float
    atr: float
    desde: float
    alvo: float = 0.0       # dinheiro reservado pra essa moeda (100%)
    gasto: float = 0.0      # quanto já foi comprado
    fracao: float = 1.0     # tamanho de cada degrau (fração do alvo)
    degraus: int = 1        # degraus planejados antes do fundo
    feitos: int = 1         # degraus já comprados
    prox: float = 0.0       # preço do próximo degrau (0 = sem próximo)
    piso: float = 0.0       # preço do último degrau planejado
    min_visto: float = 0.0
    completo: bool = False  # já colocou 100% do reservado
    confirma: bool = False  # perfil conservador: o 2º pedaço só entra se o preço SUBIR até "prox"
    foto: dict = field(default_factory=dict)


def planejar(alvo, m):
    """Quantos degraus cabem respeitando a ordem mínima da Binance. Devolve (fracao, degraus)."""
    esc = m["escada"]
    fmin = TRAVAS["ordem_min"] / alvo if alvo > 0 else 1
    if fmin > 0.5:
        return 1.0, 1  # pouco dinheiro: compra tudo de uma vez
    fr = max(esc["fracao"], fmin)
    return fr, max(1, min(esc.get("degraus", 1), int((1 - fmin + 1e-9) // fr)))


def valor_degrau(p):
    return p.alvo - p.gasto if p.confirma else min(p.fracao * p.alvo, p.alvo - p.gasto)


def degrau_pendente(p, preco_min, preco_max=None):
    if p.completo or p.prox <= 0:
        return False
    if p.confirma:  # compra o resto quando o preço confirma a subida
        return (preco_max if preco_max is not None else preco_min) >= p.prox
    return p.feitos < p.degraus and preco_min <= p.prox


def checar_saida(p, m, preco_min, preco_max, t):
    p.min_visto = min(p.min_visto, preco_min)
    if preco_min <= p.stop:
        return "stop_movel" if p.topo >= p.entrada * (1 + m["liga_trailing"]) else "stop_perda"
    p.topo = max(p.topo, preco_max)
    if p.topo >= p.entrada * (1 + m["liga_trailing"]):
        p.stop = max(p.stop, p.topo - m["trailing_atr"] * p.atr)
    if t - p.desde >= m["max_horas"] * 3600:
        return "tempo"
    return None


# ---------- carteira ----------
class Carteira:
    def __init__(self, fatias, log, estado=None, treino=None, falar=True):
        self.caixa = dict(fatias)
        self.pos, self.ultima_venda = {}, {}
        self.log, self.estado, self.treino, self.falar = log, estado, treino, falar
        self.extra = {}
        if estado and os.path.exists(estado):
            j = json.load(open(estado))
            self.extra = j
            self.caixa, self.ultima_venda = j["caixa"], j["ultima_venda"]
            self.pos = {k: Posicao(**p) for k, p in j["pos"].items()}

    def abertas(self, modo):
        return [p for p in self.pos.values() if p.modo == modo]

    def alvo(self, m, mult):
        vagas = m["max_posicoes"] - len(self.abertas(m["nome"]))
        if vagas <= 0:
            return 0.0
        return min(self.caixa[m["nome"]], self.caixa[m["nome"]] / vagas * mult)

    def abrir(self, m, s, alvo, preco, qtd, valor, atr_, t, foto, fracao, degraus, stop=None):
        modo, esc = m["nome"], m["escada"]
        confirma = esc.get("tipo") == "confirmacao"
        self.caixa[modo] -= alvo  # reserva os 100% dessa moeda
        completo = valor >= alvo - 1e-9
        if confirma:
            piso = stop if stop is not None else preco - m["stop_atr"] * atr_
            prox = 0.0 if completo else preco * (1 + esc["confirma"])
        else:
            piso = preco - esc["distancia_atr"] * atr_ * (degraus - 1)
            prox = (preco - esc["distancia_atr"] * atr_) if degraus > 1 and not completo else 0.0
        p = Posicao(modo, s, qtd, preco, 0.0, preco, atr_, t, alvo=alvo, gasto=valor, fracao=fracao,
                    degraus=degraus, feitos=1, prox=prox, piso=piso, min_visto=preco, completo=completo,
                    confirma=confirma, foto=foto)
        p.stop = stop if stop is not None else (preco if completo else piso) - m["stop_atr"] * atr_
        self.pos[f"{modo}|{s}"] = p
        if completo:
            plano = "tudo de uma vez"
        elif confirma:
            plano = f"{fracao:.0%} agora, resto se subir a {prox:.6g}; stop {p.stop:.6g} (abaixo do suporte)"
        else:
            plano = f"{fracao:.0%} agora, até {degraus} degraus + resto no fundo"
        self.registrar("COMPRA", modo, s, preco, qtd, t, f"{valor:.2f} de {alvo:.2f} USDT ({plano})")
        return p

    def reforcar(self, chave, preco, qtd, valor, t, motivo, m):
        p = self.pos[chave]
        p.entrada = (p.entrada * p.qtd + preco * qtd) / (p.qtd + qtd)
        p.qtd += qtd
        p.gasto += valor
        if motivo in ("degrau", "confirmacao"):
            p.feitos += 1
        if motivo == "degrau":
            dist = m["escada"]["distancia_atr"] * p.atr
            p.prox = p.prox - dist if p.feitos < p.degraus else 0.0
        if motivo == "fundo" or p.gasto >= p.alvo - 1e-6:
            p.completo, p.prox = True, 0.0
            p.stop = max(p.stop, p.min_visto - p.atr)  # se perder o fundo, a tese estava errada
        self.registrar("REFORCO", p.modo, p.simbolo, preco, qtd, t,
                       f"{motivo}: +{valor:.2f} USDT | investido {p.gasto:.2f}/{p.alvo:.2f} | preço médio {p.entrada:.6g}")

    def fechar(self, chave, preco, t, motivo):
        p = self.pos.pop(chave)
        recebido = p.qtd * preco * (1 - C["taxa"])
        pnl = recebido - p.gasto
        self.caixa[p.modo] += recebido + (p.alvo - p.gasto)  # devolve a parte reservada não usada
        self.ultima_venda[chave] = t
        lucro, horas = pnl / p.gasto if p.gasto else 0.0, (t - p.desde) / 3600
        self.registrar("VENDA", p.modo, p.simbolo, preco, p.qtd, t,
                       f"{motivo} {lucro:+.2%} ({pnl:+.2f} USDT) em {horas:.1f}h")
        self.treinar({"tipo": "operacao", "modo": p.modo, "moeda": p.simbolo, "abriu": iso(p.desde), "fechou": iso(t),
                      "horas": round(horas, 2), "lucro_pct": round(lucro, 5), "pnl": round(pnl, 4), "motivo": motivo,
                      "degraus_feitos": p.feitos, "completo": p.completo, "investido_pct": round(p.gasto / p.alvo, 3) if p.alvo else 1,
                      "preco_medio": p.entrada, "preco_venda": preco,
                      "max_a_favor": round(p.topo / p.entrada - 1, 5), "max_contra": round(p.min_visto / p.entrada - 1, 5),
                      "entrada": p.foto})
        return pnl, lucro, horas

    def patrimonio(self, precos):
        return sum(self.caixa.values()) + sum(p.alvo - p.gasto + p.qtd * precos.get(p.simbolo, p.entrada)
                                              for p in self.pos.values())

    def treinar(self, reg):
        if self.treino:
            with open(self.treino, "a") as f:
                f.write(json.dumps(reg, ensure_ascii=False) + "\n")

    def registrar(self, tipo, modo, s, preco, qtd, t, obs):
        data = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(t))
        if self.falar:
            print(f"[{data}] {tipo:7} {modo:5} {s:12} preço {preco:.6g}  {obs}", flush=True)
        novo = not os.path.exists(self.log)
        with open(self.log, "a", newline="") as f:
            w = csv.writer(f)
            if novo:
                w.writerow(["data", "tipo", "modo", "moeda", "preco", "quantidade", "obs"])
            w.writerow([data, tipo, modo, s, preco, qtd, obs])

    def salvar(self, extra=None):
        if self.estado:
            json.dump({"caixa": self.caixa, "ultima_venda": self.ultima_venda,
                       "pos": {k: asdict(p) for k, p in self.pos.items()}, **(extra or {})},
                      open(self.estado, "w"), indent=2)


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))
