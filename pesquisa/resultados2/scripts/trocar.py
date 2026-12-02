#!/usr/bin/env python3
"""Restaura config.py do config.py.original e aplica SÓ as trocas de um teste.

  python resultados2/scripts/trocar.py <nome_do_teste>
  python resultados2/scripts/trocar.py --restaurar

Confere que cada texto antigo aparece exatamente 1 vez no original e que cada texto novo
ficou exatamente 1 vez no arquivo gravado. Sai com 0 se aplicou, 2 se não deu.
"""
import shutil, sys, os

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORIG = os.path.join(RAIZ, "config.py.original")
ALVO = os.path.join(RAIZ, "config.py")

# linhas do config.py.original que cada troca mexe
SWING_COMITE = '        risco_min=-0.5, fng_max=80, fund_min=0.4, mare_longa=False,'
SUP_COMITE = '        risco_min=-0.3, fng_max=75, fund_min=0.75, mare_min=-0.06, mare_longa=False,'
ROMP_COMITE = '        risco_min=-0.5, fng_max=None, fund_min=0.4, mare_longa=False,'
ROMP_DIAS = '        rompimento=dict(dias=20, volume_min=1.5, max_esticado=0.03),'
ROMP_ESCADA = '        escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0),'

LIGA_SWING = (SWING_COMITE, SWING_COMITE.replace("mare_longa=False", "mare_longa=True"))
LIGA_SUP = (SUP_COMITE, SUP_COMITE.replace("mare_longa=False", "mare_longa=True"))
LIGA_ROMP = (ROMP_COMITE, ROMP_COMITE.replace("mare_longa=False", "mare_longa=True"))
DIAS_55 = (ROMP_DIAS, '        rompimento=dict(dias=55, volume_min=1.5, max_esticado=0.03),')
ESCADA_CONF = (ROMP_ESCADA, '        escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05),')

# teste -> (modo do backtest, lista de trocas)
TESTES = {
    "swing":            ("swing", []),
    "swing_mare":       ("swing", [LIGA_SWING]),
    "suporte":          ("suporte", []),
    "suporte_mare":     ("suporte", [LIGA_SUP]),
    "romp20":           ("rompimento", []),
    "romp20_mare":      ("rompimento", [LIGA_ROMP]),
    "romp55":           ("rompimento", [DIAS_55]),
    "romp55_mare":      ("rompimento", [DIAS_55, LIGA_ROMP]),
    "romp20_conf_mare": ("rompimento", [LIGA_ROMP, ESCADA_CONF]),
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    nome = sys.argv[1]
    original = open(ORIG, encoding="utf-8").read()

    if nome == "--restaurar":
        shutil.copyfile(ORIG, ALVO)
        print("OK: config.py restaurado do original")
        return 0
    if nome not in TESTES:
        print(f"ERRO: teste desconhecido: {nome}")
        return 2

    _modo, trocas = TESTES[nome]
    texto = original
    for antigo, novo in trocas:                       # confere ANTES de aplicar
        n = original.count(antigo)
        if n != 1:
            print(f"ERRO: o texto antigo aparece {n} vez(es) no config.py.original (esperado 1).")
            print(f"  antigo: {antigo.strip()}")
            return 2
        texto = texto.replace(antigo, novo)

    open(ALVO, "w", encoding="utf-8").write(texto)
    gravado = open(ALVO, encoding="utf-8").read()
    for antigo, novo in trocas:                       # confere DEPOIS de gravar
        # o texto novo tem que ter aumentado em exatamente 1 (outro modo pode já ter linha igual)
        if gravado.count(novo) != original.count(novo) + 1 or gravado.count(antigo) != 0:
            print(f"ERRO: a troca não ficou aplicada ({novo.strip()})")
            return 2
    if not trocas:
        print(f"OK: {nome} (config atual, sem troca)")
    else:
        print(f"OK: {nome} ({len(trocas)} troca(s))")
        for antigo, novo in trocas:
            print(f"  - {antigo.strip()}")
            print(f"  + {novo.strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
