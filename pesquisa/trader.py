#!/usr/bin/env python3
"""
Trader em TEMPO REAL: day trade, swing e hold num processo só.

  python trader.py papel      -> preço real, ordens de mentira (padrão, não precisa de chave)
  python trader.py demo       -> ordens de verdade no Binance Demo Mode (saldo de mentira da Binance)
  python trader.py real       -> DINHEIRO REAL (precisa BINANCE_KEY e BINANCE_SECRET)
  python trader.py contexto   -> mostra a leitura atual de todas as camadas e sai

Ctrl+C / systemctl stop ... pausa (posições ficam salvas e com stop na Binance; rode de novo pra retomar)
arquivo PARAR .... o bot vende TUDO (inclusive hold) e desliga
Arquivos: operacoes_<modo>.csv (extrato), treino_<modo>.txt (base pra IA aprender), estado_<modo>.json
"""
import asyncio, os, sys, time
from collections import defaultdict
import pandas as pd
import ccxt.pro as ccxtpro
from config_modos import C, MODOS, FORA, TRAVAS, ATIVOS
from tecnica import preparar, sinal_tecnico, sinal_fundo, nota, foto_tecnica, mare_longa, mare_longa_em
from motor import (Carteira, aprovado, multiplicador, planejar, valor_degrau, degrau_pendente, checar_saida, iso)
import contexto as cx

TF_VIVO = "5m"  # velas recebidas ao vivo (servem de preço pra todos os modos)
ATV = {k: MODOS[k] for k in ATIVOS}  # modos ligados (config.ATIVOS)
_soma = sum(m["fatia"] for m in ATV.values())
FATIAS = {k: m["fatia"] / max(_soma, 1.0) for k, m in ATV.items()}  # se passar de 100%, divide proporcional


def hoje():
    return time.strftime("%Y-%m-%d")


def quadro(velas):
    df = pd.DataFrame(velas, columns=["ts", "open", "high", "low", "close", "vol"]).drop_duplicates("ts")
    df.index = cx.ns(pd.to_datetime(df.pop("ts"), unit="ms", utc=True))
    return df.sort_index()


class Trader:
    def __init__(self, modo):
        self.modo = modo
        cfg = {"enableRateLimit": True}
        if modo != "papel":
            pre = "BINANCE_DEMO_" if modo == "demo" else "BINANCE_"
            cfg.update(apiKey=os.environ[pre + "KEY"], secret=os.environ[pre + "SECRET"])
        self.ex = getattr(ccxtpro, C["exchange"])(cfg)
        if modo == "demo":
            if not hasattr(self.ex, "enable_demo_trading"):
                sys.exit(f"ccxt {getattr(ccxtpro, "__version__", "?")} é antigo demais pro modo demo da Binance; atualize o ccxt.")
            self.ex.enable_demo_trading(True)
        self.ctx = cx.Contexto()
        self.capital = TRAVAS["capital"][modo]
        self.cart = Carteira({k: self.capital * f for k, f in FATIAS.items()},
                             f"operacoes_{modo}.csv", f"estado_{modo}.json", f"treino_{modo}.txt")
        e = self.cart.extra
        self.stops_ex = e.get("stops_ex", {})
        self.dia, self.pnl_dia, self.ops_dia = e.get("dia", hoje()), e.get("pnl_dia", 0.0), e.get("ops_dia", 0)
        self.seguidas, self.pausa_ate = e.get("seguidas", 0), e.get("pausa_ate", 0.0)
        self.velas, self.lento, self.precos, self.preco_em = defaultdict(dict), {}, {}, {}
        self.ocupado, self.falhas, self.tarefas, self.vigiados = set(), defaultdict(int), set(), set()
        for k in MODOS:  # posição salva de um modo desligado continua sendo gerenciada até sair
            self.cart.caixa.setdefault(k, 0.0)
        self.universos, self.periodo = {k: [] for k in ATV}, {k: None for k in ATV}
        self.mare_l, self.mare_l_em = None, 0.0  # maré longa (BTC x média de 200 dias), 1x por hora
        if self.cart.pos:
            print(f"Retomando {len(self.cart.pos)} posição(ões): {', '.join(self.cart.pos)}")

    def salvar(self):
        self.cart.salvar({"stops_ex": self.stops_ex, "dia": self.dia, "pnl_dia": self.pnl_dia,
                          "ops_dia": self.ops_dia, "seguidas": self.seguidas, "pausa_ate": self.pausa_ate})

    def disparar(self, coro):
        t = asyncio.create_task(coro)
        self.tarefas.add(t)
        t.add_done_callback(self.tarefas.discard)

    # ---------- ordens na exchange ----------
    async def executar_compra(self, s, valor):
        if self.modo == "papel":
            preco = self.precos[s] * 1.0005  # "escorregão" estimado
            return preco, valor * (1 - C["taxa"]) / preco
        o = await self.ex.create_market_buy_order_with_cost(s, float(self.ex.cost_to_precision(s, valor)))
        if not o.get("average") or not o.get("filled"):
            o = await self.ex.fetch_order(o["id"], s)
        base = self.ex.markets[s]["base"]
        taxas = o.get("fees") or [o.get("fee") or {}]
        return float(o["average"]), float(o["filled"]) - sum((f.get("cost") or 0) for f in taxas if f and f.get("currency") == base)

    async def executar_venda(self, s, qtd):
        if self.modo == "papel":
            return self.precos[s] * 0.9995
        livre = (await self.ex.fetch_balance())["free"].get(self.ex.markets[s]["base"], 0) or 0
        o = await self.ex.create_market_sell_order(s, float(self.ex.amount_to_precision(s, min(qtd, livre))))
        if not o.get("average"):
            o = await self.ex.fetch_order(o["id"], s)
        return float(o["average"])

    async def usdt_livre(self, valor):
        if self.modo == "papel":
            return valor
        livre = (await self.ex.fetch_balance())["free"].get(C["moeda_base"], 0) or 0
        return min(valor, livre * 0.98)

    async def cancelar_stop_ex(self, chave):
        """Cancela o stop de emergência. Se ele já tinha executado, devolve o preço da venda."""
        oid = self.stops_ex.get(chave)
        if not oid:
            return None
        s = chave.split("|")[1]
        try:
            await self.ex.cancel_order(oid, s)
            self.stops_ex.pop(chave, None)
            return None
        except Exception:
            o = await self.ex.fetch_order(oid, s)
            if o.get("status") in ("closed", "canceled", "expired", "rejected"):
                self.stops_ex.pop(chave, None)
                return float(o.get("average") or o.get("price")) if o["status"] == "closed" else None
            raise

    async def renovar_stop_ex(self, chave):
        if self.modo == "papel" or not TRAVAS["stop_na_exchange"] or chave not in self.cart.pos:
            return
        if await self.cancelar_stop_ex(chave):
            print(f"!!! o stop da Binance de {chave} executou durante um reforço. Confira a posição na Binance.", flush=True)
        p, s = self.cart.pos[chave], chave.split("|")[1]
        preco = p.stop - p.atr  # um pouco abaixo do stop do bot
        try:
            o = await self.ex.create_order(s, "limit", "sell", float(self.ex.amount_to_precision(s, p.qtd)),
                                           float(self.ex.price_to_precision(s, preco * 0.99)),
                                           {"stopLossPrice": float(self.ex.price_to_precision(s, preco)), "timeInForce": "GTC"})
            self.stops_ex[chave] = o["id"]
        except Exception as e:
            print(f"aviso: stop de emergência recusado em {s} ({e}); fica só o stop do bot", flush=True)

    # ---------- compra / reforço / venda ----------
    async def abrir(self, m, s, at, ant, mo, g):
        stop = float(at["sup_lo"]) * (1 - m["suporte"]["stop_abaixo"]) if m.get("suporte") else None
        chave = f"{m['nome']}|{s}"
        alvo = self.cart.alvo(m, multiplicador(m, g))
        if alvo < TRAVAS["ordem_min"] or chave in self.ocupado:
            return False
        fr, n = planejar(alvo, m)
        valor = await self.usdt_livre(alvo * fr)
        if valor < TRAVAS["ordem_min"]:
            return False
        self.ocupado.add(chave)
        try:
            preco, qtd = await self.executar_compra(s, valor)
            foto = {**foto_tecnica(ant, at), **self.ctx.foto(s), "mult": round(multiplicador(m, g), 3), "mare": g.get("mare")}
            self.cart.abrir(m, s, alvo, preco, qtd, valor, float(at["atr"]), time.time(), foto, fr, n, stop)
            self.ops_dia += 1
            await self.renovar_stop_ex(chave)
            self.salvar()
            return True
        except Exception as e:
            print(f"erro ao comprar {s}: {e}", flush=True)
            return False
        finally:
            self.ocupado.discard(chave)

    async def reforcar(self, chave, motivo):
        p = self.cart.pos.get(chave)
        if not p or chave in self.ocupado:
            return
        self.ocupado.add(chave)
        try:
            valor = await self.usdt_livre(valor_degrau(p) if motivo == "degrau" else p.alvo - p.gasto)
            if valor < TRAVAS["ordem_min"]:
                if motivo == "degrau":  # sem saldo pro degrau: desiste dos próximos
                    p.prox = 0.0
                return
            preco, qtd = await self.executar_compra(p.simbolo, valor)
            self.cart.reforcar(chave, preco, qtd, valor, time.time(), "confirmacao" if p.confirma and motivo == "degrau"
                               else motivo, MODOS[p.modo])
            await self.renovar_stop_ex(chave)
            self.salvar()
        except Exception as e:
            print(f"erro no reforço de {chave}: {e}", flush=True)
        finally:
            self.ocupado.discard(chave)

    async def vender(self, chave, motivo):
        if chave in self.ocupado or chave not in self.cart.pos:
            return
        self.ocupado.add(chave)
        try:
            p = self.cart.pos[chave]
            preco = await self.cancelar_stop_ex(chave)
            if preco:
                motivo = "stop_da_binance"
            else:
                preco = await self.executar_venda(p.simbolo, p.qtd)
            pnl, _, _ = self.cart.fechar(chave, preco, time.time(), motivo)
            if p.modo != "hold":
                self.pnl_dia += pnl
                self.seguidas = self.seguidas + 1 if pnl < 0 else 0
                if self.seguidas >= TRAVAS["perdas_seguidas"]:
                    self.pausa_ate, self.seguidas = time.time() + TRAVAS["pausa_min"] * 60, 0
                    print(f"{TRAVAS['perdas_seguidas']} perdas seguidas: pausa de {TRAVAS['pausa_min']} min", flush=True)
            self.falhas.pop(chave, None)
            self.salvar()
        except Exception as e:
            self.falhas[chave] += 1
            print(f"erro ao vender {chave} (tentativa {self.falhas[chave]}): {e}", flush=True)
            if self.falhas[chave] >= 5:
                print(f"!!! NÃO CONSEGUI VENDER {chave}. Confira na Binance e venda manualmente. "
                      f"Vou parar de gerenciar essa posição.", flush=True)
                self.cart.pos.pop(chave, None)
                self.stops_ex.pop(chave, None)
                self.salvar()
        finally:
            self.ocupado.discard(chave)

    async def vender_modos(self, modos, motivo):
        for chave, p in list(self.cart.pos.items()):
            if p.modo in modos:
                await self.vender(chave, motivo)

    # ---------- travas ----------
    def virar_dia(self):
        if hoje() != self.dia:
            self.dia, self.pnl_dia, self.ops_dia = hoje(), 0.0, 0

    def pnl_aberto(self):  # tudo menos o hold
        return sum(p.qtd * self.precos.get(p.simbolo, p.entrada) * (1 - C["taxa"]) - p.gasto
                   for p in self.cart.pos.values() if p.modo != "hold")

    def limite_dia(self):
        return -TRAVAS["perda_dia_max"] * self.capital

    def pode_operar(self, nome):
        self.virar_dia()
        if self.ops_dia >= TRAVAS["max_ops_dia"]:
            return False
        if nome == "hold":  # o hold não obedece às travas do dia a dia, só ao limite de operações
            return True
        return time.time() >= self.pausa_ate and self.pnl_dia > self.limite_dia()

    # ---------- dados ----------
    async def candles(self, m, s):
        """Velas fechadas do modo (day vem do websocket; swing/hold buscados no fechamento da vela)."""
        tf = self.ex.parse_timeframe(m["tf"])
        agora = time.time() * 1000
        if m["tf"] == TF_VIVO:
            velas = sorted(c for ts, c in self.velas[s].items() if ts + tf * 1000 <= agora)
        else:
            velas = [c for c in await self.ex.fetch_ohlcv(s, m["tf"], limit=m["janela_topo"] + 100) if c[0] + tf * 1000 <= agora]
        if len(velas) < m["janela_topo"] + 50 or agora - velas[-1][0] > 3 * tf * 1000:
            return None  # pouco histórico ou dados atrasados
        chave, periodo = f"{m['nome']}|{s}", int(time.time() // self.ex.parse_timeframe(m["tf_tendencia"]))
        if self.lento.get(chave, (None,))[0] != periodo:
            hist_l = max(m["media_longa"] + m["janela_tendencia"], m.get("suporte", {}).get("janela", 0)) + 10
            self.lento[chave] = (periodo, quadro(await self.ex.fetch_ohlcv(s, m["tf_tendencia"], limit=hist_l)))
        return preparar(self.lento[chave][1], quadro(velas), m)

    async def vigiar(self, s):
        """Websocket da moeda: atualiza preço a cada negócio e confere degraus e saídas na hora."""
        if s in self.vigiados:
            return
        self.vigiados.add(s)
        while True:
            try:
                if not self.velas[s]:
                    for c in await self.ex.fetch_ohlcv(s, TF_VIVO, limit=MODOS["day"]["janela_topo"] + 150):
                        self.velas[s][c[0]] = c
                for c in await self.ex.watch_ohlcv(s, TF_VIVO):
                    self.velas[s][c[0]] = c
                    self.precos[s], self.preco_em[s] = c[4], time.time()
                if len(self.velas[s]) > 700:
                    for ts in sorted(self.velas[s])[:-500]:
                        del self.velas[s][ts]
                self.ao_preco(s)
            except Exception as e:
                print(f"[websocket] {s}: {e}; reconectando em 5s", flush=True)
                await asyncio.sleep(5)

    def ao_preco(self, s):
        if s not in self.precos:
            return
        preco, agora = self.precos[s], time.time()
        for chave, p in list(self.cart.pos.items()):
            if p.simbolo != s or chave in self.ocupado:
                continue
            if self.ctx.moeda(s).get("veto"):
                self.disparar(self.vender(chave, "noticia_grave"))
            elif motivo := checar_saida(p, MODOS[p.modo], preco, preco, agora):
                self.disparar(self.vender(chave, motivo))
            elif degrau_pendente(p, preco, preco):
                self.disparar(self.reforcar(chave, "degrau"))

    # ---------- laços ----------
    async def laco_entradas(self):
        tf = self.ex.parse_timeframe(TF_VIVO)
        while True:
            await asyncio.sleep(tf - time.time() % tf + 3)  # 3s depois que a vela de 5 min fecha
            for nome, m in ATV.items():
                periodo = int(time.time() // self.ex.parse_timeframe(m["tf"]))
                if periodo != self.periodo[nome]:
                    self.periodo[nome] = periodo
                    try:
                        await self.avaliar(m)
                    except Exception as e:
                        print(f"erro avaliando {nome}: {e}", flush=True)

    async def mare(self):  # quanto o BTC andou nas últimas 72h
        try:
            c = await self.ex.fetch_ohlcv("BTC/USDT", "1h", limit=80)
            return c[-1][4] / c[-73][4] - 1 if len(c) >= 73 else None
        except Exception:
            return None

    async def mare_200(self):
        """O BTC fechou o dia anterior acima da média de 200 dias? Recalcula no máximo 1x por hora.
        Sem conseguir ler, devolve None (o comitê trata como bloqueio)."""
        if time.time() - self.mare_l_em < 3600:
            return self.mare_l
        self.mare_l_em = time.time()
        try:
            dia = quadro(await self.ex.fetch_ohlcv("BTC/USDT", "1d", limit=260))
            self.mare_l = mare_longa_em(mare_longa(dia), dia.index[-1])
        except Exception as e:
            print(f"aviso: não consegui calcular a maré longa ({e}); as compras ficam bloqueadas", flush=True)
            self.mare_l = None
        return self.mare_l

    async def avaliar(self, m):
        nome, g, cand = m["nome"], self.ctx.global_(), []
        if m.get("mare_min") is not None:
            g["mare"] = await self.mare()
        if m.get("mare_longa"):
            g["btc_acima_200"] = await self.mare_200()
        vagas = m["max_posicoes"] - len(self.cart.abertas(nome))
        for s in self.universos[nome]:
            chave = f"{nome}|{s}"
            p = self.cart.pos.get(chave)
            if p and p.completo:
                continue
            if not p and ((vagas <= 0) or time.time() - self.cart.ultima_venda.get(chave, 0) < m["espera_horas"] * 3600):
                continue
            df = await self.candles(m, s)
            if df is None:
                continue
            ant, at = df.iloc[-2], df.iloc[-1]
            if p:  # já está na escada: é o fundo?
                if m.get("usa_fundo", True) and sinal_fundo(m, ant, at, p):
                    self.disparar(self.reforcar(chave, "fundo"))
                continue
            if not sinal_tecnico(m, ant, at):
                continue
            mo = self.ctx.moeda(s)
            ok, motivo = aprovado(m, g, mo)
            if ok and not self.pode_operar(nome):
                ok, motivo = False, "travas_do_dia"
            reg = {"tipo": "sinal", "modo": nome, "moeda": s, "quando": iso(time.time()), "preco": float(at["close"]),
                   "tomado": ok, "motivo": motivo, "entrada": {**foto_tecnica(ant, at), **self.ctx.foto(s)}}
            if ok:
                cand.append((nota(m, at, mo), s, at, ant, mo, reg))
            else:
                self.cart.treinar(reg)
        cand.sort(key=lambda c: c[0], reverse=True)
        for i, (_, s, at, ant, mo, reg) in enumerate(cand):
            if i >= vagas:
                reg.update(tomado=False, motivo="sem_vaga")
            elif not await self.abrir(m, s, at, ant, mo, g):
                reg.update(tomado=False, motivo="sem_saldo_ou_erro")
            self.cart.treinar(reg)

    async def laco_seguranca(self):
        t_status = t_stops = t_univ = 0
        while True:
            await asyncio.sleep(10)
            try:
                agora = time.time()
                if os.path.exists(TRAVAS["arquivo_parar"]):
                    print("Arquivo PARAR encontrado: vendendo tudo e desligando.", flush=True)
                    await self.vender_modos(MODOS, "parada_manual")
                    os.remove(TRAVAS["arquivo_parar"])
                    return
                self.virar_dia()
                if any(p.modo != "hold" for p in self.cart.pos.values()) and \
                        self.pnl_dia + self.pnl_aberto() <= self.limite_dia():
                    print("Limite de perda do dia: vendendo tudo menos o hold e parando até amanhã.", flush=True)
                    await self.vender_modos([k for k in MODOS if k != "hold"], "limite_perda_dia")
                    self.pnl_dia = min(self.pnl_dia, self.limite_dia())
                for s in {p.simbolo for p in self.cart.pos.values()}:  # websocket travado? usa o preço normal
                    if agora - self.preco_em.get(s, 0) > 60:
                        self.precos[s], self.preco_em[s] = (await self.ex.fetch_ticker(s))["last"], agora
                        self.ao_preco(s)
                if agora - t_stops > 30 and self.stops_ex:  # o stop da Binance executou sozinho?
                    t_stops = agora
                    for chave, oid in list(self.stops_ex.items()):
                        if (await self.ex.fetch_order(oid, chave.split("|")[1])).get("status") == "closed":
                            await self.vender(chave, "stop_da_binance")
                if agora - t_univ > 6 * 3600:
                    t_univ = agora
                    await self.atualizar_universos()
                if agora - t_status > 300:
                    t_status = agora
                    self.status()
                self.salvar()
            except Exception as e:
                print(f"erro na checagem de segurança: {e}", flush=True)

    def status(self):
        abertas = ", ".join(f"{p.modo}:{p.simbolo} {self.precos.get(p.simbolo, p.entrada) / p.entrada - 1:+.2%}"
                            f" ({p.gasto / p.alvo:.0%} investido)" for p in self.cart.pos.values())
        pausa = " | PAUSADO (só o hold segue)" if not self.pode_operar("day") else ""
        print(f"[{time.strftime('%H:%M')}] patrimônio {self.cart.patrimonio(self.precos):.2f} | dia "
              f"{self.pnl_dia + self.pnl_aberto():+.2f} USDT | {self.ctx.resumo()} | "
              f"abertas: {abertas or 'nenhuma'}{pausa}", flush=True)

    async def atualizar_universos(self):
        tk = await self.ex.fetch_tickers()
        lista = sorted(((t.get("quoteVolume") or 0, s) for s, t in tk.items()
                        if (mk := self.ex.markets.get(s)) and mk.get("spot") and mk.get("active")
                        and mk["quote"] == C["moeda_base"] and mk["base"] not in FORA), reverse=True)
        for nome, m in ATV.items():
            self.universos[nome] = ([s for s in m["universo_fixo"] if s in self.ex.markets] if m.get("universo_fixo")
                                    else [s for _, s in lista[:m["top_n"]]])
        todos = sorted({s for u in self.universos.values() for s in u} | {p.simbolo for p in self.cart.pos.values()})
        self.ctx.simbolos = todos
        for s in todos:
            self.disparar(self.vigiar(s))

    async def checar_chave(self):
        """Modo real: recusa chave que pode SACAR dinheiro."""
        try:
            r = await self.ex.sapi_get_account_apirestrictions()
        except Exception as e:
            print(f"aviso: não consegui conferir as permissões da chave ({e})")
            return
        if str(r.get("enableWithdrawals")).lower() == "true":
            sys.exit("A chave de API tem permissão de SAQUE. Desligue isso na Binance antes de usar o bot.")
        if str(r.get("ipRestrict")).lower() != "true":
            print("aviso: a chave não está travada por IP. Recomendo restringir ao IP da sua casa.")

    async def rodar(self):
        await self.ex.load_markets()
        if self.modo == "real":
            await self.checar_chave()
        if self.modo != "papel":
            livre = (await self.ex.fetch_balance())["free"].get(C["moeda_base"], 0) or 0
            print(f"Saldo livre: {livre:.2f} {C['moeda_base']} | o bot vai usar no máximo {self.capital:.2f}")
        await self.atualizar_universos()
        self.ctx.iniciar()
        agora = time.time()
        for nome, m in ATV.items():  # não reavalia a vela atual logo ao ligar
            self.periodo[nome] = int(agora // self.ex.parse_timeframe(m["tf"]))
        print(f"ccxt {getattr(ccxtpro, "__version__", "?")} | Python {sys.version.split()[0]}")
        print(f"Trader [{self.modo}] ao vivo com {len(self.ctx.simbolos)} moedas | capital {self.capital:.2f} USDT "
              f"({', '.join(f'{k} {f:.0%}' for k, f in FATIAS.items())})\n"
              f"Inbox do HEIMDALL: {os.path.abspath(C['inbox'])}\n", flush=True)
        entradas = asyncio.create_task(self.laco_entradas())
        try:
            await self.laco_seguranca()  # só termina com o arquivo PARAR
        finally:
            entradas.cancel()
            for t in list(self.tarefas):
                t.cancel()
            self.salvar()
            await self.ex.close()


def mostrar_contexto():
    import ccxt
    ex = ccxt.binance({"enableRateLimit": True})
    ex.load_markets()
    ctx = cx.Contexto()
    tk = ex.fetch_tickers()
    lista = sorted(((t.get("quoteVolume") or 0, s) for s, t in tk.items()
                    if (mk := ex.markets.get(s)) and mk.get("spot") and mk["quote"] == C["moeda_base"]
                    and mk["base"] not in FORA), reverse=True)
    ctx.simbolos = sorted({s for _, s in lista[:MODOS["swing"]["top_n"]]} | set(MODOS["hold"]["universo_fixo"])
                          | {s for s in MODOS["suporte"]["universo_fixo"] if s in ex.markets})
    print("Lendo todas as camadas (leva ~2 min por causa dos limites das APIs grátis)...\n")
    ctx.atualizar(forcar=True)
    print("\n" + ctx.resumo())
    hd = ctx.hd()
    print(f"HEIMDALL: {'ativo — ' + hd['texto'][:150] if hd else 'sem arquivo recente (usando feeds embutidos)'}")
    print("\nmoeda         fundamentos  notícias  alavancagem  em alta  veto")
    for s in ctx.simbolos:
        mo = ctx.moeda(s)
        f = "  ?" if mo["fund"] is None else f"{mo['fund']:.2f}"
        n = "  ?" if mo["noticia"] is None else f"{mo['noticia']:+.2f}"
        fr = "    ?" if mo["funding"] is None else f"{mo['funding'] * 100:+.3f}%"
        print(f"{s:13} {f:>11}  {n:>8}  {fr:>11}  {'sim' if mo['trending'] else '':>7}  {(mo['veto'] or '')[:50]}")


if __name__ == "__main__":
    modo = (sys.argv[1:] or ["papel"])[0]
    if modo == "contexto":
        sys.exit(mostrar_contexto())
    if modo not in ("papel", "demo", "real"):
        sys.exit(__doc__)
    if modo == "real":
        print(f"MODO REAL: o bot vai operar até {TRAVAS['capital']['real']:.2f} USDT de dinheiro de verdade.")
        frase = os.getenv("BOT_CONFIRMO_RISCO", "")  # pra rodar como serviço (sem terminal)
        if not frase and sys.stdin.isatty():
            frase = input("Digite EU ASSUMO O RISCO para continuar: ")
        if frase.strip().upper() != "EU ASSUMO O RISCO":
            sys.exit("Cancelado. Como serviço, coloque BOT_CONFIRMO_RISCO=EU ASSUMO O RISCO no .env")
    try:
        asyncio.run(Trader(modo).rodar())
    except KeyboardInterrupt:
        print("\nPausado. Posições ficam salvas (e com stop na Binance, se ativo). Rode de novo pra retomar.")
