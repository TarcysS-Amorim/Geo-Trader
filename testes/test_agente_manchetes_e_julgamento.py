#!/usr/bin/env python3
"""
AGENTE (4) — as manchetes do dia e a proibição de julgar valor.

Duas correções, as duas offline:

  1. rodar duas vezes no mesmo dia continua achando as manchetes do dia. Foi um erro de verdade:
     a lista de "vistas" impedia a manchete de voltar no feed, então a SEGUNDA execução do dia
     recebia zero e o modelo escrevia "sem manchetes hoje" num dia com 28 manchetes;
  2. linha (ou motivo) que julga o tamanho de um número — "pouco", "muito", "bom", "ruim" — não
     vira relatório. O relatório conta fatos e os números das métricas; quem decide se o número é
     bom ou ruim é quem está lendo.
"""
import json
import os
import unittest

from testes.comum import Caixa
from testes.comum_agente import LeituraFalsa, OllamaFalso
from testes.test_agente_protecao import config, estado_de_mentira

from agente import noticias as noti
from agente import protecao as prot


class TesteManchetesDoDia(unittest.TestCase):

    def test_segunda_coleta_do_dia_nao_vem_vazia(self):
        """O erro de verdade: o relatório coletava, marcava tudo como "visto", e a opinião que
        rodava logo depois recebia zero manchetes e escrevia "sem manchetes hoje"."""
        feed = [{"fonte": "teste", "titulo": f"Mercado e juros: noticia {i}", "ts": 1796191202}
                for i in range(5)]
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            original = noti.ler_feed
            noti.ler_feed = lambda url, timeout=20: [(h["titulo"], h["ts"]) for h in feed]
            try:
                agora = 1796191202 + 600
                um, _ = noti.coletar(agora=agora, fontes={"teste": ["x"]}, pasta=dados)
                dois, _ = noti.coletar(agora=agora, fontes={"teste": ["x"]}, pasta=dados)
            finally:
                noti.ler_feed = original
        self.assertEqual(len(um), 5)
        self.assertEqual(len(dois), 5, "a segunda coleta do dia veio vazia (o erro antigo)")
        self.assertEqual([h["titulo"] for h in um], [h["titulo"] for h in dois])


class TesteJulgamento(unittest.TestCase):

    def test_frase_que_julga_valor_e_barrada(self):
        julgam = ["O retorno foi ruim neste mês.", "O patrimônio está bom.",
                  "O BTC caiu muito.", "Sobrou pouco caixa.", "Um resultado excelente.",
                  "O volume do dia ficou alto.", "A queda foi significativa."]
        aceitas, fora = prot.conferir_julgamento(julgam)
        self.assertEqual(aceitas, [], f"passou julgamento: {aceitas}")
        self.assertEqual(len(fora), len(julgam))

    def test_fato_com_numero_passa(self):
        fatos = ["O patrimônio é de 1020.00 USDT.",
                 "O BTC está 16.47% abaixo da média de 200 dias.",
                 "A variação de 7 dias foi de -2.30%.",
                 "A regra manda comprar quando o preço cruza a média para cima.",
                 "Enquanto o preço não cruzar a média, o bot fica em dinheiro.",
                 "As manchetes de hoje falam de juros e de regulação."]
        aceitas, fora = prot.conferir_julgamento(fatos)
        self.assertEqual(len(aceitas), len(fatos), f"fato foi barrado como julgamento: {fora}")

    def test_relatorio_com_julgamento_cai_no_sem_ia(self):
        from agente import relatorio as rel
        resposta = json.dumps({"linhas": [
            "A carteira está toda em USDT.",
            "O retorno desde o início foi ruim.",
            "O BTC caiu muito nos últimos dias.",
            "O volume está baixo.",
            "O resultado do mês é excelente.",
            "Sobrou pouco caixa para operar."]}, ensure_ascii=False)
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            with OllamaFalso([resposta]) as servidor:
                r = rel.rodar("papel", caixa.pasta, leitura=LeituraFalsa(),
                              config=config(servidor.url), enviar=False, colher_noticias=False)
        self.assertEqual(r["origem"], "sem IA", r["linhas"])
        for palavra in ("ruim", "muito", "baixo", "excelente", "pouco"):
            self.assertNotIn(palavra, r["texto"].lower())

    def test_motivo_que_julga_valor_e_cortado(self):
        m = {"moedas": [{"simbolo": "BTC/USDT", "preco": 60000.0, "variacao_7d_pct": -2.3}]}
        opinioes = [{"moeda": "BTC/USDT", "acao": "esperar", "confianca": 0.5, "manchetes": [],
                     "motivos": ["variação de 7 dias de -2.3%", "o preço está muito baixo"]}]
        limpas = prot.limpar_motivos(opinioes, m)
        self.assertEqual(limpas[0]["motivos"], ["variação de 7 dias de -2.3%"])
        self.assertEqual(len(limpas[0]["motivos_descartados"]), 1)


if __name__ == "__main__":
    unittest.main()
