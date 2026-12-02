#!/usr/bin/env python3
"""
(3) SEM OLHAR O FUTURO — a decisão de um dia não muda se dias posteriores forem acrescentados.

O erro clássico de backtest é deixar um dado de amanhã entrar na conta de hoje; aí o resultado
fica lindo no papel e some na vida real. A prova aqui é por construção: montam-se duas realidades
iguais até o dia do corte e muito diferentes dali em diante, e exige-se que tudo que vem ANTES do
corte seja idêntico nas duas — decisão, ordens e carteira.

Tem também a prova de que a vela de HOJE, que ainda está aberta, nunca entra na conta.
"""
import unittest

import pandas as pd

from testes.comum import TENDENCIA, Caixa, MercadoFalso, decidir, quieto, sem_aporte, sintetico, tv

N = 900
CORTES = (500, 650, 800)


class TesteSemFuturo(unittest.TestCase):

    def test_a_vela_de_hoje_e_jogada_fora(self):
        base = pd.Timestamp("2024-03-10")
        cruas = [[int((base - pd.Timedelta(days=k)).timestamp() * 1000), 1, 2, 0.5, 1.5, 9]
                 for k in range(5, -1, -1)]
        q = tv.quadro_diario(cruas, base)
        self.assertEqual(len(q), 5, "a vela de hoje, ainda aberta, entrou na conta")
        self.assertEqual(q.index.max(), base - pd.Timedelta(days=1))

    def test_decisao_pura_nao_muda_com_o_futuro(self):
        for corte in CORTES:
            with self.subTest(corte=corte):
                dias, bons = sintetico(N)
                _, ruins = sintetico(N, estragar_de=corte)
                difs = 0
                for s in TENDENCIA["moedas"]:
                    for d in dias[250:corte]:
                        a = decidir(bons[s][bons[s].index <= d], TENDENCIA["media"])[0]
                        b = decidir(ruins[s][ruins[s].index <= d], TENDENCIA["media"])[0]
                        difs += (a != b)
                self.assertEqual(difs, 0, f"{difs} decisão(ões) antes do corte mudaram com o futuro")

    def test_ordens_e_carteira_nao_mudam_com_o_futuro(self):
        for corte in CORTES:
            with self.subTest(corte=corte):
                dias, bons = sintetico(N)
                _, ruins = sintetico(N, estragar_de=corte)
                dT = dias[corte]
                saidas = []
                for dados in (bons, ruins):
                    with Caixa(), sem_aporte():
                        ordens, estado, foto = [], None, {}
                        for d in dias[250:corte + 1]:
                            mer = MercadoFalso(dados, d)
                            if d == dT:            # foto ANTES de executar o dia do corte
                                foto = ({s: round(estado["bolsos"][s]["unidades"], 10)
                                         for s in TENDENCIA["moedas"]} if estado else {})
                            estado = quieto(tv.rodar, "papel", mercado=mer, hoje=d)[0][1]
                            if d < dT:
                                ordens += [(a, b, str(c)) for a, b, c, _ in mer.ordens]
                        saidas.append((ordens, foto))
                (oa, fa), (ob, fb) = saidas
                self.assertTrue(oa, "o cenário não gerou ordem nenhuma: o teste não provaria nada")
                self.assertEqual(oa, ob, "as ordens antes do corte mudaram por causa do futuro")
                self.assertEqual(fa, fb, "a carteira na abertura do dia do corte mudou")

                # e o estrago TEM que mudar alguma coisa depois do corte, senão o teste é cego
                depois_a = decidir(bons["BTC/USDT"], TENDENCIA["media"])[0]
                depois_b = decidir(ruins["BTC/USDT"], TENDENCIA["media"])[0]
                fecha_igual = (bons["BTC/USDT"]["close"].iloc[-1] == ruins["BTC/USDT"]["close"].iloc[-1])
                self.assertFalse(depois_a == depois_b and fecha_igual,
                                 "o futuro estragado não mudou nada nem depois do corte")


if __name__ == "__main__":
    unittest.main()
