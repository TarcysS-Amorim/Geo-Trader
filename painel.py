#!/usr/bin/env python3
"""
PAINEL WEB DA REGRA DOS 200 DIAS — só pra olhar, nunca pra operar.

Sobe um servidor da biblioteca padrão escutando SÓ em 127.0.0.1:8765 e mostra, numa página só:
patrimônio e retorno, um card por moeda (preço, média de 200 dias, distância até a média e o
estado do bolso), o gráfico do último ano em SVG e as últimas rodadas lidas do journal.

É SOMENTE LEITURA: não manda ordem, não grava estado, não lê chave de API e não escreve nenhum
arquivo. Os números do mercado saem das MESMAS funções que o `tendencia_viva.py --status` usa
(velas diárias e preço públicos da Binance, sem chave), com cache de 60 s. Se a Binance falhar,
a página continua mostrando o último dado que deu certo, marcado como "desatualizado".

  python painel.py                 painel do modo papel em http://127.0.0.1:8765
  python painel.py papel --porta 8766
"""
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from config import C, TENDENCIA
from sinal_tendencia import decidir, media_longa
from tendencia_viva import PARAR, Mercado, caminho_estado, ler_estado

ENDERECO = "127.0.0.1"       # NUNCA 0.0.0.0: o painel é só pra esta máquina
PORTA = 8765
CACHE_S = 60                 # segundos de cache dos dados da Binance
CACHE_LOCAL_S = 15           # segundos de cache do journal e do timer (leitura local, barata)
DIAS_GRAFICO = 365           # um ano de fechamentos no gráfico
UNIDADE = "tendencia-bot"    # serviço systemd que roda a estratégia
RODADAS = 30                 # quantas rodadas a tabela mostra
LINHAS_JOURNAL = 800         # quantas linhas puxar do journal pra achar essas rodadas


# ----------------------------------------------------------------- mercado (cache de 60 s)
_trava = threading.Lock()
_cache = {"dados": None, "ts": 0.0, "proxima": 0.0, "erro": None}
_mercado = None


def mercado():
    """Uma conexão pública só (sem chave) reaproveitada entre as atualizações."""
    global _mercado
    if _mercado is None:
        _mercado = Mercado("papel")          # "papel" = público: não lê nem exige chave de API
    return _mercado


def coletar_mercado():
    """Preço, média e a série do ano pra cada moeda. As mesmas funções do --status."""
    mer = mercado()
    n = TENDENCIA["media"]
    saida = {}
    for simbolo in TENDENCIA["moedas"]:
        diario = mer.velas_fechadas(simbolo, DIAS_GRAFICO + n)   # folga pra média começar cheia
        alvo, data, fech, media = decidir(diario, n)             # decisão idêntica à do bot
        preco = mer.preco(simbolo)
        serie = diario.tail(DIAS_GRAFICO)
        valores = media_longa(diario["close"], n).tail(DIAS_GRAFICO)
        saida[simbolo] = {
            "preco": preco,
            "media": media,
            "fechamento": fech,
            "vela": None if data is None else str(data.date()),
            "alvo": None if alvo is None else ("comprado" if alvo else "USDT"),
            "serie": {
                "datas": [str(d.date()) for d in serie.index],
                "close": [round(float(v), 8) for v in serie["close"]],
                "media": [None if v != v else round(float(v), 8) for v in valores],
            },
        }
    return saida


def dados_mercado():
    """Devolve o cache; só vai na Binance se passou de CACHE_S. Erro não apaga o dado antigo."""
    with _trava:
        agora = time.time()
        fresco = _cache["dados"] is not None and agora - _cache["ts"] < CACHE_S
        if fresco or agora < _cache["proxima"]:
            return dict(_cache)
        try:
            _cache["dados"] = coletar_mercado()
            _cache["ts"] = agora
            _cache["erro"] = None
        except Exception as exc:                 # rede caiu, Binance fora do ar, limite de taxa...
            global _mercado
            _mercado = None                      # tenta reconectar do zero na próxima vez
            _cache["erro"] = f"{type(exc).__name__}: {exc}"
        _cache["proxima"] = agora + CACHE_S      # não insiste antes da hora
        return dict(_cache)


# ----------------------------------------------------------------- journal / timer (cache curto)
def _texto(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    return r.stdout if r.returncode == 0 else ""


def ler_linhas_bot():
    """Linhas de log do bot, do journal; se o serviço não existir, do log_tendencia_<modo>.txt."""
    texto = _texto(["journalctl", "-u", UNIDADE, "-o", "cat", "-n", str(LINHAS_JOURNAL), "--no-pager"])
    fonte = "journal"
    linhas = [l for l in texto.splitlines() if l.startswith("data=")]
    if not linhas:
        arq = f"log_tendencia_{MODO}.txt"
        if os.path.exists(arq):
            with open(arq, encoding="utf-8", errors="replace") as f:
                linhas = [l.strip() for l in f.readlines()[-LINHAS_JOURNAL:] if l.startswith("data=")]
            fonte = arq
    return linhas, fonte


def campos(linha):
    """'data=... | moeda=... | decisao=...' -> dicionário."""
    d = {}
    for pedaco in linha.split(" | "):
        k, _, v = pedaco.partition("=")
        if _:
            d[k.strip()] = v.strip()
    return d


def agrupar_rodadas(linhas):
    """Cada execução do bot termina numa linha decisao=resumo: é ela que fecha a rodada."""
    rodadas, atual = [], []
    for linha in linhas:
        d = campos(linha)
        if not d.get("data"):
            continue
        atual.append(d)
        if d.get("decisao") == "resumo":
            rodadas.append({"inicio": atual[0]["data"], "fim": d["data"],
                            "linhas": atual[:-1], "resumo": d})
            atual = []
    if atual:                                     # rodada sem resumo (erro, ou ainda rodando)
        rodadas.append({"inicio": atual[0]["data"], "fim": atual[-1]["data"],
                        "linhas": atual, "resumo": None})
    return rodadas[-RODADAS:]


def ler_timer():
    """Quando o timer do systemd dispara o bot da próxima vez (e quando foi a última)."""
    saida = _texto(["systemctl", "show", f"{UNIDADE}.timer", "--timestamp=unix",
                    "-p", "NextElapseUSecRealtime", "-p", "LastTriggerUSec", "-p", "ActiveState"])
    info = campos_igual(saida)

    def epoca(v):
        m = re.match(r"^@(\d+)", v or "")
        return int(m.group(1)) if m else None

    return {"proxima": epoca(info.get("NextElapseUSecRealtime")),
            "ultima": epoca(info.get("LastTriggerUSec")),
            "ativo": info.get("ActiveState") or "—"}


def campos_igual(texto):
    d = {}
    for linha in texto.splitlines():
        k, _, v = linha.partition("=")
        if _:
            d[k.strip()] = v.strip()
    return d


_trava_local = threading.Lock()
_local = {"ts": 0.0, "dados": None}


def dados_locais():
    with _trava_local:
        agora = time.time()
        if _local["dados"] is None or agora - _local["ts"] >= CACHE_LOCAL_S:
            linhas, fonte = ler_linhas_bot()
            _local["dados"] = {"rodadas": agrupar_rodadas(linhas), "fonte": fonte,
                               "timer": ler_timer()}
            _local["ts"] = agora
        return _local["dados"]


# ----------------------------------------------------------------- o retrato completo
def retrato():
    """Tudo que a página precisa, num dicionário só. Nada aqui escreve em disco."""
    cache = dados_mercado()
    mercado_dados = cache["dados"] or {}
    locais = dados_locais()
    estado, primeiro = ler_estado(MODO)          # só lê o JSON dos bolsos

    moedas, patrimonio = [], 0.0
    for simbolo, fatia in TENDENCIA["moedas"].items():
        bolso = estado["bolsos"][simbolo]
        m = mercado_dados.get(simbolo, {})
        preco, media = m.get("preco"), m.get("media")
        # sem preço (Binance fora) só dá pra somar o que está em caixa
        cego = preco is None and bolso["unidades"] > 0
        valor = None if cego else bolso["caixa"] + bolso["unidades"] * (preco or 0.0)
        patrimonio = None if (cego or patrimonio is None) else patrimonio + valor
        moedas.append({
            "simbolo": simbolo,
            "fatia": fatia,
            "preco": preco,
            "media": media,
            "fechamento": m.get("fechamento"),
            "vela": m.get("vela"),
            "alvo": m.get("alvo"),
            # distância do preço de agora até a média, e quanto falta em USDT pra cruzar
            "distancia": (preco / media - 1) if (preco and media) else None,
            "falta": (media - preco) if (preco and media) else None,
            "acima": (preco > media) if (preco and media) else None,
            "estado": "comprado" if bolso["unidades"] > 0 else "USDT",
            "caixa": bolso["caixa"],
            "unidades": bolso["unidades"],
            "valor": valor,
            "serie": m.get("serie"),
            "ops": operacoes(simbolo),
        })

    aportado = float(estado.get("aportado") or 0.0)
    ultima = locais["rodadas"][-1] if locais["rodadas"] else None
    return {
        "modo": MODO,
        "moeda_base": C["moeda_base"],
        "media_dias": TENDENCIA["media"],
        "ok": bool(mercado_dados),
        "desatualizado": bool(cache["erro"]) and bool(mercado_dados),
        "erro": cache["erro"],
        "idade_s": int(time.time() - cache["ts"]) if cache["ts"] else None,
        "agora": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "estado_novo": primeiro,
        "arquivo_estado": caminho_estado(MODO),
        "desligado": bool(estado.get("desligado")),
        "parar": os.path.exists(PARAR),
        "patrimonio": patrimonio,
        "aportado": aportado,
        "retorno": (patrimonio / aportado - 1) if (aportado and patrimonio is not None) else None,
        "ultimo_aporte": estado.get("ultimo_aporte"),
        "moedas": moedas,
        "ultima_rodada": ultima,
        "rodadas": locais["rodadas"],
        "fonte_rodadas": locais["fonte"],
        "timer": locais["timer"],
        "unidade": UNIDADE,
    }


def operacoes(simbolo):
    """Compras e vendas já feitas, pra marcar no gráfico. O arquivo pode nem existir ainda."""
    arq = f"operacoes_tendencia_{MODO}.csv"
    if not os.path.exists(arq):
        return []
    saida = []
    try:
        with open(arq, newline="", encoding="utf-8") as f:
            for linha in csv.DictReader(f):
                if linha.get("moeda") != simbolo:
                    continue
                try:
                    saida.append({"data": (linha.get("data") or "")[:10],
                                  "lado": linha.get("lado"),
                                  "preco": float(linha.get("preco") or 0),
                                  "valor": float(linha.get("valor") or 0),
                                  "motivo": linha.get("motivo") or ""})
                except ValueError:
                    continue
    except OSError:
        return []
    return saida[-200:]


# ----------------------------------------------------------------- servidor
class Painel(BaseHTTPRequestHandler):
    server_version = "painel-tendencia"
    protocol_version = "HTTP/1.1"

    def responder(self, codigo, corpo, tipo):
        dados = corpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        caminho = self.path.split("?")[0].rstrip("/") or "/"
        if caminho == "/":
            self.responder(200, PAGINA, "text/html")
        elif caminho == "/api/status":
            try:
                corpo = json.dumps(retrato(), ensure_ascii=False, default=str)
            except Exception as exc:
                corpo = json.dumps({"ok": False, "erro": f"{type(exc).__name__}: {exc}"})
                return self.responder(500, corpo, "application/json")
            self.responder(200, corpo, "application/json")
        else:
            self.responder(404, "não existe por aqui\n", "text/plain")

    def do_HEAD(self):
        self.responder(200, "", "text/plain")

    def log_message(self, formato, *args):       # uma linha curta por pedido, sem poluir
        print(f"{self.address_string()} {formato % args}", flush=True)


def main(argv):
    """painel.py [papel|demo|real] [--porta N] — o modo só escolhe de qual estado ler."""
    global MODO, PORTA
    modo, resto = "papel", list(argv)
    while resto:
        a = resto.pop(0)
        if a == "--porta":
            if not resto or not resto[0].isdigit():
                sys.exit("--porta precisa de um número, ex.: --porta 8766")
            PORTA = int(resto.pop(0))
        elif a in ("papel", "demo", "real"):
            modo = a
        else:
            sys.exit(__doc__)
    MODO = modo

    servidor = ThreadingHTTPServer((ENDERECO, PORTA), Painel)
    servidor.daemon_threads = True
    print(f"painel da regra dos {TENDENCIA['media']} dias (modo {MODO}, somente leitura)", flush=True)
    print(f"  http://{ENDERECO}:{PORTA}   (só esta máquina enxerga; Ctrl+C pra sair)", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nsaindo")
    finally:
        servidor.server_close()
    return 0


MODO = "papel"


# ----------------------------------------------------------------- a página (HTML+CSS+JS juntos)
PAGINA = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>regra dos 200 dias — painel</title>
<style>
  :root{
    --fundo:#0d1117; --card:#161b22; --borda:#262d38; --texto:#e6edf3; --fraco:#8b949e;
    --verde:#3fb950; --vermelho:#f85149; --amarelo:#d29922; --azul:#58a6ff;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--fundo);color:var(--texto);
       font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
       -webkit-text-size-adjust:100%}
  .pagina{max-width:1100px;margin:0 auto;padding:18px 16px 56px}
  h1{font-size:18px;margin:0;font-weight:600;letter-spacing:.2px}
  h2{font-size:15px;margin:28px 0 10px;color:var(--fraco);font-weight:600;
     text-transform:uppercase;letter-spacing:.8px}
  .topo{display:flex;align-items:center;gap:12px;flex-wrap:wrap;
        border-bottom:1px solid var(--borda);padding-bottom:14px}
  .sub{color:var(--fraco);font-size:13px}
  .pill{margin-left:auto;font-size:12px;padding:4px 10px;border-radius:999px;
        border:1px solid var(--borda);color:var(--fraco);white-space:nowrap}
  .pill.ruim{color:var(--amarelo);border-color:#5a4512;background:#211a07}
  .pill.erro{color:var(--vermelho);border-color:#5a2020;background:#210d0d}
  .avisos{margin-top:14px;display:grid;gap:8px}
  .aviso{border:1px solid #5a4512;background:#1b1507;color:#e3b341;
         padding:9px 12px;border-radius:8px;font-size:13px}
  .aviso.parar{border-color:#5a2020;background:#1d0e0e;color:#ff7b72}
  .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:16px}
  .tile{background:var(--card);border:1px solid var(--borda);border-radius:10px;padding:12px 14px}
  .rotulo{font-size:11px;color:var(--fraco);text-transform:uppercase;letter-spacing:.7px}
  .valor{font-size:21px;font-weight:600;margin-top:4px;font-variant-numeric:tabular-nums}
  .valor.menor{font-size:15px;font-weight:500;line-height:1.35}
  .verde{color:var(--verde)} .vermelho{color:var(--vermelho)} .fraco{color:var(--fraco)}
  .moedas{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:14px}
  .moeda{background:var(--card);border:1px solid var(--borda);border-radius:12px;padding:14px 16px}
  .moeda.acima{border-left:3px solid var(--verde)}
  .moeda.abaixo{border-left:3px solid var(--vermelho)}
  .cabeca{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
  .cabeca .nome{font-size:17px;font-weight:600}
  .selo{font-size:11px;padding:3px 9px;border-radius:999px;border:1px solid var(--borda);
        color:var(--fraco);margin-left:auto}
  .selo.comprado{color:var(--verde);border-color:#17441f;background:#0d2512}
  .selo.usdt{color:var(--azul);border-color:#1c3b5a;background:#0b1a26}
  .linhas{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:12px 0 4px}
  .linhas div{min-width:0}
  .linhas .rotulo{display:block}
  .num{font-variant-numeric:tabular-nums;font-size:15px;margin-top:2px}
  .num.grande{font-size:19px;font-weight:600}
  svg.grafico{width:100%;height:auto;display:block;margin-top:6px}
  .legenda{display:flex;gap:14px;font-size:11px;color:var(--fraco);margin-top:4px;flex-wrap:wrap}
  .legenda i{display:inline-block;width:14px;height:2px;vertical-align:middle;margin-right:5px}
  table{width:100%;border-collapse:collapse;font-size:13px}
  th{text-align:left;font-size:11px;color:var(--fraco);text-transform:uppercase;
     letter-spacing:.6px;font-weight:600;padding:6px 8px;border-bottom:1px solid var(--borda)}
  td{padding:6px 8px;border-bottom:1px solid #1b2029;vertical-align:top}
  tr.resumo td{background:#11161d;color:var(--fraco)}
  tr.inicio td{border-top:2px solid var(--borda)}
  td.mono{font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--fraco)}
  .d-comprar{color:var(--verde);font-weight:600}
  .d-vender{color:var(--vermelho);font-weight:600}
  .d-erro{color:var(--amarelo);font-weight:600}
  .rodape{margin-top:28px;color:var(--fraco);font-size:12px;line-height:1.7}
  .vazio{color:var(--fraco);font-size:13px;padding:10px 0}
  @media (max-width:560px){
    .pagina{padding:14px 11px 40px}
    .moedas{grid-template-columns:1fr}
    .moeda{padding:12px}
    .linhas{grid-template-columns:repeat(2,1fr)}
    .valor{font-size:19px}
    table{font-size:12px}
    th:nth-child(2),td:nth-child(2){display:none}      /* esconde a coluna moeda no celular */
  }
</style>
</head>
<body>
<div class="pagina">
  <div class="topo">
    <div>
      <h1>regra dos <span id="mediaDias">200</span> dias</h1>
      <div class="sub" id="subtitulo">carregando…</div>
    </div>
    <span class="pill" id="pill">—</span>
  </div>
  <div class="avisos" id="avisos"></div>
  <div class="tiles" id="tiles"></div>
  <h2>moedas</h2>
  <div class="moedas" id="moedas"></div>
  <h2>últimas rodadas</h2>
  <div id="rodadas"></div>
  <div class="rodape" id="rodape"></div>
</div>
<script>
const fmt = (v, c = 2) => v === null || v === undefined || Number.isNaN(v)
  ? "—" : v.toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c});
const pct = (v, c = 2) => v === null || v === undefined ? "—"
  : (v >= 0 ? "+" : "") + (v * 100).toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c}) + "%";
const esc = s => String(s === null || s === undefined ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
let BASE = "USDT";
const cor = v => v === null || v === undefined ? "" : (v >= 0 ? "verde" : "vermelho");

/* o bot grava a hora em UTC sem fuso; o painel mostra no horário desta máquina */
function hora(iso, comData = true) {
  if (!iso) return "—";
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
  if (isNaN(d)) return esc(iso);
  const hm = d.toLocaleTimeString("pt-BR", {hour: "2-digit", minute: "2-digit"});
  return comData ? d.toLocaleDateString("pt-BR", {day: "2-digit", month: "2-digit"}) + " " + hm : hm;
}
function horaEpoca(seg) {
  if (!seg) return "—";
  const d = new Date(seg * 1000);
  return d.toLocaleDateString("pt-BR", {day: "2-digit", month: "2-digit"}) + " " +
         d.toLocaleTimeString("pt-BR", {hour: "2-digit", minute: "2-digit"});
}
function daquiA(seg) {
  if (!seg) return "";
  let d = seg - Date.now() / 1000;
  if (d <= 0) return "a qualquer momento";
  let min = Math.round(d / 60);
  const h = Math.floor(min / 60); min %= 60;
  return "em " + (h ? h + "h" + String(min).padStart(2, "0") : min + " min");
}

/* ---------------------------------------------------------------- gráfico em SVG puro */
function grafico(m) {
  const s = m.serie;
  if (!s || !s.datas || s.datas.length < 2) return '<div class="vazio">sem série de preços</div>';
  const L = 8, R = 62, T = 12, B = 20, W = 840, H = 250;
  const n = s.datas.length;
  const vals = [];
  for (const v of s.close) if (v !== null) vals.push(v);
  for (const v of s.media) if (v !== null) vals.push(v);
  let lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
  if (hi === lo) { hi += 1; lo -= 1; }
  const folga = (hi - lo) * 0.06; hi += folga; lo -= folga;
  const x = i => L + i * (W - L - R) / (n - 1);
  const y = v => T + (hi - v) / (hi - lo) * (H - T - B);
  const caminho = arr => {
    let d = "", abriu = false;
    arr.forEach((v, i) => {
      if (v === null) { abriu = false; return; }
      d += (abriu ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1) + " ";
      abriu = true;
    });
    return d.trim();
  };
  const corLinha = m.acima === null ? "#8b949e" : (m.acima ? "#3fb950" : "#f85149");
  const area = caminho(s.close) + " L" + x(n - 1).toFixed(1) + " " + (H - B) + " L" + x(0).toFixed(1) + " " + (H - B) + " Z";
  const id = "g" + m.simbolo.replace(/[^A-Z]/g, "");

  /* compras e vendas do bot em cima da linha do preço */
  const onde = {}; s.datas.forEach((d, i) => onde[d] = i);
  let marcas = "";
  for (const o of (m.ops || [])) {
    const i = onde[o.data];
    if (i === undefined || !o.preco) continue;
    const px = x(i), py = y(Math.min(Math.max(o.preco, lo), hi));
    const c = o.lado === "compra" ? "#3fb950" : "#f85149";
    const t = o.lado === "compra" ? [px, py - 10, px - 5, py - 2, px + 5, py - 2]
                                  : [px, py + 10, px - 5, py + 2, px + 5, py + 2];
    marcas += `<polygon points="${t.map(v => v.toFixed(1)).join(" ")}" fill="${c}" opacity=".95">` +
              `<title>${esc(o.lado)} ${esc(o.data)} a ${fmt(o.preco)} (${fmt(o.valor)} ${BASE})</title></polygon>`;
  }
  const ultimo = s.close[n - 1], ultimaMedia = [...s.media].reverse().find(v => v !== null);
  const rot = (v, c) => v === null || v === undefined ? "" :
    `<text x="${W - R + 6}" y="${(y(v) + 4).toFixed(1)}" fill="${c}" font-size="12">${fmt(v, v > 100 ? 0 : 2)}</text>`;
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" role="img"
      aria-label="fechamento diário e média de ${m.media_dias || 200} dias de ${esc(m.simbolo)}">
    <defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="${corLinha}" stop-opacity=".22"/>
      <stop offset="100%" stop-color="${corLinha}" stop-opacity="0"/>
    </linearGradient></defs>
    <line x1="${L}" y1="${H - B}" x2="${W - R}" y2="${H - B}" stroke="#262d38"/>
    <path d="${area}" fill="url(#${id})"/>
    <path d="${caminho(s.media)}" fill="none" stroke="#d29922" stroke-width="1.6" stroke-dasharray="5 4"/>
    <path d="${caminho(s.close)}" fill="none" stroke="${corLinha}" stroke-width="1.8"/>
    ${marcas}
    ${rot(ultimo, corLinha)}${rot(ultimaMedia, "#d29922")}
    <text x="${L}" y="${H - 6}" fill="#8b949e" font-size="11">${esc(s.datas[0])}</text>
    <text x="${W - R}" y="${H - 6}" fill="#8b949e" font-size="11" text-anchor="end">${esc(s.datas[n - 1])}</text>
  </svg>
  <div class="legenda">
    <span><i style="background:${corLinha}"></i>fechamento diário</span>
    <span><i style="background:#d29922"></i>média de ${m.media_dias || 200} dias</span>
    <span><i style="background:#3fb950"></i>▲ compra &nbsp; <i style="background:#f85149"></i>▼ venda</span>
  </div>`;
}

/* ---------------------------------------------------------------- cards das moedas */
function cardMoeda(m, mediaDias) {
  m.media_dias = mediaDias;
  const classe = m.acima === null ? "" : (m.acima ? "acima" : "abaixo");
  const moeda = m.simbolo.split("/")[0];
  const casas = 2;
  let rotuloFalta = "pra cruzar a média", falta = "—";
  if (m.falta !== null && m.falta !== undefined && m.preco) {
    const p = pct(Math.abs(m.falta) / m.preco);
    falta = m.falta > 0
      ? `<b class="vermelho">${fmt(m.falta, casas)}</b> <span class="fraco">(${p})</span>`
      : `<b class="verde">${fmt(-m.falta, casas)}</b> <span class="fraco">(${p})</span>`;
    rotuloFalta = m.falta > 0 ? "falta pra cruzar" : "acima da média";
  }
  return `<div class="moeda ${classe}">
    <div class="cabeca">
      <span class="nome">${esc(m.simbolo)}</span>
      <span class="sub">fatia ${pct(m.fatia, 0).replace("+", "")}</span>
      <span class="selo ${m.estado === "comprado" ? "comprado" : "usdt"}">bolso ${esc(m.estado)}</span>
    </div>
    <div class="linhas">
      <div><span class="rotulo">preço agora</span><div class="num grande">${fmt(m.preco, casas)}</div></div>
      <div><span class="rotulo">média de ${mediaDias} dias</span><div class="num">${fmt(m.media, casas)}</div></div>
      <div><span class="rotulo">distância até a média</span>
           <div class="num ${cor(m.distancia)}">${pct(m.distancia)}</div></div>
      <div><span class="rotulo">${rotuloFalta}</span><div class="num">${falta}</div></div>
      <div><span class="rotulo">valor do bolso</span><div class="num">${fmt(m.valor)} ${BASE}</div></div>
      <div><span class="rotulo">em caixa</span><div class="num">${fmt(m.caixa)} ${BASE}</div></div>
      <div><span class="rotulo">em ${esc(moeda)}</span><div class="num">${m.unidades ? m.unidades.toFixed(8) : "0"}</div></div>
      <div><span class="rotulo">decisão de hoje</span>
           <div class="num">${esc(m.alvo || "—")}
             <span class="fraco" style="font-size:12px">· vela ${esc(m.vela || "—")} fechou em ${fmt(m.fechamento, casas)}</span>
           </div></div>
    </div>
    ${grafico(m)}
  </div>`;
}

/* ---------------------------------------------------------------- tabela de rodadas */
function tabelaRodadas(d) {
  const rs = (d.rodadas || []).slice().reverse();
  if (!rs.length) return '<div class="vazio">nenhuma rodada no journal ainda.</div>';
  let linhas = "";
  for (const r of rs) {
    let primeira = true;
    for (const l of r.linhas) {
      const dec = esc(l.decisao || "—");
      const classe = {comprar: "d-comprar", vender: "d-vender", erro: "d-erro", PARAR: "d-erro"}[l.decisao] || "";
      let motivo = l.motivo || "";
      if (l.preco) motivo = `preço ${fmt(parseFloat(l.preco))} · média ${fmt(parseFloat(l.media || 0))} — ${motivo}`;
      if (l.feito === "sim" && l.valor) motivo = `${fmt(parseFloat(l.valor))} ${BASE} — ${motivo}`;
      linhas += `<tr class="${primeira ? "inicio" : ""}"><td class="mono">${hora(l.data)}</td>` +
                `<td>${esc(l.moeda || "—")}</td><td class="${classe}">${dec}</td>` +
                `<td>${esc(motivo)}</td></tr>`;
      primeira = false;
    }
    if (r.resumo) {
      const s = r.resumo;
      linhas += `<tr class="resumo ${primeira ? "inicio" : ""}"><td class="mono">${hora(s.data)}</td><td>—</td><td>resumo</td>` +
                `<td>${esc(s.ordens || "0")} ordem(ns) · patrimônio ${esc(s.patrimonio)} · ` +
                `aportado ${esc(s.aportado)} · retorno ${esc(s.retorno)} · ${esc(s.bolsos || "")}</td></tr>`;
    }
  }
  return `<table><thead><tr><th>quando</th><th>moeda</th><th>decisão</th><th>motivo</th></tr></thead>
          <tbody>${linhas}</tbody></table>`;
}

/* ---------------------------------------------------------------- desenha tudo */
function desenhar(d) {
  BASE = d.moeda_base || "USDT";
  document.getElementById("mediaDias").textContent = d.media_dias;
  document.getElementById("subtitulo").innerHTML =
    `modo <b>${esc(d.modo)}</b> · somente leitura · ${esc(d.arquivo_estado)}`;

  const pill = document.getElementById("pill");
  if (!d.ok) { pill.className = "pill erro"; pill.textContent = "sem dados da Binance"; }
  else if (d.desatualizado) { pill.className = "pill ruim"; pill.textContent = "desatualizado · " + (d.idade_s) + "s"; }
  else { pill.className = "pill"; pill.textContent = "atualizado há " + (d.idade_s || 0) + "s"; }

  const avisos = [];
  if (d.erro) avisos.push(`<div class="aviso">a Binance não respondeu (${esc(d.erro)}) — os números do mercado são os últimos que deram certo.</div>`);
  if (d.desligado) avisos.push('<div class="aviso parar">a estratégia está DESLIGADA por um PARAR_TENDENCIA anterior.</div>');
  if (d.parar) avisos.push('<div class="aviso parar">o arquivo PARAR_TENDENCIA existe: a próxima rodada vende tudo e desliga.</div>');
  if (d.estado_novo) avisos.push('<div class="aviso">ainda não existe arquivo de estado: o bot nunca rodou neste modo.</div>');
  document.getElementById("avisos").innerHTML = avisos.join("");

  const ult = d.ultima_rodada, res = ult && ult.resumo;
  document.getElementById("tiles").innerHTML = `
    <div class="tile"><span class="rotulo">patrimônio</span>
      <div class="valor">${fmt(d.patrimonio)} <span class="fraco" style="font-size:13px">${BASE}</span></div></div>
    <div class="tile"><span class="rotulo">total aportado</span>
      <div class="valor">${fmt(d.aportado)} <span class="fraco" style="font-size:13px">${BASE}</span></div></div>
    <div class="tile"><span class="rotulo">retorno</span>
      <div class="valor ${cor(d.retorno)}">${pct(d.retorno)}</div></div>
    <div class="tile"><span class="rotulo">última rodada</span>
      <div class="valor menor">${ult ? hora(ult.fim) : "—"}<br>
        <span class="fraco">${res ? esc(res.ordens) + " ordem(ns) · " + esc(res.retorno || "")
                                     : (ult ? "sem resumo" : "nada no journal")}</span></div></div>
    <div class="tile"><span class="rotulo">próxima rodada</span>
      <div class="valor menor">${horaEpoca(d.timer.proxima)}<br>
        <span class="fraco">${esc(daquiA(d.timer.proxima)) || "timer " + esc(d.timer.ativo)}</span></div></div>`;

  document.getElementById("moedas").innerHTML = d.moedas.map(m => cardMoeda(m, d.media_dias)).join("");
  document.getElementById("rodadas").innerHTML = tabelaRodadas(d);
  document.getElementById("rodape").innerHTML =
    `rodadas lidas de <b>${esc(d.fonte_rodadas)}</b> (serviço ${esc(d.unidade)}) · ` +
    `timer ${esc(d.timer.ativo)}, última execução ${horaEpoca(d.timer.ultima)} · ` +
    `último aporte semanal ${esc(d.ultimo_aporte || "nenhum")}<br>` +
    `dados de mercado em cache por 60 s · a página se atualiza sozinha a cada 60 s · ` +
    `servidor em 127.0.0.1 (ninguém de fora enxerga)`;
}

async function atualizar() {
  try {
    const r = await fetch("/api/status", {cache: "no-store"});
    const d = await r.json();
    if (d.ok === false && !d.moedas) {
      document.getElementById("pill").className = "pill erro";
      document.getElementById("pill").textContent = "erro no painel";
      document.getElementById("avisos").innerHTML = '<div class="aviso parar">' + esc(d.erro) + "</div>";
      return;
    }
    desenhar(d);
  } catch (e) {
    const p = document.getElementById("pill");
    p.className = "pill erro"; p.textContent = "painel fora do ar";
  }
}
atualizar();
setInterval(atualizar, 60000);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
