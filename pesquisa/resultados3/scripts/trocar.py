#!/usr/bin/env python3
"""Restaura config.py do backup desta bateria e aplica SÓ as trocas de um teste.

  python resultados3/scripts/trocar.py <nome_do_teste>
  python resultados3/scripts/trocar.py --restaurar

BASE de todos os testes: modo rompimento com
    rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03)
    escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)   (entrada tudo de uma vez)
    mare_longa=False
A ocorrência INTEIRA de "rompimento=dict(...)" é trocada, conferindo que ela aparece
exatamente 1 vez. Sai com 0 se aplicou, 2 se não deu.
"""
import re, shutil, sys, os

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(RAIZ, "config.py.base3")   # cópia do config.py como estava antes da bateria
ALVO = os.path.join(RAIZ, "config.py")

# ---- linhas do config.py.base3 que as trocas mexem ----
ROMP_DICT_RE = re.compile(r"^[ \t]*rompimento=dict\([^()]*\),[ \t]*$", re.MULTILINE)
ROMP_DICT_NOVO = "        rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),"

ROMP_1A_LINHA = '        fatia=0.50, top_n=20, max_posicoes=3, tf="1h", tf_tendencia="1d",'
ROMP_COMITE = "        risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,"
ROMP_ESCADA = "        escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0),"
TAXA = '    "taxa": 0.001,                 # 0,1% por compra/venda'

MAJORS = ('        universo_fixo=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",\n'
          '                       "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"],')

# troca = (texto antigo, texto novo); o antigo tem que aparecer 1 vez e sumir depois
T_MAJORS = (ROMP_1A_LINHA, ROMP_1A_LINHA + "\n" + MAJORS)
T_MARE = (ROMP_COMITE, ROMP_COMITE.replace("mare_longa=False", "mare_longa=True"))
T_TAXA = (TAXA, '    "taxa": 0.002,                 # 0,2% por compra/venda (custo dobrado: escorregao de preco)')

# teste -> (modo do backtest, trocas ALÉM da base, períodos)
TESTES = {
    "base":        ("rompimento", [], ["P2022", "P2023", "P2024", "DEV", "VAL"]),
    "majors":      ("rompimento", [T_MAJORS], ["P2022", "P2023", "P2024", "DEV", "VAL"]),
    "majors_mare": ("rompimento", [T_MAJORS, T_MARE], ["P2022", "P2023", "P2024", "DEV", "VAL"]),
    "base_taxa2":  ("rompimento", [T_TAXA], ["DEV", "VAL"]),
}


def aplicar_base(texto):
    """Troca a ocorrência inteira de rompimento=dict(...) e confere o resto da base."""
    achados = ROMP_DICT_RE.findall(texto)
    if len(achados) != 1:
        return None, f'ERRO: "rompimento=dict(...)" aparece {len(achados)} vez(es) (esperado 1).'
    antigo = achados[0]
    texto = ROMP_DICT_RE.sub(lambda _: ROMP_DICT_NOVO, texto, count=1)
    if texto.count(ROMP_DICT_NOVO) != 1:
        return None, "ERRO: a troca da base nao ficou aplicada."
    for nome, linha in (("escada tudo de uma vez", ROMP_ESCADA), ("comite com mare_longa=False", ROMP_COMITE)):
        if texto.count(linha) != 1:
            return None, f"ERRO: a linha da base ({nome}) aparece {texto.count(linha)} vez(es) (esperado 1)."
    return texto, f"base: {antigo.strip()}  ->  {ROMP_DICT_NOVO.strip()}"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    nome = sys.argv[1]
    base = open(BASE, encoding="utf-8").read()

    if nome == "--restaurar":
        shutil.copyfile(BASE, ALVO)
        print("OK: config.py restaurado do backup config.py.base3")
        return 0
    if nome not in TESTES:
        print(f"ERRO: teste desconhecido: {nome}")
        return 2

    texto, msg = aplicar_base(base)
    if texto is None:
        print(msg)
        return 2
    print(f"OK  {msg}")

    _modo, trocas, _per = TESTES[nome]
    antes = texto
    for antigo, novo in trocas:                        # confere ANTES de aplicar
        n = antes.count(antigo)
        if n != 1:
            print(f"ERRO: o texto antigo aparece {n} vez(es) (esperado 1).\n  antigo: {antigo.strip()}")
            return 2
        texto = texto.replace(antigo, novo, 1)

    open(ALVO, "w", encoding="utf-8").write(texto)
    gravado = open(ALVO, encoding="utf-8").read()

    # confere DEPOIS de gravar: a base ficou e cada troca ficou exatamente 1 vez
    if gravado.count(ROMP_DICT_NOVO) != 1:
        print("ERRO: a linha da base sumiu do arquivo gravado.")
        return 2
    for antigo, novo in trocas:
        if gravado.count(novo) != 1:
            print(f"ERRO: a troca nao ficou 1 vez no arquivo gravado:\n  novo: {novo.strip()}")
            return 2
    print(f"OK  {nome}: {len(trocas)} troca(s) alem da base")
    for antigo, novo in trocas:
        for l in antigo.splitlines():
            print(f"  - {l}")
        for l in novo.splitlines():
            print(f"  + {l}")
    # confirma que o python consegue importar e que os parametros sao os esperados
    return 0


if __name__ == "__main__":
    sys.exit(main())
