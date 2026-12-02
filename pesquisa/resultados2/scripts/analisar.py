#!/usr/bin/env python3
"""Monta resultados2/RESULTADOS2.md a partir do que ficou em resultados2/<teste>_<periodo>/.

Uso (dentro do nix-shell): python resultados2/scripts/analisar.py
"""
import os, re, sys
from datetime import datetime
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(RAIZ, "resultados2")
sys.path.insert(0, os.path.join(RES, "scripts"))
from trocar import TESTES  # noqa: E402

PERIODOS = {"DEV": ("2025-01-01", "2025-12-31"), "VAL": ("2026-01-01", "2026-11-28")}
ORDEM = ["swing", "swing_mare", "suporte", "suporte_mare",
         "romp20", "romp20_mare", "romp55", "romp55_mare", "romp20_conf_mare"]
DESCRICAO = {
    "swing": "config atual (sem troca)",
    "swing_mare": 'MODOS["swing"]: mare_longa=True',
    "suporte": "config atual (sem troca)",
    "suporte_mare": 'MODOS["suporte"]: mare_longa=True',
    "romp20": "config atual (dias=20, tudo de uma vez)",
    "romp20_mare": 'MODOS["rompimento"]: mare_longa=True',
    "romp55": 'MODOS["rompimento"]: rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03)',
    "romp55_mare": 'MODOS["rompimento"]: rompimento=dict(dias=55, ...) + mare_longa=True',
    "romp20_conf_mare": 'MODOS["rompimento"]: mare_longa=True + escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05)',
}


# ---------- utilidades ----------
def ler(caminho):
    return open(caminho, encoding="utf-8", errors="replace").read() if os.path.exists(caminho) else None


def achar(padrao, texto, grupo=1):
    m = re.search(padrao, texto or "", re.MULTILINE)
    return m.group(grupo) if m else None


def bloco_resumo(saida, modo):
    """Do início da linha que começa com "[modo]" até a linha "Detalhes:" (inclusive)."""
    if not saida:
        return None
    linhas = saida.splitlines()
    ini = next((i for i, l in enumerate(linhas) if l.startswith(f"[{modo}] ")), None)
    if ini is None:
        return None
    fim = next((i for i, l in enumerate(linhas[ini:], ini) if l.startswith("Detalhes:")), len(linhas) - 1)
    return "\n".join(linhas[ini:fim + 1])


def md_tabela(df):
    if df is None or len(df) == 0:
        return "nenhuma operação"
    linhas = ["| " + " | ".join(str(c) for c in df.columns) + " |",
              "|" + "|".join(["---"] * len(df.columns)) + "|"]
    for _, r in df.iterrows():
        linhas.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(linhas)


def agrupar(ops, chave, rotulo):
    """nº de operações, % de acerto (lucro_pct > 0) e soma de pnl."""
    g = ops.groupby(chave, dropna=False)
    t = pd.DataFrame({"operações": g.size(),
                      "% de acerto": (g["lucro_pct"].apply(lambda s: (s > 0).mean()) * 100).round(1),
                      "soma de pnl": g["pnl"].sum().round(2)}).reset_index()
    t.columns = [rotulo, "operações", "% de acerto", "soma de pnl"]
    return t


def metricas(ops, queda):
    """Item (d): as métricas por teste."""
    if ops is None or len(ops) == 0:
        return None
    g = ops.loc[ops.pnl > 0, "pnl"]
    p = ops.loc[ops.pnl <= 0, "pnl"]
    fator = (g.sum() / abs(p.sum())) if len(p) and p.sum() != 0 else None
    return {
        "operações": len(ops),
        "% de acerto": f"{(ops.lucro_pct > 0).mean() * 100:.1f}%",
        "média por operação": f"{ops.lucro_pct.mean() * 100:+.2f}%",
        "ganho médio": f"{g.mean():+.2f} USDT ({ops.loc[ops.pnl > 0, 'lucro_pct'].mean() * 100:+.2f}%)" if len(g) else "—",
        "perda média": f"{p.mean():+.2f} USDT ({ops.loc[ops.pnl <= 0, 'lucro_pct'].mean() * 100:+.2f}%)" if len(p) else "—",
        "fator de lucro": f"{fator:.2f}" if fator is not None else ("∞ (sem perdas)" if len(g) else "—"),
        "soma de pnl": f"{ops.pnl.sum():+.2f} USDT",
        "pior queda do patrimônio": queda or "—",
    }


def params_modos(original):
    """Cópia literal dos dicts de cada modo no config.py.original."""
    saida = {}
    for nome in ("swing", "suporte", "rompimento"):
        i = original.find(f'    "{nome}": dict(')
        if i < 0:
            saida[nome] = "(não encontrado no config.py.original)"
            continue
        j, nivel, k = original.find("(", i), 0, i
        for k in range(j, len(original)):
            if original[k] == "(":
                nivel += 1
            elif original[k] == ")":
                nivel -= 1
                if nivel == 0:
                    break
        saida[nome] = original[i:k + 1]
    return saida


# ---------- montagem ----------
def main():
    original = ler(os.path.join(RAIZ, "config.py.original")) or ""
    erros = []
    arq_erros = ler(os.path.join(RES, "erros.txt"))
    if arq_erros and arq_erros.strip():
        erros.append(("resultados2/erros.txt", arq_erros.strip()))

    partes = ["# Resultados da bateria DEV/VAL\n",
              f"Gerado em: **{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}**  ",
              f"ccxt: **{ccxt.__version__}** | pandas: **{pd.__version__}**  ",
              f"DEV: **{PERIODOS['DEV'][0]} a {PERIODOS['DEV'][1]}** | "
              f"VAL: **{PERIODOS['VAL'][0]} a {PERIODOS['VAL'][1]}**  ",
              "Máquina: NixOS, execução dentro do nix-shell do projeto (`~/cripto_bot`)\n",
              "## 1. Parâmetros dos modos (cópia literal do `config.py.original`)\n"]
    pm = params_modos(original)
    for nome in ("swing", "suporte", "rompimento"):
        partes.append(f'### `MODOS["{nome}"]`\n\n```python\n{pm[nome]}\n```\n')

    # ----- carrega tudo -----
    dados = {}
    for teste in ORDEM:
        modo = TESTES[teste][0]
        for per in PERIODOS:
            nome = f"{teste}_{per}"
            pasta = os.path.join(RES, nome)
            saida = ler(os.path.join(pasta, "saida.txt"))
            bloco = bloco_resumo(saida, modo)
            treino = os.path.join(pasta, f"treino_backtest_{modo}.txt")
            ops = None
            if os.path.exists(treino) and os.path.getsize(treino) > 0:
                try:
                    ops = pd.read_json(treino, lines=True)
                    ops["fechou"] = pd.to_datetime(ops["fechou"])
                except Exception as e:
                    erros.append((nome, f"falha ao ler {treino}: {e}"))
            if saida is None:
                erros.append((nome, "não há saida.txt — o teste não rodou"))
            elif bloco is None:
                erros.append((nome, "a saída não traz o bloco de resumo do backtest (veja saida.txt)"))
            codigo = achar(r"codigo de saida: (\d+)", saida or "")
            if codigo not in (None, "0"):
                erros.append((nome, f"backtest terminou com código de saída {codigo}"))
            dados[nome] = dict(modo=modo, saida=saida, bloco=bloco, ops=ops,
                               resultado=achar(r"^\[\w+\] .*?: [\d.]+ -> [\d.]+ USDT \(([+-][\d.,]+%)\)", bloco or ""),
                               queda=achar(r"Pior queda do patrimônio no caminho: ([+-]?[\d.,]+%)", bloco or ""),
                               btc=achar(r"só comprar BTC e segurar: ([+-][\d.,]+%)", bloco or ""),
                               abertas=achar(r"^Ainda abertas no fim: (.+)$", bloco or ""))
            dados[nome]["metricas"] = metricas(dados[nome]["ops"], dados[nome]["queda"])

    # ----- 2. tabela-resumo DEV x VAL -----
    partes.append("## 2. Tabela-resumo (DEV e VAL lado a lado)\n")
    linhas = []
    for teste in ORDEM:
        linha = {"teste": teste}
        for per in PERIODOS:
            d = dados[f"{teste}_{per}"]
            mt = d["metricas"] or {}
            linha[f"{per} resultado"] = d["resultado"] or "—"
            linha[f"{per} ops"] = mt.get("operações", 0)
            linha[f"{per} acerto"] = mt.get("% de acerto", "—")
            linha[f"{per} média/op"] = mt.get("média por operação", "—")
            linha[f"{per} fator"] = mt.get("fator de lucro", "—")
            linha[f"{per} pior queda"] = d["queda"] or "—"
        linhas.append(linha)
    partes.append(md_tabela(pd.DataFrame(linhas)) + "\n")

    # ----- 3. contexto de mercado -----
    partes.append("## 3. BTC/USDT no período (velas diárias da Binance via ccxt)\n")
    partes.append("Variação % = fechamento do último dia ÷ abertura do primeiro dia − 1.\n")
    for arq, titulo in [("btc_periodos.csv", "### Por período\n"), ("btc_meses.csv", "### Por mês\n")]:
        caminho = os.path.join(RES, arq)
        partes.append(titulo)
        if os.path.exists(caminho):
            b = pd.read_csv(caminho).rename(columns={
                "periodo": "período", "ate": "até", "variacao_pct": "variação %", "maxima": "máxima",
                "minima": "mínima", "mes": "mês", "pct_mare_liberada": "% dias com maré liberada"})
            partes.append(md_tabela(b) + "\n")
        else:
            partes.append(f"_arquivo `resultados2/{arq}` não encontrado_\n")
            erros.append(("contexto de mercado", f"{arq} não foi gerado"))

    # maré liberada por período (item e)
    mare = {}
    cmare = os.path.join(RES, "mare_dias.csv")
    if os.path.exists(cmare):
        md = pd.read_csv(cmare)
        mare = {r["periodo"]: r for _, r in md.iterrows()}
        partes.append("### Maré longa liberada (BTC acima da média de 200 dias)\n")
        partes.append(md_tabela(md.rename(columns={
            "periodo": "período", "ate": "até", "dias_mare_liberada": "dias liberados",
            "pct_mare_liberada": "% dias liberados", "dias_sem_leitura": "dias sem leitura"})) + "\n")
    else:
        erros.append(("contexto de mercado", "mare_dias.csv não foi gerado"))

    # ----- 4. uma seção por teste -----
    partes.append("## 4. Testes\n")
    for teste in ORDEM:
        modo = TESTES[teste][0]
        com_mare = "mare" in teste
        partes.append(f"### {teste}\n")
        partes.append(f"Modo: `{modo}` | mudança no config.py: `{DESCRICAO[teste]}`\n")
        for per, (a, b) in PERIODOS.items():
            nome = f"{teste}_{per}"
            d = dados[nome]
            ops = d["ops"]
            partes.append(f"#### {nome} — `python backtest.py {modo} --inicio {a} --fim {b}`\n")
            partes.append("**a) Resumo impresso pelo backtest**\n")
            partes.append("```\n" + (d["bloco"] or f"(sem bloco de resumo — veja resultados2/{nome}/saida.txt)") + "\n```\n")
            if ops is None or len(ops) == 0:
                partes.append("**b) Por motivo de saída**\n\nnenhuma operação\n")
                partes.append("**c) Por mês de `fechou`**\n\nnenhuma operação\n")
                partes.append("**d) Métricas**\n\nnenhuma operação\n")
            else:
                o = ops.copy()
                o["mes"] = o["fechou"].dt.to_period("M").astype(str)
                partes.append("**b) Por motivo de saída**\n")
                partes.append(md_tabela(agrupar(o, "motivo", "motivo")) + "\n")
                partes.append("**c) Por mês de `fechou`**\n")
                partes.append(md_tabela(agrupar(o, "mes", "mês")) + "\n")
                partes.append("**d) Métricas**\n")
                mt = d["metricas"]
                partes.append(md_tabela(pd.DataFrame({"métrica": list(mt), "valor": list(mt.values())})) + "\n")
            if com_mare:
                partes.append("**e) Maré longa liberada no período**\n")
                r = mare.get(per)
                if r is not None:
                    partes.append(f"{r['pct_mare_liberada']}% dos dias ({r['dias_mare_liberada']} de {r['dias']} "
                                  f"dias com o BTC acima da média de 200 dias; "
                                  f"{r['dias_sem_leitura']} dia(s) sem leitura).\n")
                else:
                    partes.append("_sem dados de maré_\n")

    # ----- 5. erros -----
    partes.append("## 5. Erros\n")
    if erros:
        for quem, msg in erros:
            partes.append(f"- **{quem}**:\n\n```\n{msg}\n```\n")
    else:
        partes.append(f"Nenhum erro: as {len(ORDEM) * len(PERIODOS)} execuções terminaram com código 0 "
                      "e geraram o arquivo de treino.\n")

    destino = os.path.join(RES, "RESULTADOS2.md")
    open(destino, "w", encoding="utf-8").write("\n".join(partes) + "\n")
    print(f"gravado: {destino} ({os.path.getsize(destino)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
