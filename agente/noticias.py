#!/usr/bin/env python3
"""
MANCHETES DO DIA — versão enxuta do pesquisa/heimdall/noticias.py.

Diferenças pro original: só biblioteca padrão (o `requests` saiu, entrou `urllib`), nenhuma IA
aqui dentro (quem lê as manchetes é o modelo, no relatorio.py) e nada é enviado pra lugar nenhum.
A única coisa que este módulo faz é: ler os RSS, jogar fora o que não interessa, jogar fora o que
já apareceu antes e gravar as manchetes de hoje em agente/dados/.

As manchetes do dia ficam gravadas em `manchetes_<dia>.json` e QUEM PERGUNTAR DE NOVO NO MESMO
DIA recebe a mesma lista: a lista de "vistas" impede a manchete de voltar no feed, então sem esse
arquivo a segunda consulta do dia receberia zero manchetes.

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


def pasta_dados(pasta=None):
    p = pasta or AGENTE.get("pasta_dados", "agente/dados")
    os.makedirs(p, exist_ok=True)
    return p


def arquivo_do_dia(dia, pasta=None):
    return os.path.join(pasta_dados(pasta), f"manchetes_{dia}.json")


def manchetes_do_dia(dia, pasta=None):
    """As manchetes que JÁ foram coletadas hoje, lidas do manchetes_<dia>.json.

    Existe por causa de um erro real: a lista de "vistas" impede a mesma manchete de voltar no
    feed, então a SEGUNDA execução do dia (primeiro o relatório, depois a opinião) recebia zero
    manchetes e o modelo escrevia "sem manchetes hoje" num dia com 28. O que já foi colhido hoje
    continua valendo para todo mundo que perguntar hoje.
    """
    arq = arquivo_do_dia(dia, pasta)
    if not os.path.exists(arq):
        return []
    try:
        with open(arq, encoding="utf-8") as f:
            guardadas = json.load(f).get("manchetes") or []
    except Exception:
        return []
    return [h for h in guardadas if isinstance(h, dict) and h.get("titulo")]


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


def coletar(agora=None, fontes=None, guardar=True, pasta=None):
    """Devolve (manchetes de hoje, avisos das fontes que falharam).

    "de hoje" é a união do que este processo acabou de achar nos RSS com o que já tinha sido
    colhido hoje (ver `manchetes_do_dia`) — rodar duas vezes no mesmo dia devolve a mesma lista,
    não uma lista vazia.
    """
    agora = agora or time.time()
    pasta = pasta_dados(pasta)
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
    dia = time.strftime("%Y-%m-%d", time.gmtime(agora))
    juntas = {}
    for h in manchetes_do_dia(dia, pasta) + list(novas.values()):
        juntas.setdefault(chave(h["titulo"]), h)
    lista = sorted(juntas.values(), key=lambda h: h.get("ts") or 0, reverse=True)
    lista = lista[:int(AGENTE.get("max_manchetes") or 40)]
    if guardar:
        for h in lista:
            vistas[chave(h["titulo"])] = agora
        tmp = arq_vistas + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(vistas, f)
        os.replace(tmp, arq_vistas)
        with open(arquivo_do_dia(dia, pasta), "w", encoding="utf-8") as f:
            json.dump({"dia": dia, "quantas": len(lista), "avisos": avisos, "manchetes": lista},
                      f, ensure_ascii=False, indent=1)
    return lista, avisos
