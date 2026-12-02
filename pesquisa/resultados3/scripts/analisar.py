#!/usr/bin/env python3
"""Monta resultados3/RESULTADOS3.md a partir do que ficou em resultados3/<teste>_<periodo>/.
Uso (dentro do nix-shell): python resultados3/scripts/analisar.py
"""
import os, re, sys
from datetime import datetime
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(RAIZ, "resultados3")
sys.path.insert(0, os.path.join(RES, "scripts"))
from trocar import TESTES  # noqa: E402

PERIODOS = {"P2022": ("2022-01-01", "2022-12-31"), "P2023": ("2023-01-01", "2023-12-31"),
            "P2024": ("2024-01-01", "2024-12-31"), "DEV": ("2025-01-01", "2025-12-31"),
            "VAL": ("2026-01-01", "2026-11-28")}
ORDEM = ["base", "majors", "majors_mare", "base_taxa2"]
DESCRICAO = {
    "base": "só a base (universo padrão: top 20 por volume atual)",
    "majors": 'base + universo_fixo com 11 majors em MODOS["rompimento"]',
    "majors_mare": 'base + universo_fixo com 11 majors + mare_longa=True',
    "base_taxa2": 'base + C["taxa"]=0.002 (custo dobrado), universo padrão',
}
MODO = "rompimento"


# ---------- utilidades ----------
def ler(c):
    return open(c, encoding="utf-8", errors="replace").read() if os.path.exists(c) else None


def achar(p, t, g=1):
    m = re.search(p, t or "", re.MULTILINE)
    return m.group(g) if m else None


def bloco_resumo(saida):
    """Da linha que comeca com "[rompimento]" ate a linha "Detalhes:" (inclusive)."""
    if not saida:
        return None
    L = saida.splitlines()
    i = next((k for k, l in enumerate(L) if l.startswith(f"[{MODO}] ")), None)
    if i is None:
        return None
    f = next((k for k, l in enumerate(L[i:], i) if l.startswith("Detalhes:")), len(L) - 1)
    return "\n".join(L[i:f + 1])


def md(df):
    if df is None or len(df) == 0:
        return "_nenhuma operação_"
    out = ["| " + " | ".join(str(c) for c in df.columns) + " |",
           "|" + "|".join(["---"] * len(df.columns)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(out)


def fator(ops):
    g, p = ops.loc[ops.pnl > 0, "pnl"], ops.loc[ops.pnl <= 0, "pnl"]
    if not len(p) or p.sum() == 0:
        return None if not len(g) else float("inf")
    return float(g.sum() / abs(p.sum()))


def fmt_fator(f):
    return "—" if f is None else ("∞" if f == float("inf") else f"{f:.2f}")


def metricas(ops, queda, btc):
    """Item (b)."""
    if ops is None or len(ops) == 0:
        return None
    g, p = ops.loc[ops.pnl > 0, "pnl"], ops.loc[ops.pnl <= 0, "pnl"]
    return {
        "nº de operações": len(ops),
        "% de acerto": f"{(ops.lucro_pct > 0).mean() * 100:.1f}%",
        "média por operação": f"{ops.lucro_pct.mean() * 100:+.2f}% ({ops.pnl.mean():+.2f} USDT)",
        "ganho médio": f"{g.mean():+.2f} USDT ({ops.loc[ops.pnl > 0, 'lucro_pct'].mean() * 100:+.2f}%)" if len(g) else "—",
        "perda média": f"{p.mean():+.2f} USDT ({ops.loc[ops.pnl <= 0, 'lucro_pct'].mean() * 100:+.2f}%)" if len(p) else "—",
        "fator de lucro": fmt_fator(fator(ops)),
        "soma de pnl": f"{ops.pnl.sum():+.2f} USDT",
        "pior queda do patrimônio": queda or "—",
        "variação do BTC no período": btc or "—",
    }


def por_moeda(ops):
    """Item (c): nº de operações, % de acerto e soma de pnl, ordenada por pnl."""
    g = ops.groupby("moeda")
    t = pd.DataFrame({"nº de operações": g.size(),
                      "% de acerto": (g["lucro_pct"].apply(lambda s: (s > 0).mean()) * 100).round(1),
                      "soma de pnl": g["pnl"].sum().round(2)}).reset_index()
    t = t.sort_values("soma de pnl", ascending=False).reset_index(drop=True)
    t.insert(0, "moeda", t.pop("moeda"))
    return t


def por_mes(ops):
    """Item (e): tabela por mês de fechamento."""
    o = ops.copy()
    o["mês"] = o["fechou"].dt.to_period("M").astype(str)
    g = o.groupby("mês")
    t = pd.DataFrame({"nº de operações": g.size(),
                      "% de acerto": (g["lucro_pct"].apply(lambda s: (s > 0).mean()) * 100).round(1),
                      "soma de pnl": g["pnl"].sum().round(2)}).reset_index()
    return t.sort_values("mês").reset_index(drop=True)


def concentracao(ops):
    """Item (d): quanto do pnl total veio das 3 melhores operações."""
    top = ops.nlargest(3, "pnl")
    total, soma3 = float(ops.pnl.sum()), float(top.pnl.sum())
    t = pd.DataFrame({
        "moeda": top.moeda.values,
        "abriu": top.abriu.dt.strftime("%Y-%m-%d %H:%M").values,
        "fechou": top.fechou.dt.strftime("%Y-%m-%d %H:%M").values,
        "pnl": top.pnl.round(2).values,
        "lucro %": (top.lucro_pct * 100).round(2).map(lambda v: f"{v:+.2f}%").values,
        "motivo": top.motivo.values,
    })
    pct = f"{soma3 / total * 100:.1f}%" if total != 0 else "—"
    return t, soma3, total, pct


def params_rompimento(cfg):
    i = cfg.find('    "rompimento": dict(')
    if i < 0:
        return "(não encontrado)"
    j, nivel = cfg.find("(", i), 0
    for k in range(j, len(cfg)):
        if cfg[k] == "(":
            nivel += 1
        elif cfg[k] == ")":
            nivel -= 1
            if nivel == 0:
                return cfg[i:k + 1]
    return "(não encontrado)"


# ---------- montagem ----------
def main():
    erros, notas = [], []
    # execucoes que nao fecharam nenhuma operacao: nao geram csv/treino, e isso nao e erro
    sem_ops = {n for n in os.listdir(RES)
               if "Nenhuma opera" in (ler(os.path.join(RES, n, "saida.txt")) or "")}
    ae = ler(os.path.join(RES, "erros.txt"))
    if ae and ae.strip():
        reais = []
        for l in ae.strip().splitlines():
            quem = l.split(":", 1)[0].strip()
            if quem in sem_ops and "nao foi gerado" in l:
                notas.append(l)
            else:
                reais.append(l)
        if reais:
            erros.append(("resultados3/erros.txt", "\n".join(reais)))

    btc_per, mare_per = {}, {}
    cb = os.path.join(RES, "btc_periodos.csv")
    if os.path.exists(cb):
        b = pd.read_csv(cb)
        btc_per = {r["periodo"]: f"{r['variacao_pct']:+.2f}%" for _, r in b.iterrows()}
    else:
        erros.append(("contexto de mercado", "btc_periodos.csv não foi gerado"))
    cm = os.path.join(RES, "mare_dias.csv")
    if os.path.exists(cm):
        mare_per = {r["periodo"]: r for _, r in pd.read_csv(cm).iterrows()}

    # ----- carrega tudo -----
    dados = {}
    for teste in ORDEM:
        for per in TESTES[teste][2]:
            nome = f"{teste}_{per}"
            pasta = os.path.join(RES, nome)
            saida = ler(os.path.join(pasta, "saida.txt"))
            bloco = bloco_resumo(saida)
            treino = os.path.join(pasta, f"treino_backtest_{MODO}.txt")
            ops = None
            if os.path.exists(treino) and os.path.getsize(treino) > 0:
                try:
                    ops = pd.read_json(treino, lines=True)
                    ops["fechou"] = pd.to_datetime(ops["fechou"])
                    ops["abriu"] = pd.to_datetime(ops["abriu"])
                except Exception as e:
                    erros.append((nome, f"falha ao ler {treino}: {e}"))
                    ops = None
            if saida is None:
                erros.append((nome, "não há saida.txt — o teste não rodou"))
            elif bloco is None:
                erros.append((nome, f"a saída não traz o bloco de resumo (veja resultados3/{nome}/saida.txt)"))
            codigo = achar(r"codigo de saida: (\d+)", saida or "")
            if codigo not in (None, "0"):
                erros.append((nome, f"backtest terminou com código de saída {codigo}"))
            dados[nome] = dict(
                saida=saida, bloco=bloco, ops=ops,
                resultado=achar(r"^\[\w+\] .*?: [\d.]+ -> [\d.]+ USDT \(([+-][\d.,]+%)\)", bloco or ""),
                queda=achar(r"Pior queda do patrimônio no caminho: ([+-]?[\d.,]+%)", bloco or ""),
                btc_bt=achar(r"só comprar BTC e segurar: ([+-][\d.,]+%)", bloco or ""),
                troca=ler(os.path.join(pasta, "config_troca.txt")),
                diff=ler(os.path.join(pasta, "config_diff.txt")))
            d = dados[nome]
            d["fator"] = fmt_fator(fator(d["ops"])) if d["ops"] is not None and len(d["ops"]) else "—"
            d["metricas"] = metricas(d["ops"], d["queda"], btc_per.get(per))

    cfg = ler(os.path.join(RAIZ, "config.py.base3")) or ""
    P = ["# Resultados da bateria 3 — modo rompimento em 5 períodos\n",
         f"Gerado em: **{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**  ",
         f"ccxt: **{ccxt.__version__}** | pandas: **{pd.__version__}** | python: **{sys.version.split()[0]}**  ",
         "Máquina: NixOS, tudo rodado dentro do `nix-shell` do projeto (`~/cripto_bot`)  ",
         "Capital inicial de cada execução: **1000 USDT**\n",
         "Períodos:\n",
         md(pd.DataFrame([{"período": k, "de": a, "até": b} for k, (a, b) in PERIODOS.items()])) + "\n",
         "## 1. Base de todos os testes — `MODOS[\"rompimento\"]` do `config.py` usado\n",
         "Trocado em todos os testes (ocorrência inteira, conferida como única no arquivo):\n",
         "```python\nrompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03)\n```\n",
         "Entrada tudo de uma vez (`escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)`) e "
         "`mare_longa=False`, exceto onde o teste diz outra coisa.\n",
         "Cópia literal do dict no `config.py` de base da bateria:\n",
         f"```python\n{params_rompimento(cfg)}\n```\n",
         f"Taxa de base: `C[\"taxa\"] = {achar(chr(34) + 'taxa' + chr(34) + r': ([\d.]+),', cfg)}`\n",
         "### Trocas de cada teste\n",
         md(pd.DataFrame([{"teste": t, "mudança no `config.py`": DESCRICAO[t],
                           "períodos": ", ".join(TESTES[t][2])} for t in ORDEM])) + "\n"]

    # ----- 2. tabela-resumo: 1 linha por teste, 1 coluna por periodo -----
    P.append("## 2. Tabela-resumo (resultado % / fator de lucro)\n")
    P.append("Cada célula: **resultado do período** / **fator de lucro**. `—` = período não rodado neste teste.\n")
    linhas = []
    for teste in ORDEM:
        linha = {"teste": teste}
        for per in PERIODOS:
            if per not in TESTES[teste][2]:
                linha[per] = "—"
                continue
            d = dados[f"{teste}_{per}"]
            linha[per] = f"{d['resultado'] or '—'} / {d['fator']}"
        linhas.append(linha)
    P.append(md(pd.DataFrame(linhas)) + "\n")

    P.append("### Mesma tabela, só o nº de operações\n")
    linhas = []
    for teste in ORDEM:
        linha = {"teste": teste}
        for per in PERIODOS:
            if per not in TESTES[teste][2]:
                linha[per] = "—"
            else:
                o = dados[f"{teste}_{per}"]["ops"]
                linha[per] = 0 if o is None else len(o)
        linhas.append(linha)
    P.append(md(pd.DataFrame(linhas)) + "\n")

    # ----- 3. contexto de mercado -----
    P.append("## 3. BTC/USDT em cada período (velas diárias da Binance via ccxt)\n")
    P.append("Variação % = fechamento do último dia ÷ abertura do primeiro dia − 1.\n")
    if os.path.exists(cb):
        b = pd.read_csv(cb).rename(columns={"periodo": "período", "ate": "até", "variacao_pct": "variação %",
                                            "maxima": "máxima", "minima": "mínima"})
        P.append(md(b) + "\n")
    else:
        P.append("_btc_periodos.csv não encontrado_\n")
    if os.path.exists(cm):
        P.append("### Maré longa liberada (BTC acima da média de 200 dias), usada no teste `majors_mare`\n")
        P.append(md(pd.read_csv(cm).rename(columns={
            "periodo": "período", "ate": "até", "dias_mare_liberada": "dias liberados",
            "pct_mare_liberada": "% dias liberados", "dias_sem_leitura": "dias sem leitura"})) + "\n")

    # ----- 4. uma secao por execucao -----
    P.append("## 4. Execuções\n")
    for teste in ORDEM:
        P.append(f"### Teste `{teste}`\n")
        P.append(f"Modo: `{MODO}` | mudança no `config.py`: {DESCRICAO[teste]}\n")
        tr = dados[f"{teste}_{TESTES[teste][2][0]}"]
        P.append("Conferência da troca (saída do script `trocar.py` + `conferir.py`):\n")
        P.append("```\n" + (tr["troca"] or "(sem registro)").strip() + "\n```\n")
        if (tr["diff"] or "").strip():
            P.append("`diff config.py.base3 config.py`:\n")
            P.append("```diff\n" + tr["diff"].strip() + "\n```\n")
        else:
            P.append("`diff config.py.base3 config.py`: sem diferença (a base já é o config de partida).\n")
        for per in TESTES[teste][2]:
            nome = f"{teste}_{per}"
            d, ops = dados[nome], dados[f"{teste}_{per}"]["ops"]
            a, b = PERIODOS[per]
            P.append(f"#### {nome} — `python backtest.py {MODO} --inicio {a} --fim {b}`\n")
            P.append("**a) Resumo impresso pelo backtest (cópia literal)**\n")
            P.append("```\n" + (d["bloco"] or f"(sem bloco de resumo — veja resultados3/{nome}/saida.txt)") + "\n```\n")
            if ops is None or len(ops) == 0:
                for t in ("**b) Métricas**", "**c) Por moeda**", "**d) Concentração nas 3 melhores operações**",
                          "**e) Por mês de fechamento**"):
                    P.append(t + "\n\n_nenhuma operação fechada no período_\n")
                continue
            P.append("**b) Métricas**\n")
            mt = d["metricas"]
            P.append(md(pd.DataFrame({"métrica": list(mt), "valor": list(mt.values())})) + "\n")
            P.append("**c) Por moeda (ordenada por soma de pnl)**\n")
            P.append(md(por_moeda(ops)) + "\n")
            P.append("**d) Concentração nas 3 melhores operações**\n")
            t3, soma3, total, pct = concentracao(ops)
            P.append(f"Soma das 3 melhores: **{soma3:+.2f} USDT** de um pnl total de **{total:+.2f} USDT** → **{pct}** do total.\n")
            P.append(md(t3) + "\n")
            P.append("**e) Por mês de fechamento**\n")
            P.append(md(por_mes(ops)) + "\n")
            if teste == "majors_mare" and per in mare_per:
                r = mare_per[per]
                P.append(f"Maré longa liberada em {r['pct_mare_liberada']}% dos dias do período "
                         f"({r['dias_mare_liberada']} de {r['dias']} dias; {r['dias_sem_leitura']} sem leitura).\n")

    # ----- 5. erros -----
    P.append("## 5. Erros\n")
    if erros:
        for quem, msg in erros:
            P.append(f"- **{quem}**:\n\n```\n{msg}\n```\n")
    else:
        n = sum(len(TESTES[t][2]) for t in ORDEM)
        P.append(f"Nenhum erro: as {n} execuções terminaram com código de saída 0.\n")
    if notas:
        P.append("Observação (não é erro) — execuções que não fecharam nenhuma operação "
                 "(código de saída 0), e por isso não geraram `backtest_rompimento.csv` "
                 "nem `treino_backtest_rompimento.txt`:\n")
        P.append("```\n" + "\n".join(notas) + "\n```\n")

    destino = os.path.join(RES, "RESULTADOS3.md")
    open(destino, "w", encoding="utf-8").write("\n".join(P) + "\n")
    print(f"gravado: {destino} ({os.path.getsize(destino)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
