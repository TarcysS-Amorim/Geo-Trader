#!/usr/bin/env python3
"""Restaura config.py a partir de config.py.original e aplica a troca de UMA variante.

Uso: python resultados/scripts/trocar.py <nome_do_teste>
     python resultados/scripts/trocar.py --restaurar

Sai com codigo 0 se a troca foi aplicada (ou restaurada), 2 se o texto antigo nao
aparece exatamente 1 vez no config original.
"""
import shutil, sys, os

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORIG = os.path.join(RAIZ, "config.py.original")
ALVO = os.path.join(RAIZ, "config.py")

SWING_ESCADA = 'escada=dict(fracao=0.2, degraus=3, distancia_atr=2.0)'
SUP_ESCADA = 'escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.05)'

VARIANTES = {
    "swing_730_2degraus": (SWING_ESCADA, 'escada=dict(fracao=0.2, degraus=2, distancia_atr=2.0)'),
    "swing_730_tudo":     (SWING_ESCADA, 'escada=dict(fracao=1.0, degraus=1, distancia_atr=2.0)'),
    "suporte_730_conf2":  (SUP_ESCADA, 'escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.02)'),
    "suporte_730_conf8":  (SUP_ESCADA, 'escada=dict(tipo="confirmacao", fracao=0.5, confirma=0.08)'),
    "suporte_730_tudo":   (SUP_ESCADA, 'escada=dict(tipo="confirmacao", fracao=1.0, confirma=0.05)'),
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    nome = sys.argv[1]
    original = open(ORIG, encoding="utf-8").read()

    if nome in ("--restaurar", "base"):
        shutil.copyfile(ORIG, ALVO)
        print(f"OK: config.py restaurado do original (sem mudanca) [{nome}]")
        return 0

    if nome not in VARIANTES:
        print(f"ERRO: variante desconhecida: {nome}")
        return 2

    antigo, novo = VARIANTES[nome]
    n = original.count(antigo)
    if n != 1:
        print(f"ERRO: o texto antigo aparece {n} vez(es) no config.py.original (esperado 1). "
              f"Teste {nome} NAO aplicado.")
        print(f"  antigo: {antigo}")
        return 2

    novo_texto = original.replace(antigo, novo)
    open(ALVO, "w", encoding="utf-8").write(novo_texto)

    # confere que a troca realmente ficou no arquivo gravado
    gravado = open(ALVO, encoding="utf-8").read()
    if gravado.count(novo) != 1 or gravado.count(antigo) != 0:
        print(f"ERRO: a troca nao ficou aplicada no config.py para {nome}.")
        return 2
    print(f"OK: {nome}")
    print(f"  antigo: {antigo}")
    print(f"  novo:   {novo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
