#!/usr/bin/env python3
"""
MANCHETES DO DIA — versão enxuta do pesquisa/heimdall/noticias.py.

Diferenças pro original: só biblioteca padrão (o `requests` saiu, entrou `urllib`), nenhuma IA
aqui dentro (quem lê as manchetes é o modelo, no relatorio.py) e nada é enviado pra lugar nenhum.
A única coisa que este módulo faz é: ler os RSS, jogar fora o que não interessa, jogar fora o que
já apareceu antes e gravar as manchetes de hoje em agente/dados/.

Fonte que falhar é ignorada — jornal fora do ar não pode derrubar o relatório.

O texto que vem daqui é de TERCEIROS e passa inteiro pelo protecao.py antes de encostar no
modelo.
"""
import hashlib
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from config import AGENTE

FONTES = {
    "g1": ["https://g1.globo.com/rss/g1/economia/"],
    "cnbc": ["https://www.cnbc.com/id/100003114/device/rss/rss.html",
             "https://www.cnbc.com/id/10000664/device/rss/rss.html"],
    "bbc": ["https://feeds.bbci.co.uk/news/business/rss.xml"],
    "aljazeera": ["https://www.aljazeera.com/xml/rss/all.xml"],
    "infomoney": ["https://www.infomoney.com.br/feed/"],
    "coindesk": ["https://www.coindesk.com/arc/outboundfeeds/rss/"],
    "cointelegraph": ["https://cointelegraph.com/rss"],
    "decrypt": ["https://decrypt.co/feed"],
}
CRIPTO = {"coindesk", "cointelegraph", "decrypt"}        # dessas, tudo interessa
RELEVANTE = re.compile(
    r"(econom|mercad|bolsa|juro|infla|d[óo]lar|\bfed\b|banco central|copom|selic|recess|\bpib\b|"
    r"petr[óo]leo|tarif|san[çc][ãõo]|guerra|\bwar\b|ataque|attack|conflit|china|r[úu]ssia|russia|"
    r"ucr[âa]nia|ukraine|israel|ir[ãa]\b|iran|taiwan|\beua\b|tariff|interest rate|inflation|"
    r"recession|stocks?\b|market|economy|\boil\b|bank|cripto|crypto|bitcoin|ethereum|blockchain|"
    r"stablecoin|\bsec\b|regula|\betf\b|hack|default|crise|crisis|sanction)", re.I)
UA = {"User-Agent": "Mozilla/5.0 (geo-trader)"}
JANELA_H = 24                 # manchete mais velha que isso não entra
VALIDADE_VISTAS_H = 72        # quanto tempo uma manchete fica marcada como "já vista"


def pasta_dados():
    p = AGENTE.get("pasta_dados", "agente/dados")
    os.makedirs(p, exist_ok=True)
    return p


def _txt(no, *nomes):
    for filho in no:
        if filho.tag.split("}")[-1] in nomes and (filho.text or "").strip():
            return filho.text.strip()
    return ""


def ler_feed(url, timeout=20):
    pedido = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(pedido, timeout=timeout) as r:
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
    """Mesma manchete com pontuação diferente continua sendo a mesma manchete."""
    return hashlib.sha1(re.sub(r"\W+", " ", titulo.lower()).strip().encode()).hexdigest()[:16]


def _vistas(caminho):
    if not os.path.exists(caminho):
        return {}
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def coletar(agora=None, fontes=None, guardar=True):
    """Devolve (manchetes novas de hoje, avisos das fontes que falharam)."""
    agora = agora or time.time()
    pasta = pasta_dados()
    arq_vistas = os.path.join(pasta, "vistas.json")
    vistas = {k: v for k, v in _vistas(arq_vistas).items() if agora - v < VALIDADE_VISTAS_H * 3600}
    novas, avisos = {}, []
    for fonte, urls in (fontes or FONTES).items():
        for url in urls:
            try:
                for titulo, ts in ler_feed(url):
                    k = chave(titulo)
                    if k in vistas or k in novas or agora - ts > JANELA_H * 3600:
                        continue
                    if fonte not in CRIPTO and not RELEVANTE.search(titulo):
                        continue
                    novas[k] = {"fonte": fonte, "titulo": titulo, "ts": round(ts)}
            except Exception as exc:
                avisos.append(f"{fonte}: {type(exc).__name__}")
    lista = sorted(novas.values(), key=lambda h: h["ts"], reverse=True)
    lista = lista[:int(AGENTE.get("max_manchetes") or 40)]
    if guardar:
        for h in lista:
            vistas[chave(h["titulo"])] = agora
        tmp = arq_vistas + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(vistas, f)
        os.replace(tmp, arq_vistas)
        dia = time.strftime("%Y-%m-%d", time.gmtime(agora))
        with open(os.path.join(pasta, f"manchetes_{dia}.json"), "w", encoding="utf-8") as f:
            json.dump({"dia": dia, "quantas": len(lista), "avisos": avisos, "manchetes": lista},
                      f, ensure_ascii=False, indent=1)
    return lista, avisos
