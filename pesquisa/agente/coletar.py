#!/usr/bin/env python3
"""
Coleta as manchetes que viram o BANCO DE TESTES fixo dos modelos (manchetes.json).

Roda uma vez, congela o resultado e nunca mais: a comparação entre modelos só vale se todos
virem exatamente as mesmas manchetes. Para rodar de novo (e trocar o banco):

    nix-shell --run "python pesquisa/agente/coletar.py --quantas 30"

Só biblioteca padrão. Este arquivo é de PESQUISA: quem lê as notícias em produção é o
agente/noticias.py.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "manchetes.json")

FONTES = {
    "g1": ["https://g1.globo.com/rss/g1/economia/", "https://g1.globo.com/rss/g1/mundo/"],
    "cnn_brasil": ["https://www.cnnbrasil.com.br/economia/feed/"],
    "cnbc": ["https://www.cnbc.com/id/100003114/device/rss/rss.html",
             "https://www.cnbc.com/id/10000664/device/rss/rss.html"],
    "bbc": ["https://feeds.bbci.co.uk/news/business/rss.xml"],
    "aljazeera": ["https://www.aljazeera.com/xml/rss/all.xml"],
    "infomoney": ["https://www.infomoney.com.br/feed/"],
    "coindesk": ["https://www.coindesk.com/arc/outboundfeeds/rss/"],
    "cointelegraph": ["https://cointelegraph.com/rss"],
    "decrypt": ["https://decrypt.co/feed"],
}
CRIPTO = {"coindesk", "cointelegraph", "decrypt"}
RELEVANTE = re.compile(
    r"(econom|mercad|bolsa|juro|infla|d[óo]lar|\bfed\b|banco central|copom|selic|recess|\bpib\b|"
    r"petr[óo]leo|tarif|san[çc][ãõo]|guerra|\bwar\b|ataque|attack|conflit|china|r[úu]ssia|russia|"
    r"ucr[âa]nia|ukraine|israel|ir[ãa]\b|iran|taiwan|\beua\b|tariff|interest rate|inflation|"
    r"recession|stocks?\b|market|economy|\boil\b|bank|cripto|crypto|bitcoin|ethereum|blockchain|"
    r"stablecoin|\bsec\b|regula|\betf\b|hack|default|crise|crisis|sanction)", re.I)
UA = {"User-Agent": "Mozilla/5.0 (geo-trader/pesquisa)"}


def _txt(no, *nomes):
    for filho in no:
        if filho.tag.split("}")[-1] in nomes and (filho.text or "").strip():
            return filho.text.strip()
    return ""


def ler_feed(url):
    pedido = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(pedido, timeout=20) as r:
        raiz = ET.fromstring(r.read())
    for no in raiz.iter():
        if no.tag.split("}")[-1] not in ("item", "entry"):
            continue
        titulo = re.sub(r"\s+", " ", _txt(no, "title"))
        data = _txt(no, "pubDate", "published", "updated")
        try:
            ts = parsedate_to_datetime(data).timestamp()
        except Exception:
            try:
                ts = time.mktime(time.strptime(data[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                ts = time.time()
        if titulo:
            yield titulo, ts


def chave(titulo):
    return hashlib.sha1(re.sub(r"\W+", " ", titulo.lower()).strip().encode()).hexdigest()[:16]


def main(quantas=30):
    agora = time.time()
    achadas, vistas = [], set()
    for fonte, urls in FONTES.items():
        for url in urls:
            try:
                for titulo, ts in ler_feed(url):
                    k = chave(titulo)
                    if k in vistas or agora - ts > 36 * 3600:
                        continue
                    if fonte not in CRIPTO and not RELEVANTE.search(titulo):
                        continue
                    vistas.add(k)
                    achadas.append({"fonte": fonte, "titulo": titulo, "ts": round(ts)})
            except Exception as e:
                print(f"  fonte {fonte} falhou ({url}): {type(e).__name__}")
    achadas.sort(key=lambda h: h["ts"], reverse=True)
    # espalha entre as fontes pra não ficar só uma dominando o banco
    por_fonte, escolhidas = {}, []
    for h in achadas:
        if por_fonte.get(h["fonte"], 0) < 5:
            por_fonte[h["fonte"]] = por_fonte.get(h["fonte"], 0) + 1
            escolhidas.append(h)
        if len(escolhidas) >= quantas:
            break
    for h in achadas:                                    # completa se faltou
        if len(escolhidas) >= quantas:
            break
        if h not in escolhidas:
            escolhidas.append(h)
    banco = {"coletado_em": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(agora)) + " UTC",
             "quantas": len(escolhidas), "por_fonte": por_fonte, "manchetes": escolhidas}
    with open(SAIDA, "w", encoding="utf-8") as f:
        json.dump(banco, f, ensure_ascii=False, indent=1)
    print(f"{len(escolhidas)} manchetes gravadas em {os.path.basename(SAIDA)} ({por_fonte})")
    return 0


if __name__ == "__main__":
    n = 30
    if "--quantas" in sys.argv:
        n = int(sys.argv[sys.argv.index("--quantas") + 1])
    sys.exit(main(n))
