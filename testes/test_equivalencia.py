#!/usr/bin/env python3
"""
(2) EQUIVALÊNCIA — o bot ao vivo decide exatamente o que o backtest decidiria.

Em cima das velas congeladas de testes/dados_fixos/, dois confrontos:

  a) decisão pura, dia a dia: o `decidir()` que o tendencia_viva usa contra o `comprado()` que a
     H2 do longo_prazo.py usa;
  b) replay do bot inteiro, dia após dia, contra a carteira da H2 no mesmo período.

É o teste que impede a regra de "derivar": se alguém mudar a decisão de um lado só, ele acusa.
Os dois chamam o mesmo sinal_tendencia.py — este teste prova que também chamam do mesmo jeito.
"""
import unittest

from testes.comum import (TENDENCIA, Caixa, MercadoFalso, comprado, decidir, estado_h2_por_dia,
                          historico, indicadores, quieto, sem_aporte, tv)

DIAS_TESTE = 500            # os últimos 500 dias do arquivo fixo (com 400 de aquecimento antes)


class TesteEquivalencia(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dados = historico()
        if cls.dados is None:
            raise unittest.SkipTest("faltam as velas congeladas em testes/dados_fixos/")

    def test_decisao_dia_a_dia_bate_com_a_h2(self):
        divergentes, conferidos = [], 0
        for s, df in self.dados.items():
            ind = indicadores(df)
            for d in df.index[-DIAS_TESTE:]:
                viva = decidir(df[df.index <= d], TENDENCIA["media"])[0]
                h2 = comprado(ind.loc[d, "close"], ind.loc[d, "sma200"])
                conferidos += 1
                if viva != h2:
                    divergentes.append(f"{s} {d.date()}: tendencia_viva={viva} H2={h2}")
        self.assertGreaterEqual(conferidos, DIAS_TESTE, "conferiu dias de menos")
        self.assertEqual(divergentes[:3], [], f"{len(divergentes)} divergência(s) em {conferidos}")

    def test_replay_do_bot_bate_com_a_carteira_da_h2(self):
        dias = self.dados["BTC/USDT"].index[-DIAS_TESTE:]
        ini, fim = dias[0].strftime("%Y-%m-%d"), dias[-1].strftime("%Y-%m-%d")
        h2 = estado_h2_por_dia(self.dados, ini, fim)
        difs = []
        with Caixa(), sem_aporte():
            for d in dias:
                mer = MercadoFalso(self.dados, d)
                estado = quieto(tv.rodar, "papel", mercado=mer, hoje=d)[0][1]
                viva = {s: estado["bolsos"][s]["unidades"] > 0 for s in TENDENCIA["moedas"]}
                if d in h2 and viva != h2[d]:
                    difs.append(f"{d.date()}: tendencia_viva={viva} H2={h2[d]}")
        self.assertEqual(difs[:3], [],
                         f"{len(difs)} dia(s) com carteira diferente da H2 em {len(dias)} ({ini} a {fim})")


if __name__ == "__main__":
    unittest.main()
