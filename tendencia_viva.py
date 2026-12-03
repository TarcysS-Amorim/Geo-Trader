#!/usr/bin/env python3
"""
REGRA DOS 200 DIAS AO VIVO — as estratégias H2/H3 do longo_prazo.py rodando de verdade.

A decisão sai de sinal_tendencia.py, o MESMO módulo que o simulador usa: cada moeda tem um
"bolso" de USDT só dela; se o fechamento diário de ONTEM (a última vela diária JÁ FECHADA) está
acima da média de N dias, o bolso fica 100% comprado na moeda; se está abaixo, fica 100% em USDT.
No modo papel, TENDENCIA["aporte_semanal_papel"] ainda aporta toda segunda-feira (é a H3).

O script RODA UMA VEZ E SAI — feito pra ser agendado (veja nix/modulo.nix, 00:10 UTC).
Rodar duas vezes no mesmo dia não gera ordem repetida: a decisão é um ESTADO ("tem que estar
comprado" / "tem que estar em USDT"), e quando o bolso já está nesse estado nada é enviado.

  python tendencia_viva.py papel          preço real, ordens de mentira (padrão, sem chave)
  python tendencia_viva.py demo           ordens de verdade no Binance Demo Mode
  python tendencia_viva.py real           DINHEIRO REAL (BOT_CONFIRMO_RISCO + BINANCE_KEY
                                          com BINANCE_SECRET ou com BINANCE_PEM/Ed25519)
  python tendencia_viva.py demo --teste-ordem   compra 10 USDT de BTC e vende em seguida
  python tendencia_viva.py papel --religar      religa depois de uma parada por PARAR_TENDENCIA
  python tendencia_viva.py papel --status        mostra preço, média, decisão e bolsos; não opera
  python tendencia_viva.py papel --seco          decide e mostra, mas não envia nada
  python tendencia_viva.py papel --teste-aviso   só manda um aviso de teste pro celular

arquivo PARAR_TENDENCIA .... vende TUDO e desliga a estratégia
                             (pra religar: apague o arquivo e rode com --religar)
Arquivos: estado_tendencia_<modo>.json, operacoes_tendencia_<modo>.csv, log_tendencia_<modo>.txt

A IA (consulta_ia.py): depois que a regra decide, e só quando IA["nivel_ia"] não é "desligado",
o bot pergunta a opinião do cérebro e grava a conversa em agente/dados/consultas.jsonl. No nível
"sombra" a opinião é só registrada; a decisão final continua sendo a da regra, byte por byte.
"""
import csv, json, os, sys, time
import pandas as pd
from config import C, TRAVAS, TENDENCIA
from sinal_tendencia import decidir
import avisos
import consulta_ia

ESCORREGAO = 0.0005          # modo papel: 0,05% contra a gente, igual ao trader.py
FRASE_RISCO = "EU ASSUMO O RISCO"
PARAR = "PARAR_TENDENCIA"    # arquivo só desta estratégia (o PARAR do trader.py é outro)


def agora_utc():
    return pd.Timestamp.utcnow().tz_localize(None)


def quadro_diario(linhas, hoje):
    """Velas cruas da Binance -> quadro diário só com dias JÁ FECHADOS. A vela de hoje ainda está
    aberta e é jogada fora: é isso que garante que a decisão de hoje só usa dados até ontem."""
    df = pd.DataFrame(linhas, columns=["data", "open", "high", "low", "close", "vol"])
    idx = pd.DatetimeIndex(pd.to_datetime(df.pop("data"), unit="ms", utc=True))
    df.index = idx.tz_convert(None).normalize()
    return df[df.index < pd.Timestamp(hoje)].sort_index()


# ----------------------------------------------------------------- chaves
def ler_pem(caminho):
    """Lê o .pem da chave privada Ed25519 — e só é chamada na hora de montar a exchange.

    Recusa rodar (sem ler o arquivo) se ele estiver DENTRO da pasta do projeto, pra chave nenhuma
    acabar num commit; e recusa se a permissão passar de 600, porque .pem que o grupo ou o resto
    da máquina consegue ler já é chave vazada. O conteúdo não é guardado em lugar nenhum: vai
    direto pro ccxt e morre junto com o processo."""
    p = os.path.realpath(os.path.expanduser(caminho))
    projeto = os.path.dirname(os.path.realpath(__file__))
    for pasta in {projeto, os.path.realpath(os.getcwd())}:
        if p == pasta or p.startswith(pasta + os.sep):
            sys.exit(f"recusando: o .pem está dentro da pasta do projeto ({pasta}). "
                     f"Guarde a chave fora daqui, por exemplo em ~/.chaves/binance.pem")
    if not os.path.isfile(p):
        sys.exit(f"BINANCE_PEM aponta pra {p}, que não existe (ou não é arquivo)")
    modo_arquivo = os.stat(p).st_mode & 0o777
    if modo_arquivo & 0o177:                       # qualquer bit além de "dono lê e escreve"
        sys.exit(f"recusando: o .pem está com permissão {modo_arquivo:03o} (acima de 600). "
                 f"Conserte com: chmod 600 {p}")
    texto = open(p, encoding="utf-8").read().strip()
    if "PRIVATE KEY" not in texto:
        sys.exit("o arquivo do BINANCE_PEM não parece uma chave privada em PEM "
                 "(falta o cabeçalho -----BEGIN PRIVATE KEY-----)")
    return texto


def credenciais(modo):
    """O que o ccxt precisa pra assinar, nos modos demo e real. Dois jeitos:

      BINANCE_KEY + BINANCE_SECRET ... chave antiga, assinatura HMAC-SHA256;
      BINANCE_KEY + BINANCE_PEM ...... chave Ed25519, assinatura com a chave privada do .pem.

    No segundo caso o ccxt recebe o PEM como "secret": é assim que ele escolhe o Ed25519
    (ccxt/binance.py, sign(): se o secret tem "PRIVATE KEY" e é curto, assina com eddsa).
    Tendo os dois, o .pem ganha."""
    pre = "BINANCE_DEMO_" if modo == "demo" else "BINANCE_"
    chave = os.getenv(pre + "KEY", "").strip()
    segredo = os.getenv(pre + "SECRET", "").strip()
    pem = os.getenv(pre + "PEM", "").strip()
    if not chave:
        sys.exit(f"falta a variável de ambiente {pre}KEY")
    if not segredo and not pem:
        sys.exit(f"falta {pre}SECRET (chave antiga) ou {pre}PEM (caminho do .pem Ed25519)")
    if pem:
        if segredo:
            print(f"aviso: {pre}SECRET e {pre}PEM estão os dois definidos; usando o .pem (Ed25519).")
        return {"apiKey": chave, "secret": ler_pem(pem)}
    return {"apiKey": chave, "secret": segredo}


# ----------------------------------------------------------------- mercado
class Mercado:
    """Tudo que fala com a Binance fica aqui — nos testes isto é trocado por um dublê."""

    def __init__(self, modo):
        import ccxt
        self.modo = modo
        cfg = {"enableRateLimit": True}
        if modo != "papel":
            cfg.update(credenciais(modo))        # é aqui, e só aqui, que o .pem é lido
        self.ex = getattr(ccxt, C["exchange"])(cfg)
        if modo == "demo":
            if not hasattr(self.ex, "enable_demo_trading"):
                sys.exit(f"ccxt {getattr(ccxt, '__version__', '?')} é antigo demais pro modo demo da Binance.")
            self.ex.enable_demo_trading(True)
        self.ex.load_markets()
        if modo == "real":
            self.checar_chave()

    def checar_chave(self):
        """Modo real: recusa chave que pode SACAR dinheiro (igual ao trader.py)."""
        try:
            r = self.ex.sapi_get_account_apirestrictions()
        except Exception as e:
            print(f"aviso: não consegui conferir as permissões da chave ({e})")
            return
        if str(r.get("enableWithdrawals")).lower() == "true":
            sys.exit("A chave de API tem permissão de SAQUE. Desligue isso na Binance antes de usar o bot.")
        if str(r.get("ipRestrict")).lower() != "true":
            print("aviso: a chave não está travada por IP. Recomendo restringir ao IP da sua casa.")

    def velas_fechadas(self, simbolo, n):
        return quadro_diario(self.ex.fetch_ohlcv(simbolo, "1d", limit=n + 5), agora_utc().normalize())

    def preco(self, simbolo):
        t = self.ex.fetch_ticker(simbolo)
        return float(t.get("last") or t.get("close"))

    def minimo(self, simbolo):
        """Menor ordem aceita: o mínimo da Binance ou o do config, o que for maior."""
        lim = (self.ex.markets.get(simbolo) or {}).get("limits", {}).get("cost", {}) or {}
        return max(float(TRAVAS["ordem_min"]), float(lim.get("min") or 0))

    def saldo_livre(self, moeda):
        if self.modo == "papel":
            return float("inf")
        return float((self.ex.fetch_balance())["free"].get(moeda, 0) or 0)

    def comprar(self, simbolo, valor):
        """Devolve (preço, quantidade que entrou na carteira, valor gasto)."""
        if self.modo == "papel":
            preco = self.preco(simbolo) * (1 + ESCORREGAO)
            return preco, valor * (1 - C["taxa"]) / preco, valor
        custo = float(self.ex.cost_to_precision(simbolo, valor))
        o = self.ex.create_market_buy_order_with_cost(simbolo, custo)
        if not o.get("average") or not o.get("filled"):
            o = self.ex.fetch_order(o["id"], simbolo)
        base = self.ex.markets[simbolo]["base"]
        taxas = o.get("fees") or [o.get("fee") or {}]
        pagas = sum((f.get("cost") or 0) for f in taxas if f and f.get("currency") == base)
        return float(o["average"]), float(o["filled"]) - pagas, float(o.get("cost") or custo)

    def vender(self, simbolo, qtd):
        """Devolve (preço, quantidade vendida, valor recebido)."""
        if self.modo == "papel":
            preco = self.preco(simbolo) * (1 - ESCORREGAO)
            return preco, qtd, qtd * preco * (1 - C["taxa"])
        q = float(self.ex.amount_to_precision(simbolo, qtd))
        o = self.ex.create_market_sell_order(simbolo, q)
        if not o.get("average"):
            o = self.ex.fetch_order(o["id"], simbolo)
        preco = float(o["average"])
        return preco, float(o.get("filled") or q), float(o.get("cost") or q * preco) * (1 - C["taxa"])


# ----------------------------------------------------------------- estado
def caminho_estado(modo):
    return f"estado_tendencia_{modo}.json"


def estado_novo(modo):
    cap = float(TENDENCIA["capital"][modo])
    return {"modo": modo, "criado": agora_utc().isoformat(timespec="seconds"), "desligado": False,
            "aportado": cap, "ultimo_aporte": None,
            "bolsos": {s: {"caixa": cap * fatia, "unidades": 0.0, "custo": 0.0,
                           "ultima_vela": None, "ultima_acao": None}
                       for s, fatia in TENDENCIA["moedas"].items()}}


def ler_estado(modo):
    arq = caminho_estado(modo)
    if not os.path.exists(arq):
        return estado_novo(modo), True
    with open(arq, encoding="utf-8") as f:
        e = json.load(f)
    for s, fatia in TENDENCIA["moedas"].items():       # moeda nova no config entra zerada
        e.setdefault("bolsos", {}).setdefault(
            s, {"caixa": 0.0, "unidades": 0.0, "custo": 0.0, "ultima_vela": None, "ultima_acao": None})
        e["bolsos"][s].setdefault("custo", 0.0)
    e.setdefault("aportado", float(TENDENCIA["capital"][modo]))
    e.setdefault("desligado", False)
    e.setdefault("ultimo_aporte", None)
    return e, False


def gravar_estado(modo, e):
    arq = caminho_estado(modo)
    tmp = arq + ".tmp"
    e["atualizado"] = agora_utc().isoformat(timespec="seconds")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(e, f, indent=2, ensure_ascii=False)
    os.replace(tmp, arq)                                # troca atômica: nunca fica pela metade


# ----------------------------------------------------------------- registros
def anotar(modo, **campos):
    """Uma linha por decisão em log_tendencia_<modo>.txt."""
    campos = {"data": agora_utc().isoformat(timespec="seconds"), **campos}
    linha = " | ".join(f"{k}={v}" for k, v in campos.items())
    with open(f"log_tendencia_{modo}.txt", "a", encoding="utf-8") as f:
        f.write(linha + "\n")
    print(linha, flush=True)


COLUNAS = ["data", "modo", "moeda", "lado", "preco", "quantidade", "valor", "media", "motivo"]


def anotar_ordem(modo, **campos):
    """Uma linha por ordem em operacoes_tendencia_<modo>.csv."""
    arq = f"operacoes_tendencia_{modo}.csv"
    novo = not os.path.exists(arq)
    with open(arq, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUNAS)
        if novo:
            w.writeheader()
        w.writerow({"data": agora_utc().isoformat(timespec="seconds"), "modo": modo, **campos})


# ----------------------------------------------------------------- execução
def executar_compra(mer, modo, s, bolso, motivo, media, seco, aviso=None):
    valor = bolso["caixa"]
    minimo = mer.minimo(s)
    if valor < minimo:
        anotar(modo, moeda=s, decisao="comprar", feito="nao", motivo=f"caixa {valor:.2f} < minimo {minimo:.2f}")
        return 0
    if modo != "papel":                                  # nunca gastar mais do que existe na conta
        livre = mer.saldo_livre(C["moeda_base"])
        valor = min(valor, livre * 0.98)
        if valor < minimo:
            anotar(modo, moeda=s, decisao="comprar", feito="nao",
                   motivo=f"saldo livre {livre:.2f} {C['moeda_base']} insuficiente")
            return 0
    if seco:
        anotar(modo, moeda=s, decisao="comprar", feito="nao", motivo=f"--seco (gastaria {valor:.2f})")
        return 0
    preco, qtd, gasto = mer.comprar(s, valor)
    bolso["caixa"] = max(0.0, bolso["caixa"] - gasto)
    bolso["unidades"] += qtd
    bolso["custo"] += gasto
    anotar_ordem(modo, moeda=s, lado="compra", preco=round(preco, 8), quantidade=round(qtd, 10),
                 valor=round(gasto, 6), media=round(media, 8) if media else "", motivo=motivo)
    anotar(modo, moeda=s, decisao="comprar", feito="sim", preco=round(preco, 2),
           quantidade=round(qtd, 10), valor=round(gasto, 2), motivo=motivo)
    if aviso:
        aviso.compra(s, preco, gasto)                    # falhar aqui não muda nada do que já foi feito
    return 1


def executar_venda(mer, modo, s, bolso, motivo, media, seco, aviso=None):
    qtd = bolso["unidades"]
    if qtd <= 0:
        return 0
    if modo != "papel":                                  # vender SÓ o que o bot comprou
        livre = mer.saldo_livre(s.split("/")[0])
        qtd = min(qtd, livre)
        if qtd <= 0:
            anotar(modo, moeda=s, decisao="vender", feito="nao", motivo="nada livre na conta")
            return 0
    if seco:
        anotar(modo, moeda=s, decisao="vender", feito="nao", motivo=f"--seco (venderia {qtd:.10f})")
        return 0
    preco, vendidas, recebido = mer.vender(s, qtd)
    bolso["unidades"] = max(0.0, bolso["unidades"] - vendidas)
    bolso["caixa"] += recebido
    bolso["custo"] = 0.0 if bolso["unidades"] <= 0 else bolso["custo"]
    anotar_ordem(modo, moeda=s, lado="venda", preco=round(preco, 8), quantidade=round(vendidas, 10),
                 valor=round(recebido, 6), media=round(media, 8) if media else "", motivo=motivo)
    anotar(modo, moeda=s, decisao="vender", feito="sim", preco=round(preco, 2),
           quantidade=round(vendidas, 10), valor=round(recebido, 2), motivo=motivo)
    if aviso:
        aviso.venda(s, preco, recebido)                  # falhar aqui não muda nada do que já foi feito
    return 1


def aportar(modo, e, hoje):
    """Modo papel: aporte semanal da H3, uma vez por segunda-feira (idempotente pela data)."""
    valor = float(TENDENCIA.get("aporte_semanal_papel") or 0)
    if modo != "papel" or valor <= 0 or hoje.weekday() != 0:
        return False
    marca = hoje.strftime("%Y-%m-%d")
    if e.get("ultimo_aporte") == marca:
        return False
    for s, fatia in TENDENCIA["moedas"].items():
        e["bolsos"][s]["caixa"] += valor * fatia
    e["aportado"] += valor
    e["ultimo_aporte"] = marca
    anotar(modo, decisao="aporte", feito="sim", valor=valor, motivo=f"segunda-feira {marca}")
    return True


def parar_tudo(mer, modo, e, seco, aviso=None):
    """Arquivo PARAR: vende tudo e desliga a estratégia."""
    anotar(modo, decisao="PARAR", motivo=f"arquivo {PARAR} encontrado")
    n = 0
    for s, bolso in e["bolsos"].items():
        if bolso["unidades"] > 0:
            n += executar_venda(mer, modo, s, bolso, "parada_manual", None, seco, aviso)
    if not seco:
        e["desligado"] = True
        gravar_estado(modo, e)
    anotar(modo, decisao="PARAR", feito="sim", motivo=f"{n} venda(s); estratégia desligada "
                                                      f"(apague o {PARAR} e rode com --religar)")
    return n


# ----------------------------------------------------------------- uma rodada
def rodar(modo, mercado=None, seco=False, religar=False, hoje=None, aviso=None):
    """Uma passada só. Devolve (nº de ordens enviadas, estado).
    "hoje" existe só pros testes fazerem replay dia a dia; em produção vem do relógio.
    "aviso" é o avisos.Avisos da rodada; se não vier, é montado aqui (desligado sem NTFY_TOPICO)."""
    e, primeiro = ler_estado(modo)
    if aviso is None:
        aviso = avisos.Avisos(modo, log=lambda **campos: anotar(modo, **campos))
        aviso.anunciar_estado()
    if religar and e.get("desligado"):
        e["desligado"] = False
        anotar(modo, decisao="religar", feito="sim", motivo="estratégia reativada")
    mer = mercado or Mercado(modo)
    hoje = agora_utc().normalize() if hoje is None else pd.Timestamp(hoje).normalize()

    if os.path.exists(PARAR):
        return parar_tudo(mer, modo, e, seco, aviso), e
    if e.get("desligado"):
        anotar(modo, decisao="nada", motivo=f"desligada por um {PARAR} anterior; use --religar")
        return 0, e
    if primeiro:
        anotar(modo, decisao="inicio", motivo=f"estado novo com {e['aportado']:.2f} {C['moeda_base']} "
                                              f"em {len(e['bolsos'])} bolso(s)")

    aportar(modo, e, hoje)
    n = 0
    for s in TENDENCIA["moedas"]:
        bolso = e["bolsos"][s]
        try:
            diario = mer.velas_fechadas(s, TENDENCIA["media"])
            alvo, data, fech, media = decidir(diario, TENDENCIA["media"])
        except Exception as exc:
            anotar(modo, moeda=s, decisao="erro", motivo=f"não consegui as velas/decisão: {exc}")
            aviso.erro(f"não consegui as velas/decisão: {exc}", moeda=s)
            continue
        vela = None if data is None else pd.Timestamp(data).strftime("%Y-%m-%d")
        if alvo is None:
            anotar(modo, moeda=s, vela=vela, decisao="nada",
                   motivo=f"sem média de {TENDENCIA['media']} dias ainda")
            continue
        tem = bolso["unidades"] > 0
        base = dict(moeda=s, vela=vela, preco=round(fech, 2), media=round(media, 2),
                    alvo="comprado" if alvo else "USDT", agora="comprado" if tem else "USDT")

        # A REGRA DECIDE PRIMEIRO, sozinha. Só depois a IA é consultada — e ela nunca recebe
        # esta decisão (o `consulta_ia` monta a pergunta com a lista branca do fatos.py).
        # Nos níveis "desligado" e "sombra", `acao` é sempre igual a `acao_regra`.
        acao_regra = consulta_ia.acao_da_regra(alvo, tem)
        acao, consulta = consulta_ia.consultar(s, diario, acao_regra, modo=modo, preco=fech)
        if consulta:
            r = consulta.get("resposta") or {}
            anotar(modo, moeda=s, decisao="ia", nivel=consulta["nivel"],
                   ia=r.get("acao", "—"), confianca=r.get("confianca", "—"),
                   regra=acao_regra, final=acao, motivo=consulta["motivo_final"])

        if acao == "nada":
            motivo = ("o bolso já está no estado certo" if acao_regra == "nada"
                      else "compra segurada pelo freio da IA")
            anotar(modo, **base, decisao="nada", motivo=motivo)
        elif acao == "comprar":
            anotar(modo, **base, decisao="comprar", motivo="fechamento de ontem acima da média")
            n += executar_compra(mer, modo, s, bolso, "acima_da_media", media, seco, aviso)
        else:
            anotar(modo, **base, decisao="vender", motivo="fechamento de ontem abaixo da média")
            n += executar_venda(mer, modo, s, bolso, "abaixo_da_media", media, seco, aviso)
        bolso["ultima_vela"] = vela
        bolso["ultima_acao"] = "comprado" if bolso["unidades"] > 0 else "USDT"

    if not seco:
        gravar_estado(modo, e)
    resumo(mer, modo, e, n)
    return n, e


def resumo(mer, modo, e, n):
    total = 0.0
    partes = []
    for s, b in e["bolsos"].items():
        try:
            pr = mer.preco(s) if b["unidades"] > 0 else 0.0
        except Exception:
            pr = 0.0
        v = b["caixa"] + b["unidades"] * pr
        total += v
        partes.append(f"{s}: {v:.2f} ({'comprado' if b['unidades'] > 0 else 'USDT'})")
    ap = e.get("aportado", 0.0)
    anotar(modo, decisao="resumo", ordens=n, patrimonio=round(total, 2), aportado=round(ap, 2),
           retorno=f"{total / ap - 1:+.2%}" if ap else "—", bolsos="; ".join(partes))


# ----------------------------------------------------------------- status (não opera)
def status(modo, mercado=None):
    """Mostra preço, média, a decisão de hoje e os bolsos. Não envia ordem, não grava estado,
    não escreve no log."""
    e, primeiro = ler_estado(modo)
    mer = mercado or Mercado(modo)
    print(f"estratégia da média de {TENDENCIA['media']} dias | modo {modo} | "
          f"{'estado novo (nunca rodou)' if primeiro else 'estado em ' + caminho_estado(modo)}")
    if e.get("desligado"):
        print(f"  ATENÇÃO: desligada por um {PARAR} anterior. Pra religar: apague o arquivo e rode --religar")
    if os.path.exists(PARAR):
        print(f"  ATENÇÃO: o arquivo {PARAR} existe. A próxima execução vende tudo e desliga.")
    total = 0.0
    for s, fatia in TENDENCIA["moedas"].items():
        b = e["bolsos"][s]
        try:
            diario = mer.velas_fechadas(s, TENDENCIA["media"])
            alvo, data, fech, media = decidir(diario, TENDENCIA["media"])
            preco = mer.preco(s)
        except Exception as exc:
            print(f"  {s:<10} erro ao consultar: {exc}")
            continue
        valor = b["caixa"] + b["unidades"] * preco
        total += valor
        tem = b["unidades"] > 0
        alvo_txt = "—" if alvo is None else ("comprado" if alvo else "USDT")
        print(f"  {s:<10} fatia {fatia:.0%}")
        print(f"    preço agora .......... {preco:,.2f}")
        print(f"    última vela fechada .. {pd.Timestamp(data).date() if data is not None else '—'} "
              f"fechou em {fech:,.2f}" if fech else "    última vela fechada .. —")
        print(f"    média de {TENDENCIA['media']} dias ..... {media:,.2f}" if media else
              f"    média de {TENDENCIA['media']} dias ..... sem histórico suficiente")
        if media:
            print(f"    fechamento vs média .. {fech / media - 1:+.2%}")
        print(f"    decisão de hoje ...... {alvo_txt}  (bolso está em {'comprado' if tem else 'USDT'})"
              f"{'  -> vai operar' if (alvo is not None and alvo != tem) else '  -> nada a fazer'}")
        print(f"    bolso ................ {b['caixa']:.2f} {C['moeda_base']} em caixa + "
              f"{b['unidades']:.10f} {s.split('/')[0]} = {valor:.2f} {C['moeda_base']}")
    ap = e.get("aportado", 0.0)
    print(f"  TOTAL .................. {total:.2f} {C['moeda_base']} | aportado {ap:.2f} | "
          f"retorno {total / ap - 1:+.2%}" if ap else f"  TOTAL .................. {total:.2f}")
    if modo == "papel" and float(TENDENCIA.get("aporte_semanal_papel") or 0) > 0:
        print(f"  aporte semanal do papel: {TENDENCIA['aporte_semanal_papel']:.2f} toda segunda "
              f"(último: {e.get('ultimo_aporte') or 'nenhum'})")
    return 0


# ----------------------------------------------------------------- teste de ordem (só demo)
def teste_ordem(valor=10.0, simbolo="BTC/USDT"):
    """Compra uma ponta mínima e vende em seguida, só pra ver se o caminho das ordens funciona."""
    mer = Mercado("demo")
    minimo = mer.minimo(simbolo)
    if valor < minimo:
        sys.exit(f"o mínimo da Binance pra {simbolo} é {minimo:.2f}; 10 USDT não dá")
    print(f"comprando {valor:.2f} {C['moeda_base']} de {simbolo} no DEMO...", flush=True)
    preco, qtd, gasto = mer.comprar(simbolo, valor)
    anotar_ordem("demo", moeda=simbolo, lado="compra", preco=round(preco, 8), quantidade=round(qtd, 10),
                 valor=round(gasto, 6), media="", motivo="teste_ordem")
    print(f"  comprado: {qtd:.10f} a {preco:.2f} (gastou {gasto:.2f})", flush=True)
    time.sleep(1)
    print(f"vendendo {qtd:.10f} de volta...", flush=True)
    pv, vendidas, recebido = mer.vender(simbolo, qtd)
    anotar_ordem("demo", moeda=simbolo, lado="venda", preco=round(pv, 8), quantidade=round(vendidas, 10),
                 valor=round(recebido, 6), media="", motivo="teste_ordem")
    print(f"  vendido: {vendidas:.10f} a {pv:.2f} (recebeu {recebido:.2f})", flush=True)
    print(f"ida e volta: {recebido - gasto:+.4f} {C['moeda_base']} (taxas + spread)")
    return 0


# ----------------------------------------------------------------- teste de aviso
def teste_aviso(modo):
    """O --teste-aviso: manda UMA notificação e sai. Não lê estado, não fala com a Binance."""
    aviso = avisos.Avisos(modo, log=lambda **campos: print(" | ".join(f"{k}={v}" for k, v in campos.items())))
    if not aviso.anunciar_estado():
        print("avisos desligados: ponha NTFY_TOPICO=<seu-topico> no .env (veja o README).")
        return 1
    print(f"mandando um aviso de teste pro tópico do ntfy (modo {modo})...", flush=True)
    if aviso.teste():
        print("aviso enviado. Se não chegou, confira o tópico no app do celular.")
        return 0
    print("não consegui enviar o aviso (o motivo saiu acima). O bot seguiria funcionando assim mesmo.")
    return 1


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    op = {a for a in argv if a.startswith("--")}
    if op - {"--teste-ordem", "--seco", "--religar", "--status", "--teste-aviso"}:
        sys.exit(__doc__)
    modo = (args or ["papel"])[0]
    if modo not in ("papel", "demo", "real"):
        sys.exit(__doc__)
    if "--status" in op:
        return status(modo)
    if "--teste-aviso" in op:
        return teste_aviso(modo)
    if "--teste-ordem" in op:
        if modo != "demo":
            sys.exit("--teste-ordem só funciona no modo demo")
        return teste_ordem()
    if modo == "real":
        print(f"MODO REAL: a estratégia vai operar até {TENDENCIA['capital']['real']:.2f} "
              f"{C['moeda_base']} de dinheiro de verdade.")
        frase = os.getenv("BOT_CONFIRMO_RISCO", "")
        if not frase and sys.stdin.isatty():
            frase = input(f"Digite {FRASE_RISCO} para continuar: ")
        if frase.strip().upper() != FRASE_RISCO:
            sys.exit(f"Cancelado. Como serviço, coloque BOT_CONFIRMO_RISCO={FRASE_RISCO} no .env")
    aviso = avisos.Avisos(modo, log=lambda **campos: anotar(modo, **campos))
    aviso.anunciar_estado()
    try:
        rodar(modo, seco="--seco" in op, religar="--religar" in op, aviso=aviso)
    except SystemExit:
        raise                                        # sys.exit() com motivo já explicado
    except BaseException as exc:                     # morreu no meio: avisa antes de cair
        anotar(modo, decisao="erro", motivo=f"rodada abortada: {type(exc).__name__}: {exc}")
        aviso.erro(f"a rodada morreu: {type(exc).__name__}: {exc}")
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
