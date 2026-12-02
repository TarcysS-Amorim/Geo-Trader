"""
Camadas de contexto (o "comitê" que aprova ou barra as compras):
  macro global ....... bolsa dos EUA, medo da bolsa (VIX), dólar e juros   (FRED, sem chave)
  geopolítica ........ volume e tom das notícias de guerra/sanções/tarifas  (GDELT, sem chave)
  sentimento ......... índice medo/ganância                                  (alternative.me, sem chave)
  notícias ........... manchetes de cripto lidas por léxico ou IA           (RSS)
  comunidade ......... moedas em alta nas buscas + apostas alavancadas      (CoinGecko + Binance Futuros)
  HEIMDALL ........... análises da IA local (G1, CNN, CNBC...) entregues por SSH na pasta inbox/
  fundamentos ........ tamanho, diluição, liquidez, devs, votos, TVL        (CoinGecko + DefiLlama)
"""
import io, json, os, re, threading, time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import numpy as np
import pandas as pd
import requests
import ccxt
from config_modos import C, FORA

UA = {"User-Agent": "Mozilla/5.0 (cripto-bot de estudo)"}


def ns(i):  # padroniza datas (evita erro de "tipos diferentes" no pandas)
    i = pd.DatetimeIndex(i)
    return i.as_unit("ns") if hasattr(i, "as_unit") else i


def http_get(url, **kw):
    r = requests.get(url, headers={**UA, **kw.pop("headers", {})}, timeout=25, **kw)
    r.raise_for_status()
    return r


# ---------------- MACRO GLOBAL ----------------
def fred(serie):
    txt = http_get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": serie}).text
    df = pd.read_csv(io.StringIO(txt), na_values=".")
    return pd.Series(df.iloc[:, 1].astype(float).values,
                     index=ns(pd.to_datetime(df.iloc[:, 0], utc=True))).dropna()


def macro_historico():
    s = pd.concat({k: fred(k) for k in ["SP500", "VIXCLS", "DTWEXBGS", "DGS10"]}, axis=1)
    s = s.sort_index().ffill().dropna()
    v = pd.DataFrame(index=s.index)
    v["bolsa"] = np.where(s.SP500 > s.SP500.rolling(50).mean(), 1, -1)       # bolsa dos EUA subindo?
    v["medo_eua"] = np.select([s.VIXCLS < 18, s.VIXCLS > 28], [1, -1], 0)    # bolsa calma ou em pânico?
    v["dolar"] = np.where(s.DTWEXBGS < s.DTWEXBGS.rolling(50).mean(), 1, -1)  # dólar fraco ajuda cripto
    d10 = s.DGS10.diff(20)
    v["juros"] = np.select([d10 > 0.25, d10 < -0.25], [-1, 1], 0)            # juros subindo atrapalha
    v = v.iloc[60:]
    v.index = v.index + pd.Timedelta(hours=36)  # atraso de publicação: sem "olhar o futuro"
    return v.mean(axis=1).rename("macro")


# ---------------- MEDO / GANÂNCIA ----------------
def fng_historico():
    dados = http_get("https://api.alternative.me/fng/", params={"limit": 0}).json()["data"]
    s = pd.Series({pd.Timestamp(int(d["timestamp"]), unit="s", tz="UTC"): int(d["value"]) for d in dados})
    s.index = ns(s.index)
    return s.sort_index().rename("fng")


def historico():
    """Pro backtest: macro e medo/ganância têm histórico. Notícias, geopolítica e fundamentos não."""
    partes = []
    for nome, fn in [("macro", macro_historico), ("medo/ganância", fng_historico)]:
        try:
            partes.append(fn())
        except Exception as e:
            print(f"  aviso: sem histórico de {nome} ({e}); fica neutro")
    if not partes:
        return pd.DataFrame()
    h = pd.concat(partes, axis=1).sort_index().ffill()
    h.index = ns(h.index)
    return h.rename(columns={"macro": "risco"})


# ---------------- GEOPOLÍTICA ----------------
GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
GEO_Q = '(war OR invasion OR sanctions OR tariffs OR missile OR coup OR "military strike" OR "trade war")'


def gdelt(modo):
    j = http_get(GDELT, params={"query": GEO_Q, "mode": modo, "timespan": "30d", "format": "json"}).json()
    d = j["timeline"][0]["data"]
    return pd.Series({pd.to_datetime(x["date"], format="%Y%m%dT%H%M%SZ", utc=True): float(x["value"])
                      for x in d}).sort_index()


def geopolitica():
    vol = gdelt("TimelineVol")
    time.sleep(6)  # GDELT pede 1 consulta a cada 5s
    tom = gdelt("TimelineTone")
    corte = vol.index.max() - pd.Timedelta(hours=24)
    antes = vol[vol.index <= corte]
    z = (vol[vol.index > corte].mean() - antes.mean()) / (antes.std() or 1)   # quanto o assunto "explodiu"
    dt = tom[tom.index > corte].mean() - tom[tom.index <= corte].mean()       # o tom piorou?
    return float(np.clip(-0.3 * z + 0.5 * dt, -1, 1)), bool(z > 2.5 and dt < -0.5)


# ---------------- NOTÍCIAS ----------------
FEEDS = ["https://www.coindesk.com/arc/outboundfeeds/rss/", "https://cointelegraph.com/rss",
         "https://decrypt.co/feed"]
GRAVE = r"\b(hack|exploit|drain|stolen|delist|bankrupt|insolven|fraud|rug ?pull|depeg|halts? withdrawals|sec (sues|charges))"
RUIM = GRAVE + r"|\b(lawsuit|crash|plunge|sell-?off|liquidat|outage|bans?\b|banned|crackdown|probe|investigat|dump|slump|outflow|tumble|sink)"
BOM = r"\b(approv|etf inflow|inflows|partnership|launch|upgrade|adopt|record high|all-time high|surge|rally|integrat|buyback|mainnet|soar|jump)"
PROMPT = ("Classifique cada manchete de cripto abaixo. Responda SÓ com JSON no formato "
          '{"itens":[{"i":0,"sent":0.0,"grave":false,"moedas":["BTC"]}]}. '
          "sent = efeito provável no preço, de -1 (muito ruim) a 1 (muito bom). "
          "grave = true só para hack, exploit, falência, deslistagem, processo de regulador, fraude "
          "ou perda de paridade. moedas = tickers citados (ex.: BTC, ETH), vazio se nenhum.\n\n")


def ler_rss(url):
    raiz = ET.fromstring(http_get(url).content)
    for item in raiz.iter("item"):
        titulo = (item.findtext("title") or "").strip()
        try:
            quando = parsedate_to_datetime(item.findtext("pubDate")).timestamp()
        except Exception:
            quando = time.time()
        if titulo:
            yield titulo, quando


def citadas(t, nomes):
    achou = []
    for base, nome in nomes.items():
        if (nome and re.search(rf"\b{re.escape(nome)}\b", t, re.I)) or \
                (len(base) >= 3 and re.search(rf"(?<![A-Za-z])\$?{re.escape(base)}\b", t)):
            achou.append(base)
    return achou


def _lexico(titulos, nomes):
    out = []
    for t in titulos:
        tl = t.lower()
        ruim, bom = len(re.findall(RUIM, tl)), len(re.findall(BOM, tl))
        out.append({"sent": (bom - ruim) / max(bom + ruim, 1), "grave": bool(re.search(GRAVE, tl)),
                    "moedas": citadas(t, nomes)})
    return out


def _ia(titulos):
    texto = PROMPT + "\n".join(f"{i}. {t}" for i, t in enumerate(titulos))
    if C["ia_noticias"] == "ollama":
        r = requests.post(f"{C['ollama_url']}/api/generate", timeout=300, json={
            "model": C["ollama_modelo"], "prompt": texto, "stream": False, "format": "json"})
        r.raise_for_status()
        bruto = r.json()["response"]
    else:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
            "content-type": "application/json"},
            json={"model": C["claude_modelo"], "max_tokens": 4000, "messages": [{"role": "user", "content": texto}]})
        r.raise_for_status()
        bruto = "".join(b.get("text", "") for b in r.json()["content"])
    j = json.loads(bruto[bruto.find("{"): bruto.rfind("}") + 1])
    out = [{"sent": 0.0, "grave": False, "moedas": []} for _ in titulos]
    for it in j.get("itens", []):
        i = int(it.get("i", -1))
        if 0 <= i < len(out):
            out[i] = {"sent": float(np.clip(float(it.get("sent", 0)), -1, 1)), "grave": bool(it.get("grave")),
                      "moedas": [str(x).upper().lstrip("$") for x in it.get("moedas", [])]}
    return out


def classificar(titulos, nomes):
    if C["ia_noticias"] in ("ollama", "claude"):
        try:
            return _ia(titulos)
        except Exception as e:
            print(f"[contexto] IA de notícias falhou ({e}); usando léxico", flush=True)
    return _lexico(titulos, nomes)


# ---------------- FUNDAMENTOS ----------------
def cg(caminho, **params):
    h = {"x-cg-demo-api-key": C["coingecko_key"]} if C["coingecko_key"] else {}
    return http_get("https://api.coingecko.com/api/v3" + caminho, params=params, headers=h).json()


def nota_fundamentos(mk, det, tvl7d):
    p = {}
    r = mk.get("market_cap_rank") or 9999
    p["tamanho"] = 1 if r <= 10 else .8 if r <= 30 else .6 if r <= 100 else .3 if r <= 300 else .1
    mc, fdv = mk.get("market_cap") or 0, mk.get("fully_diluted_valuation")
    if fdv:  # quanto das moedas já está circulando (pouco = muita moeda nova chegando pra vender)
        c = mc / fdv
        p["diluicao"] = 1 if c >= .9 else .7 if c >= .7 else .4 if c >= .5 else .1
    if mc:  # negociação diária vs tamanho (muito pouco = difícil vender; demais = cheiro de pump)
        g = (mk.get("total_volume") or 0) / mc
        p["liquidez"] = .2 if g < .01 else .4 if g > 1 else 1
    if det:
        if ((det.get("links") or {}).get("repos_url") or {}).get("github"):
            commits = (det.get("developer_data") or {}).get("commit_count_4_weeks")
            if commits is not None:
                p["devs"] = 1 if commits >= 20 else .6 if commits > 0 else .2
        v = det.get("sentiment_votes_up_percentage")
        if v is not None:
            p["comunidade"] = 1 if v >= 70 else .6 if v >= 50 else .3
    if tvl7d is not None:  # dinheiro depositado no projeto subindo ou fugindo
        p["tvl"] = 1 if tvl7d > 0 else .5 if tvl7d > -15 else .2
    pesos = {"tamanho": .25, "diluicao": .25, "liquidez": .15, "devs": .15, "comunidade": .1, "tvl": .1}
    return sum(p[k] * pesos[k] for k in p) / sum(pesos[k] for k in p), p


# ---------------- HEIMDALL (análises entregues por SSH) ----------------
TEMAS = {"cripto", "macro", "geopolitica", "regulacao", "outro"}
MAX_ARQ = 5 * 1024 * 1024


def _num(x, lo=-1.0, hi=1.0, padrao=0.0):
    try:
        x = float(x)
        return padrao if x != x else max(lo, min(hi, x))
    except (TypeError, ValueError):
        return padrao


def validar_linha(j, agora):
    """O arquivo vem de outra máquina: tudo é tratado como dado, validado e limitado."""
    if not isinstance(j, dict):
        return None
    ts = _num(j.get("ts"), 0, 1e11, agora)
    if ts > agora + 300:
        return None  # data no futuro: linha suspeita, descarta
    if j.get("tipo") == "resumo":
        return {"tipo": "resumo", "ts": ts, "risco_global": _num(j.get("risco_global")),
                "choque": j.get("choque") is True, "texto": str(j.get("texto", ""))[:500]}
    if j.get("tipo") == "noticia":
        moedas = j.get("moedas") if isinstance(j.get("moedas"), list) else []
        return {"tipo": "noticia", "ts": ts, "fonte": str(j.get("fonte", ""))[:40],
                "titulo": str(j.get("titulo", ""))[:300], "sent": _num(j.get("sent")),
                "grave": j.get("grave") is True, "tema": j.get("tema") if j.get("tema") in TEMAS else "outro",
                "peso": _num(j.get("peso"), 0, 1, 0.5),
                "moedas": [str(x).upper().lstrip("$")[:12] for x in moedas[:10]]}
    return None


def ler_arquivo_heimdall(caminho, agora):
    if os.path.islink(caminho) or not os.path.isfile(caminho) or os.path.getsize(caminho) > MAX_ARQ:
        return []
    itens = []
    with open(caminho, encoding="utf-8", errors="replace") as f:
        for linha in f:
            try:
                v = validar_linha(json.loads(linha), agora)
            except ValueError:
                continue
            if v:
                itens.append(v)
    return itens


# ---------------- CONTEXTO AO VIVO ----------------
TAREFAS = {  # nome: intervalo em segundos
    "heimdall": 60, "macro": 6 * 3600, "fng": 3600, "funding": 900, "trending": 1800,
    "noticias": 600, "geo": 1800, "fund": 6 * 3600}
CHAVE_TAREFA = {"hd": "heimdall", "macro": "macro", "fng": "fng", "funding": "funding", "trending": "trending",
                "noticias": "noticias", "noticia_moeda": "noticias", "veto": "noticias",
                "geo": "geo", "choque": "geo", "fund": "fund"}


class Contexto:
    def __init__(self):
        self.d, self.quando, self.simbolos, self.nomes, self.cache_nt = {}, {}, [], {}, {}
        self.por_simbolo = {}
        self.hd_itens, self.hd_ultimo = [], 0.0
        self._carregar_lidos()
        self.fut = None

    # cada camada
    def _macro(self):
        self.d["macro"] = float(macro_historico().iloc[-1])

    def _fng(self):
        self.d["fng"] = int(http_get("https://api.alternative.me/fng/").json()["data"][0]["value"])

    def _funding(self):
        self.fut = self.fut or ccxt.binanceusdm({"enableRateLimit": True})
        self.d["funding"] = {k.split(":")[0]: v.get("fundingRate") for k, v in self.fut.fetch_funding_rates().items()}

    def _trending(self):
        self.d["trending"] = {c["item"]["symbol"].upper() for c in cg("/search/trending").get("coins", [])}

    def _geo(self):
        self.d["geo"], self.d["choque"] = geopolitica()

    def _nomes(self):
        mercado = cg("/coins/markets", vs_currency="usd", order="market_cap_desc", per_page=250, page=1)
        self.por_simbolo = {}
        self.hd_itens, self.hd_ultimo = [], 0.0
        self._carregar_lidos()
        for mk in mercado:
            self.por_simbolo.setdefault(mk["symbol"].upper(), mk)  # vem ordenado: fica o maior
        self.nomes = {b: mk["name"] for b, mk in self.por_simbolo.items() if b not in FORA}

    def _noticias(self):
        if self.hd():
            return  # HEIMDALL está mandando as notícias; o plano B descansa
        if not self.nomes:
            try:
                self._nomes()
            except Exception as e:
                print(f"[contexto] nomes das moedas falhou: {e}", flush=True)
        itens = {}
        for url in FEEDS:
            try:
                for titulo, quando in ler_rss(url):
                    if time.time() - quando < 24 * 3600:
                        itens[titulo] = quando
            except Exception as e:
                print(f"[contexto] feed {url} falhou: {e}", flush=True)
        nomes = self.nomes or {s.split("/")[0]: None for s in self.simbolos}
        novos = [t for t in itens if t not in self.cache_nt][:60]
        for t, r in zip(novos, classificar(novos, nomes) if novos else []):
            self.cache_nt[t] = r
        agora, recentes, por_moeda, veto = time.time(), [], {}, {}
        for t, q in itens.items():
            r = self.cache_nt.get(t)
            if not r:
                continue
            if agora - q < 12 * 3600:
                recentes.append(r["sent"])
                for b in r["moedas"]:
                    por_moeda.setdefault(b, []).append(r["sent"])
            if r["grave"] and r["sent"] < 0:
                for b in r["moedas"]:
                    veto[b] = t
        self.d["noticias"] = float(np.mean(recentes)) if recentes else None
        self.d["noticia_moeda"] = {b: float(np.mean(v)) for b, v in por_moeda.items()}
        self.d["veto"] = veto

    def _fund(self):
        self._nomes()
        por_simbolo = self.por_simbolo
        try:
            tvl = {p["gecko_id"]: p.get("change_7d") for p in http_get("https://api.llama.fi/protocols").json()
                   if p.get("gecko_id")}
        except Exception:
            tvl = {}
        fund = {}
        for s in list(self.simbolos):
            mk = por_simbolo.get(s.split("/")[0])
            if not mk:
                continue
            try:
                det = cg(f"/coins/{mk['id']}", localization="false", tickers="false", market_data="false",
                         community_data="false", developer_data="true", sparkline="false")
            except Exception:
                det = None
            fund[s] = nota_fundamentos(mk, det, tvl.get(mk["id"]))
            time.sleep(0.5 if C["coingecko_key"] else 3)
        self.d["fund"] = fund

    def _carregar_lidos(self):  # ao reiniciar, recupera o que o HEIMDALL mandou nas últimas 24h
        lidos = os.path.join(C["inbox"], "lidos")
        if os.path.isdir(lidos):
            agora = time.time()
            for nome in sorted(os.listdir(lidos)):
                cam = os.path.join(lidos, nome)
                if nome.endswith(".txt") and agora - os.path.getmtime(cam) < 24 * 3600:
                    self.hd_itens += ler_arquivo_heimdall(cam, agora)
                    self.hd_ultimo = max(self.hd_ultimo, os.path.getmtime(cam))

    def _heimdall(self):
        pasta, agora = C["inbox"], time.time()
        os.makedirs(os.path.join(pasta, "lidos"), exist_ok=True)
        for nome in sorted(os.listdir(pasta)):
            cam = os.path.join(pasta, nome)
            if nome.startswith(".") or not nome.endswith(".txt") or not os.path.isfile(cam):
                continue  # ignora arquivos ainda sendo copiados (rsync usa nome com ponto)
            novos = ler_arquivo_heimdall(cam, agora)
            self.hd_itens += novos
            self.hd_ultimo = agora
            os.replace(cam, os.path.join(pasta, "lidos", nome))
            print(f"[heimdall] {nome}: {len(novos)} itens", flush=True)
        self.hd_itens = [i for i in self.hd_itens if agora - i["ts"] < 24 * 3600]
        noticias = [i for i in self.hd_itens if i["tipo"] == "noticia"]
        rec = [i for i in noticias if agora - i["ts"] < 12 * 3600]
        peso = sum(i["peso"] for i in rec)
        por_moeda, veto = {}, {}
        for i in noticias:
            for b in i["moedas"]:
                if agora - i["ts"] < 12 * 3600:
                    por_moeda.setdefault(b, []).append(i["sent"])
                if i["grave"] and i["sent"] < 0:
                    veto[b] = f"{i['fonte']}: {i['titulo']}"
        geo = [i["sent"] for i in rec if i["tema"] == "geopolitica"]
        resumos = [i for i in self.hd_itens if i["tipo"] == "resumo"]
        ult = max(resumos, key=lambda i: i["ts"]) if resumos else None
        self.d["hd"] = {
            "noticias": sum(i["sent"] * i["peso"] for i in rec) / peso if peso else None,
            "noticia_moeda": {b: float(np.mean(v)) for b, v in por_moeda.items()}, "veto": veto,
            "geo": float(np.mean(geo)) if geo else None,
            "risco": ult["risco_global"] if ult and agora - ult["ts"] < 6 * 3600 else None,
            "choque": bool(ult and ult["choque"] and agora - ult["ts"] < 6 * 3600),
            "texto": ult["texto"] if ult else ""}

    def hd(self):  # dados do HEIMDALL, se ele mandou algo recente
        if time.time() - self.hd_ultimo > C["inbox_validade_h"] * 3600:
            return None
        return self.d.get("hd")

    # agenda
    def atualizar(self, forcar=False):
        for nome, intervalo in TAREFAS.items():
            if forcar or time.time() - self.quando.get(nome, 0) >= intervalo:
                try:
                    getattr(self, "_" + nome)()
                    self.quando[nome] = time.time()
                except Exception as e:
                    print(f"[contexto] {nome} falhou: {e}", flush=True)
                    self.quando[nome] = time.time() - intervalo + 120  # tenta de novo em 2 min

    def iniciar(self):
        def loop():
            while True:
                self.atualizar()
                time.sleep(10)
        threading.Thread(target=loop, daemon=True).start()

    def v(self, chave):  # dado velho demais (3x o intervalo) vira "não sei" = neutro
        t = CHAVE_TAREFA[chave]
        return self.d.get(chave) if time.time() - self.quando.get(t, 0) < 3 * TAREFAS[t] else None

    def noticias(self):  # HEIMDALL tem prioridade; sem ele, usa os feeds embutidos
        hd = self.hd()
        if hd:
            return hd["noticias"], hd["noticia_moeda"], hd["veto"]
        return self.v("noticias"), self.v("noticia_moeda") or {}, self.v("veto") or {}

    def global_(self):
        hd = self.hd() or {}
        geo = self.v("geo")
        if hd.get("geo") is not None:
            geo = hd["geo"] if geo is None else (geo + hd["geo"]) / 2
        partes = [(x, w) for x, w in [(self.v("macro"), .4), (geo, .25), (self.noticias()[0], .15),
                                      (hd.get("risco"), .2)] if x is not None]
        risco = sum(x * w for x, w in partes) / sum(w for _, w in partes) if partes else None
        return {"risco": risco, "fng": self.v("fng"), "choque": bool(self.v("choque")) or bool(hd.get("choque"))}

    def moeda(self, s):
        b = s.split("/")[0]
        f = (self.v("fund") or {}).get(s)
        _, por_moeda, veto = self.noticias()
        return {"fund": f[0] if f else None, "funding": (self.v("funding") or {}).get(s),
                "noticia": por_moeda.get(b), "veto": veto.get(b), "trending": b in (self.v("trending") or set())}

    def foto(self, s):
        """Retrato do contexto na hora da decisão (vai pro arquivo de treino)."""
        g, mo, hd = self.global_(), self.moeda(s), self.hd() or {}
        r = lambda x: None if x is None else round(float(x), 4)
        return {"risco": r(g["risco"]), "macro": r(self.v("macro")), "geo": r(self.v("geo")),
                "noticias": r(self.noticias()[0]), "fng": g["fng"], "choque": g["choque"],
                "heimdall": bool(hd), "hd_risco": r(hd.get("risco")), "fund": r(mo["fund"]),
                "funding": r(mo["funding"]), "noticia_moeda": r(mo["noticia"]), "trending": mo["trending"],
                "hora": int(time.strftime("%H")), "dia_semana": int(time.strftime("%w"))}

    def resumo(self):
        g = self.global_()
        fmt = lambda x: "?" if x is None else f"{x:+.2f}"
        return (f"cenário {fmt(g['risco'])} (macro {fmt(self.v('macro'))}, geo {fmt(self.v('geo'))}, "
                f"notícias {fmt(self.noticias()[0])}{' via HEIMDALL' if self.hd() else ''}) | "
                f"medo/ganância {g['fng'] if g['fng'] is not None else '?'}"
                f"{' | CHOQUE GEOPOLÍTICO' if g['choque'] else ''}")
