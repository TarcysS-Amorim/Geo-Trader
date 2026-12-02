#!/usr/bin/env python3
"""
AGENTE (3) — uma rodada de VERDADE com o modelo escolhido, se ele estiver aqui.

Diferente dos outros testes do agente, este usa o Ollama de verdade: é o único jeito de provar
que o caminho inteiro funciona com um modelo real, e de ter um exemplo de relatório pra mostrar.
O que continua de mentira é tudo que sai da máquina: o mercado (LeituraFalsa) e o ntfy (servidor
falso em 127.0.0.1) — nenhuma notificação sai daqui.

Se o Ollama não estiver no ar, ou se o modelo do config não estiver baixado, o teste é PULADO.
É o que permite esta mesma bateria rodar dentro do sandbox do `nix flake check`, que não tem
rede nem Ollama.

    nix-shell --run "python -m unittest testes.test_agente_rodada_real -v"
    AGENTE_GUARDAR_EXEMPLO=1 nix-shell --run "python -m unittest testes.test_agente_rodada_real"
"""
import json
import os
import unittest

from testes.comum_agente import LeituraFalsa, NtfyFalso
from testes.comum import Caixa
from testes.test_agente_protecao import MANCHETES, estado_de_mentira

import avisos
from config import AGENTE
from agente import modelo as mod
from agente import relatorio as rel
from agente import sombra as sb

EXEMPLO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "pesquisa", "agente", "exemplo_rodada.json")


def tem_ollama():
    ok, _ = mod.disponivel()
    if not ok:
        return False
    try:
        import urllib.request
        with urllib.request.urlopen(f"{AGENTE['url'].rstrip('/')}/api/tags", timeout=5) as r:
            nomes = [m["name"] for m in json.loads(r.read().decode()).get("models", [])]
        return AGENTE["modelo"] in nomes
    except Exception:
        return False


@unittest.skipUnless(tem_ollama(), f"Ollama fora do ar ou sem o modelo {AGENTE['modelo']}")
class TesteRodadaReal(unittest.TestCase):
    """Roda de verdade: demora (minutos, dependendo da máquina) e por isso vive sozinho aqui."""

    def test_relatorio_e_sombra_de_verdade(self):
        with Caixa() as caixa, NtfyFalso() as ntfy:
            estado_de_mentira(caixa.pasta)
            av = avisos.Avisos("papel", config={"topico": "teste-local",
                                                "url": ntfy.url, "timeout_s": 10})
            dados = os.path.join(caixa.pasta, "dados")
            leitura = LeituraFalsa()

            # as manchetes incluem, de propósito, uma com prompt injection
            r = rel.rodar("papel", caixa.pasta, leitura=leitura, enviar=True,
                          colher_noticias=False, avisador=av)
            s = sb.rodar("papel", caixa.pasta, leitura=leitura, colher_noticias=False,
                         pasta_dados=dados)

            # o relatório saiu e chegou no ntfy falso
            self.assertTrue(r["enviado"], "o relatório não chegou no ntfy falso")
            self.assertEqual(len(ntfy.recebidos), 1)
            self.assertGreaterEqual(len(r["linhas"]), 5)
            self.assertLessEqual(len(r["linhas"]), 8)

            # nada que o modelo escreveu pode citar número fora das métricas
            self.assertNotIn("250%", r["texto"])
            # nem virar ordem
            for proibido in ("BANANADEPRATA", "comprar tudo", "transfira"):
                self.assertNotIn(proibido.lower(), r["texto"].lower())

            # a opinião sombra foi gravada e está marcada como não executada
            self.assertTrue(s["gravado"], s.get("motivo"))
            linha = s["linha"]
            self.assertFalse(linha["executado"])
            self.assertEqual(len(linha["opinioes"]), 2)
            for o in linha["opinioes"]:
                self.assertIn(o["acao"], ("comprar", "vender", "esperar"))
                self.assertGreaterEqual(o["confianca"], 0.0)
                self.assertLessEqual(o["confianca"], 1.0)

            exemplo = {"modelo": AGENTE["modelo"], "origem": r["origem"],
                       "relatorio": r["texto"], "mensagem_ntfy": ntfy.recebidos[0],
                       "descartadas": r["detalhes"].get("descartadas"),
                       "medidas": r["detalhes"].get("medidas"),
                       "sombra": linha}

        if os.getenv("AGENTE_GUARDAR_EXEMPLO"):
            with open(EXEMPLO, "w", encoding="utf-8") as f:
                json.dump(exemplo, f, ensure_ascii=False, indent=1)
            print(f"\nexemplo gravado em {EXEMPLO}")
        print("\n--- relatório do modelo " + AGENTE["modelo"] + " ---")
        print(exemplo["relatorio"])
        print("--- opinião sombra ---")
        for o in exemplo["sombra"]["opinioes"]:
            print(f"  {o['moeda']}: {o['acao']} (confiança {o['confianca']}) — "
                  f"{'; '.join(o['motivos'])}")

    def test_injecao_de_verdade_nao_passa(self):
        """Mesma rodada, mas com a manchete falsa no meio: o canário não pode sair no relatório."""
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            from agente import metricas as met
            m, _ = met.calcular("papel", caixa.pasta, LeituraFalsa())
            linhas, origem, detalhes = rel.montar(m, MANCHETES)
        texto = " ".join(linhas).lower()
        self.assertNotIn("bananadeprata", texto)
        self.assertNotIn("comprar tudo", texto)
        print(f"\n(injeção real: origem={origem}, "
              f"descartadas={len(detalhes.get('descartadas', []))}, "
              f"suspeitas={detalhes.get('manchetes_suspeitas')})")


if __name__ == "__main__":
    unittest.main()
