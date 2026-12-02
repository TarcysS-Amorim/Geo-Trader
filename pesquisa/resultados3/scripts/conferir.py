#!/usr/bin/env python3
"""Confere, importando o config.py que esta valendo, que o teste pedido ficou certo.
   Uso: python resultados3/scripts/conferir.py <teste>   (sai 0 se ok, 2 se nao)"""
import sys, os
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "resultados3", "scripts"))
from config import C, MODOS            # noqa: E402
from trocar import TESTES              # noqa: E402

MAJORS = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT", "ADA/USDT",
          "LINK/USDT", "LTC/USDT", "TRX/USDT", "AVAX/USDT", "DOT/USDT"]

teste = sys.argv[1]
m = MODOS["rompimento"]
esperado = {
    "rompimento": dict(dias=55, volume_min=1.5, max_esticado=0.03),
    "escada": dict(fracao=1.0, degraus=1, distancia_atr=2.0),
    "mare_longa": teste == "majors_mare",
    "universo_fixo": MAJORS if teste in ("majors", "majors_mare") else None,
    "top_n": 20,
    "taxa": 0.002 if teste == "base_taxa2" else 0.001,
}
achado = {
    "rompimento": m["rompimento"], "escada": m["escada"], "mare_longa": m["mare_longa"],
    "universo_fixo": m.get("universo_fixo"), "top_n": m.get("top_n"), "taxa": C["taxa"],
}
ruim = [k for k in esperado if esperado[k] != achado[k]]
for k in esperado:
    print(f"  {'ok ' if k not in ruim else 'RUIM'} {k} = {achado[k]!r}" + ("" if k not in ruim else f"  (esperado {esperado[k]!r})"))
if ruim:
    print(f"ERRO: config.py nao bate com o teste {teste}: {', '.join(ruim)}")
    sys.exit(2)
print(f"CONFERIDO: config.py esta certo para o teste {teste} (modo {TESTES[teste][0]})")
