#!/usr/bin/env python3
"""Monta resultados/RESULTADOS.md a partir das saidas gravadas em resultados/<teste>/.

Uso (dentro do nix-shell): python resultados/scripts/analisar.py
"""
import os, re, sys
from datetime import datetime
import pandas as pd
import ccxt

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(RAIZ, "resultados")

# nome, modo, dias, descricao da mudanca no config
TESTES = [
    ("day_30", "day", 30, "nenhuma (config atual)"),
    ("day_90", "day", 90, "nenhuma (config atual)"),
    ("swing_180", "swing", 180, "nenhuma (config atual)"),
    ("swing_365", "swing", 365, "nenhuma (config atual)"),
    ("swing_730", "swing", 730, "nenhuma (config atual)"),
    ("suporte_180", "suporte", 180, "nenhuma (config atual)"),
    ("suporte_365", "suporte", 365, "nenhuma (config atual)"),
    ("suporte_730", "suporte", 730, "nenhuma (config atual)"),
    ("hold_1500", "hold", 1500, "nenhuma (config atual)"),
    ("swing_730_2degraus", "swing", 730, 'MODOS["swing"]: escada=dict(fracao=0.2, degraus=2, distancia_atr=2.0)'),
    ("swing_730_tudo", "swing", 730, 'MODOS["swing"]: escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)'),
    ("suporte_730_conf2", "suporte", 730, 'MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.02)'),
    ("suporte_730_conf8", "suporte", 730, 'MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.08)'),
    ("suporte_730_tudo", "suporte", 730, 'MODOS["suporte"]: escada=dict(tipo="confirmacao", fracao=1.0, confirma=0.05)'),
]


# ---------- utilidades ----------
def ler(caminho):
    if not os.path.exists(caminho):
        return None
    return open(caminho, encoding="utf-8", errors="replace").read()


def bloco_resumo(saida):
    """Do inicio da linha que comeca com '[modo]' ate a linha 'Detalhes:' (inclusive)."""
    if not saida:
        return None
    linhas = saida.splitlines()
    ini = next((i for i, l in enumerate(linhas) if re.match(r"^\[\w+\] \d+ dias:", l)), None)
    if ini is None:
        return None
    fim = next((i for i, l in enumerate(linhas[ini:], ini) if l.startswith("Detalhes:")), len(linhas) - 1)
    return "\n".join(linhas[ini:fim + 1])


def achar(padrao, texto, grupo=1):
    if not texto:
        return None
    m = re.search(padrao, texto, re.MULTILINE)
    return m.group(grupo) if m else None


def md_tabela(df, cabecalhos=None):
    if df is None or len(df) == 0:
        return "nenhuma operação"
    cols = list(df.columns) if cabecalhos is None else cabecalhos
    linhas = ["| " + " | ".join(str(c) for c in cols) + " |",
              "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        linhas.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(linhas)


def agrupar(ops, chaves, rotulos):
    """nº de operações, % de acerto (lucro_pct > 0) e soma de pnl."""
    if ops is None or len(ops) == 0:
        return None
    g = ops.groupby(chaves, dropna=False)
    t = pd.DataFrame({
        "operações": g.size(),
        "% de acerto": (g["lucro_pct"].apply(lambda s: (s > 0).mean()) * 100).round(1),
        "soma de pnl": g["pnl"].sum().round(2),
    }).reset_index()
    t.columns = rotulos + ["operações", "% de acerto", "soma de pnl"]
    return t


def params_modos(original):
    """Copia literal dos dicts de cada modo no config.py.original."""
    saida = {}
    for nome in ("day", "swing", "suporte", "hold"):
        marca = f'    "{nome}": dict('
        i = original.find(marca)
        if i < 0:
            saida[nome] = "(não encontrado no config.py.original)"
            continue
        j, nivel = original.find("(", i), 0
        k = j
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
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    partes = ["# Resultados dos backtests\n",
              f"Gerado em: **{agora}**  ",
              f"ccxt: **{ccxt.__version__}** | pandas: **{pd.__version__}**  ",
              "Máquina: NixOS, execução dentro do nix-shell do projeto (`~/cripto_bot`)\n",
              "## 1. Parâmetros dos modos (cópia literal do `config.py.original`)\n"]
    pm = params_modos(original)
    for nome in ("day", "swing", "suporte", "hold"):
        partes.append(f"### `MODOS[\"{nome}\"]`\n\n```python\n{pm[nome]}\n```\n")

    # ----- carrega cada teste -----
    dados, erros = {}, []
    erros_arq = ler(os.path.join(RES, "erros.txt"))
    if erros_arq and erros_arq.strip():
        erros.append(("arquivo resultados/erros.txt", erros_arq.strip()))

    resumo_linhas = []
    for nome, modo, dias, mudanca in TESTES:
        pasta = os.path.join(RES, nome)
        saida = ler(os.path.join(pasta, "saida.txt"))
        treino = os.path.join(pasta, f"treino_backtest_{modo}.txt")
        ops = None
        if os.path.exists(treino) and os.path.getsize(treino) > 0:
            try:
                ops = pd.read_json(treino, lines=True)
                ops["fechou"] = pd.to_datetime(ops["fechou"])
            except Exception as e:  # noqa
                erros.append((nome, f"falha ao ler {treino}: {e}"))
                ops = None
        bloco = bloco_resumo(saida)
        if saida is None:
            erros.append((nome, "não há saida.txt — teste não rodou"))
        elif bloco is None:
            erros.append((nome, "a saída não traz o bloco de resumo do backtest (veja saida.txt)"))
        codigo = achar(r"codigo de saida: (\d+)", saida or "")
        if codigo not in (None, "0"):
            erros.append((nome, f"backtest terminou com código de saída {codigo}"))
        dados[nome] = dict(modo=modo, dias=dias, mudanca=mudanca, saida=saida, bloco=bloco, ops=ops)

        # linha da tabela-resumo
        res = achar(r"^\[\w+\] \d+ dias: [\d.]+ -> [\d.]+ USDT \(([+-][\d.,]+%)\)", bloco or "", 1)
        queda = achar(r"Pior queda do patrimônio no caminho: ([+-]?[\d.,]+%)", bloco or "")
        btc = achar(r"só comprar BTC e segurar: ([+-][\d.,]+%)", bloco or "")
        abertas = achar(r"^Ainda abertas no fim: (.+)$", bloco or "")
        n_abertas = len(abertas.split(", ")) if abertas else 0
        if ops is not None and len(ops):
            n_ops = len(ops)
            acerto = f"{(ops['lucro_pct'] > 0).mean() * 100:.1f}%"
            media = f"{ops['lucro_pct'].mean() * 100:+.2f}%"
        else:
            n_ops, acerto, media = 0, "—", "—"
        resumo_linhas.append({
            "teste": nome, "dias": dias, "resultado %": res or "—", "operações": n_ops,
            "% de acerto": acerto, "média por operação": media,
            "pior queda": queda or "—", "BTC comprar-e-segurar": btc or "—",
            "posições abertas no fim": (f"{n_abertas} ({abertas})" if n_abertas else "0"),
        })

    partes.append("## 2. Tabela-resumo\n")
    partes.append(md_tabela(pd.DataFrame(resumo_linhas)) + "\n")

    # ----- contexto de mercado -----
    partes.append("## 3. BTC/USDT por trimestre (velas diárias da Binance via ccxt)\n")
    btc_csv = os.path.join(RES, "btc_trimestres.csv")
    if os.path.exists(btc_csv):
        b = pd.read_csv(btc_csv)
        b = b.rename(columns={"primeiro_dia": "primeiro dia", "ultimo_dia": "último dia",
                              "variacao_pct": "variação %", "maxima": "máxima", "minima": "mínima",
                              "coberto_por": "coberto por", "trimestre_parcial": "trimestre parcial"})
        partes.append("Fonte: velas diárias de BTC/USDT na Binance, via ccxt "
                      "(`resultados/scripts/btc_trimestres.py`).  ")
        partes.append("Variação % = fechamento do último dia do trimestre ÷ abertura do primeiro dia do trimestre − 1. "
                      "A variação é sempre do trimestre inteiro; os testes de 730 dias começam em "
                      "2024-11-29 e o `hold_1500` em 2022-10-20, dentro do primeiro trimestre listado de cada um.\n")
        partes.append(md_tabela(b) + "\n")
    else:
        partes.append("_arquivo `resultados/btc_trimestres.csv` não encontrado_\n")
        erros.append(("contexto de mercado", "btc_trimestres.csv não foi gerado"))

    # ----- uma secao por teste -----
    partes.append("## 4. Testes\n")
    for nome, modo, dias, mudanca in TESTES:
        d = dados[nome]
        ops = d["ops"]
        partes.append(f"### {nome}\n")
        partes.append(f"Comando: `python backtest.py {modo} {dias}`  ")
        partes.append(f"Mudança no config.py: `{mudanca}`\n")
        partes.append("**a) Resumo impresso pelo backtest**\n")
        partes.append("```\n" + (d["bloco"] or "(sem bloco de resumo — veja resultados/%s/saida.txt)" % nome) + "\n```\n")

        if ops is None or len(ops) == 0:
            for titulo in ("**b) Por `completo` + `degraus_feitos`**",
                           "**c) Por `motivo` de saída**",
                           "**d) Por trimestre de `fechou`**"):
                partes.append(titulo + "\n\nnenhuma operação\n")
            continue

        o = ops.copy()
        o["trimestre"] = o["fechou"].dt.to_period("Q").astype(str)
        partes.append("**b) Por `completo` + `degraus_feitos`**\n")
        partes.append(md_tabela(agrupar(o, ["completo", "degraus_feitos"], ["completo", "degraus_feitos"])) + "\n")
        partes.append("**c) Por `motivo` de saída**\n")
        partes.append(md_tabela(agrupar(o, ["motivo"], ["motivo"])) + "\n")
        partes.append("**d) Por trimestre de `fechou`**\n")
        partes.append(md_tabela(agrupar(o, ["trimestre"], ["trimestre"])) + "\n")

    # ----- erros -----
    partes.append("## 5. Erros\n")
    partes.append(
        "**Ocorrência na execução da bateria (não afetou nenhum resultado):** na primeira execução, o script\n"
        "`resultados/scripts/rodar.sh` abortou logo depois de aplicar a troca do `swing_730_2degraus`, antes de\n"
        "rodar o backtest, porque o `set -e` do script somado ao `diff` (que retorna código 1 quando o config\n"
        "difere do original, como é esperado nas variantes) encerrou o laço. Os 9 testes base já tinham\n"
        "terminado e foram mantidos; o script foi corrigido e as 5 variantes rodaram em seguida, cada uma com a\n"
        "sua troca aplicada e conferida (ver `resultados/<teste>/config_diff.txt`). Logs: `resultados/bateria.log`\n"
        "e `resultados/bateria_variantes.log`.\n")
    if erros:
        for quem, msg in erros:
            partes.append(f"- **{quem}**:\n\n```\n{msg}\n```\n")
    else:
        partes.append("Nenhum erro: os 14 testes rodaram e geraram o arquivo de treino.\n")

    destino = os.path.join(RES, "RESULTADOS.md")
    open(destino, "w", encoding="utf-8").write("\n".join(partes) + "\n")
    print(f"gravado: {destino} ({os.path.getsize(destino)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
