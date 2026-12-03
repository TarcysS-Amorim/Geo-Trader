#!/usr/bin/env python3
"""
AGENTE (4) — os ajustes da sombra v2.

Quatro coisas, todas offline:

  1. o que a IA VÊ pra opinar: preço, variação de 7 e 30 dias, volume e manchetes. A média de
     200 dias, a distância até ela e a decisão da regra NÃO podem entrar no prompt — se entrarem,
     a opinião vira eco da regra e o placar do modo sombra não mede nada;
  2. a v1 das opiniões (`sombra_v1.jsonl`) é ignorada pelo `avaliar`;
  3. rodar duas vezes no mesmo dia continua achando as manchetes do dia (foi o erro do
     "sem manchetes hoje" num dia com 28 manchetes);
  4. linha que julga valor ("pouco", "muito", "bom", "ruim") não vira relatório nem motivo.
"""
import json
import os
import unittest

from testes.comum import Caixa
from testes.comum_agente import LeituraFalsa, OllamaFalso, resposta_sombra
from testes.test_agente_protecao import config, estado_de_mentira

from agente import metricas as met
from agente import noticias as noti
from agente import protecao as prot
from agente import sombra as sb


class TesteOQueAIaVe(unittest.TestCase):

    def _metricas(self, pasta):
        return met.calcular("papel", pasta, LeituraFalsa())[0]

    def test_recorte_tem_so_os_campos_permitidos(self):
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            m = self._metricas(caixa.pasta)
        recorte = met.para_opiniao(m)
        self.assertEqual(set(recorte) - {"data", "moeda_base", "moedas"}, set())
        for moeda in recorte["moedas"]:
            self.assertEqual(set(moeda) - set(met.CAMPOS_DA_OPINIAO), set())
            self.assertIn("preco", moeda)
            self.assertIn("variacao_7d_pct", moeda)
            self.assertIn("variacao_30d_pct", moeda)
            self.assertIn("volume_dia", moeda)

    def test_metricas_completas_continuam_com_a_media(self):
        """O recorte é só pra IA: o relatório e o painel continuam vendo tudo."""
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            m = self._metricas(caixa.pasta)
        self.assertIn("media200", m["moedas"][0])
        self.assertIn("distancia_pct", m["moedas"][0])
        self.assertIn("decisao_hoje", m["moedas"][0])

    def test_prompt_da_sombra_nao_leva_a_regra(self):
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            m = self._metricas(caixa.pasta)
            with OllamaFalso([resposta_sombra()]) as servidor:
                r = sb.rodar("papel", caixa.pasta, leitura=LeituraFalsa(),
                             config=config(servidor.url), colher_noticias=False,
                             pasta_dados=os.path.join(caixa.pasta, "dados"))
                prompt = servidor.prompts[0]
        self.assertTrue(r["gravado"], r.get("motivo"))
        for proibido in met.FORA_DA_OPINIAO:
            self.assertNotIn(proibido, prompt, f"a IA recebeu {proibido} no prompt")
        for moeda in m["moedas"]:                       # os NÚMEROS da regra também não entram
            self.assertNotIn(f"{moeda['media200']:.2f}", prompt)
            self.assertNotIn(f"{moeda['distancia_pct']:.2f}", prompt)
        self.assertIn("preco", prompt)
        self.assertIn("variacao_7d_pct", prompt)

    def test_linha_gravada_guarda_o_que_foi_enviado(self):
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            with OllamaFalso([resposta_sombra()]) as servidor:
                r = sb.rodar("papel", caixa.pasta, leitura=LeituraFalsa(),
                             config=config(servidor.url), colher_noticias=False,
                             pasta_dados=os.path.join(caixa.pasta, "dados"))
        linha = r["linha"]
        self.assertEqual(linha["versao"], 2)
        for moeda in linha["metricas_enviadas"]["moedas"]:
            self.assertEqual(set(moeda) - set(met.CAMPOS_DA_OPINIAO), set())
        self.assertIn("media200", linha["mercado"]["BTC/USDT"])   # o retrato do dia é só registro


class TesteV1Ignorada(unittest.TestCase):

    def test_avaliar_nao_le_o_arquivo_da_v1(self):
        from agente import avaliar as av
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            os.makedirs(dados)
            with open(os.path.join(dados, sb.ARQUIVO_V1), "w", encoding="utf-8") as f:
                f.write(json.dumps({"dia": "2026-11-01", "opinioes": [
                    {"moeda": "BTC/USDT", "acao": "comprar", "confianca": 1.0}]}) + "\n")
            self.assertEqual(sb.ler_tudo(dados), [])
            r = av.avaliar(pasta_dados=dados, hoje="2026-12-31", series={})
        self.assertEqual(r["opinioes_gravadas"], 0, "o avaliar leu a v1")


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
