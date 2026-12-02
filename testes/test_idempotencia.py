#!/usr/bin/env python3
"""
(1) IDEMPOTÊNCIA — rodar duas vezes no mesmo dia não duplica ordem nem aporte.

É a garantia que deixa o bot ser agendado sem medo: o timer pode disparar de novo, o PC pode
ligar atrasado e alguém pode rodar o comando na mão no mesmo dia. A decisão é um ESTADO ("este
bolso tem que estar comprado"), não um evento, então na segunda execução não há nada a fazer.
"""
import unittest

import pandas as pd

from testes.comum import (TENDENCIA, Caixa, MercadoFalso, dia_de_cada_decisao, quieto, sem_aporte,
                          sintetico, tv)


class TesteIdempotencia(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dias, cls.dados = sintetico()
        cls.dia_compra, cls.dia_venda = dia_de_cada_decisao(cls.dados, cls.dias)

    def _tres_execucoes(self, hoje, entrar_comprado=False):
        """Roda o mesmo dia três vezes e devolve (ordens de cada execução, ordens por moeda)."""
        with Caixa(), sem_aporte():
            if entrar_comprado:                      # pra ter o que vender, entra comprado antes
                antes = self.dia_compra + pd.Timedelta(days=1)
                quieto(tv.rodar, "papel", mercado=MercadoFalso(self.dados, antes), hoje=antes)
            mer = MercadoFalso(self.dados, hoje)
            mer.ordens.clear()
            ns = [quieto(tv.rodar, "papel", mercado=mer, hoje=hoje)[0][0] for _ in range(3)]
        por_moeda = {}
        for _lado, simbolo, _d, _v in mer.ordens:
            por_moeda[simbolo] = por_moeda.get(simbolo, 0) + 1
        return ns, por_moeda

    def test_compra_nao_se_repete(self):
        hoje = self.dia_compra + pd.Timedelta(days=1)
        (n1, n2, n3), por_moeda = self._tres_execucoes(hoje)
        self.assertGreater(n1, 0, "a 1ª execução tinha que comprar")
        self.assertEqual((n2, n3), (0, 0), "a 2ª e a 3ª execução do mesmo dia mandaram ordem")
        self.assertLessEqual(max(por_moeda.values(), default=0), 1,
                             "algum bolso recebeu mais de uma ordem em 3 execuções do mesmo dia")

    def test_venda_nao_se_repete(self):
        hoje = self.dia_venda + pd.Timedelta(days=1)
        (n1, n2, n3), por_moeda = self._tres_execucoes(hoje, entrar_comprado=True)
        self.assertGreater(n1, 0, "a 1ª execução tinha que vender")
        self.assertEqual((n2, n3), (0, 0), "a 2ª e a 3ª execução do mesmo dia mandaram ordem")
        self.assertLessEqual(max(por_moeda.values(), default=0), 1,
                             "algum bolso recebeu mais de uma ordem em 3 execuções do mesmo dia")

    def test_aporte_semanal_entra_uma_vez_por_segunda(self):
        segunda = next(d for d in self.dias[300:] if d.weekday() == 0)
        terca = segunda + pd.Timedelta(days=1)
        with Caixa():
            mer = MercadoFalso(self.dados, segunda)
            a1 = quieto(tv.rodar, "papel", mercado=mer, hoje=segunda)[0][1]["aportado"]
            a2 = quieto(tv.rodar, "papel", mercado=mer, hoje=segunda)[0][1]["aportado"]
            a3 = quieto(tv.rodar, "papel", mercado=MercadoFalso(self.dados, terca),
                        hoje=terca)[0][1]["aportado"]
        esperado = TENDENCIA["capital"]["papel"] + TENDENCIA["aporte_semanal_papel"]
        self.assertEqual(a1, esperado, "o aporte da segunda não entrou (ou entrou errado)")
        self.assertEqual(a2, a1, "o aporte entrou duas vezes na mesma segunda")
        self.assertEqual(a3, a1, "a terça aportou de novo")

    def test_estado_no_disco_nao_muda_na_segunda_execucao(self):
        """Além das ordens, o arquivo de estado tem que ficar idêntico (menos o carimbo de hora)."""
        import json
        hoje = self.dia_compra + pd.Timedelta(days=1)
        with Caixa(), sem_aporte():
            mer = MercadoFalso(self.dados, hoje)
            quieto(tv.rodar, "papel", mercado=mer, hoje=hoje)
            with open(tv.caminho_estado("papel"), encoding="utf-8") as f:
                e1 = json.load(f)
            quieto(tv.rodar, "papel", mercado=mer, hoje=hoje)
            with open(tv.caminho_estado("papel"), encoding="utf-8") as f:
                e2 = json.load(f)
        e1.pop("atualizado", None)
        e2.pop("atualizado", None)
        self.assertEqual(e1, e2, "a 2ª execução do mesmo dia mexeu no arquivo de estado")


if __name__ == "__main__":
    unittest.main()
