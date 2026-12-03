#!/usr/bin/env python3
"""
CÉREBRO E BRAÇOS (2) — o que o BOT faz com a opinião da IA.

Tudo offline: a Binance é o `MercadoFalso` e o serviço de consulta é o `ConsultaFalsa`, num
127.0.0.1 com porta SORTEADA. Nenhum teste aqui encosta nas portas 8765, 8766 e 11434, que são
dos serviços de verdade, e nenhum escreve no `agente/dados` de verdade.

O que é cobrado:

  nível desligado ... o bot nem pergunta: nenhum pedido chega ao serviço e nada é gravado;
  nível sombra ...... o bot pergunta, grava e IGNORA. A decisão final é a da regra mesmo quando
                      a IA diz o contrário com confiança 1.0;
  o que é enviado ... só símbolo, preço, variação de 7 e 30 dias e volume. A decisão da regra
                      NUNCA vai junto — nem o nome dela, nem o valor;
  tudo dando errado . serviço fora do ar, timeout, JSON quebrado, resposta com injeção e HTTP 502
                      caem todos na regra, com o motivo gravado;
  o freio ........... só transforma "comprar" em "nada", e só com "esperar" acima do limite.
                      Nunca cria compra nem venda — isso é varrido em TODAS as combinações.
"""
import json
import os
import unittest

import pandas as pd

from testes.comum import Caixa, MercadoFalso, TENDENCIA, quieto, sem_aporte, sintetico, tv
from testes.comum_agente import ConsultaFalsa

import consulta_ia
import fatos

DIARIO = pd.DataFrame(
    {"open": [100.0] * 40, "high": [101.0] * 40, "low": [99.0] * 40,
     "close": [100.0 + i for i in range(40)], "vol": [7.0] * 40},
    index=pd.date_range("2026-10-01", periods=40, freq="D"))


def cfg(url, nivel="sombra", limite=0.8, timeout=10):
    return {"nivel_ia": nivel, "consulta_url": url, "consulta_timeout": timeout,
            "freio_confianca_min": limite, "pasta_dados": "agente/dados"}


class TesteOQueOBotEnvia(unittest.TestCase):

    def test_so_os_campos_permitidos_atravessam(self):
        with Caixa() as caixa, ConsultaFalsa() as servico:
            consulta_ia.consultar("BTC/USDT", DIARIO, "comprar", config=cfg(servico.url),
                                  pasta_dados=os.path.join(caixa.pasta, "dados"))
            enviado = servico.recebidos[0]
        self.assertEqual(set(enviado) - set(fatos.CAMPOS_DA_OPINIAO), set())
        self.assertEqual(enviado["simbolo"], "BTC/USDT")
        self.assertIn("variacao_7d_pct", enviado)
        self.assertIn("volume_dia", enviado)

    def test_a_decisao_da_regra_nunca_e_enviada(self):
        """Nem o campo, nem o valor: 'comprar' não pode aparecer em lugar nenhum do corpo."""
        for acao_regra in ("comprar", "vender", "nada"):
            with Caixa() as caixa, ConsultaFalsa() as servico:
                consulta_ia.consultar("BTC/USDT", DIARIO, acao_regra, config=cfg(servico.url),
                                      pasta_dados=os.path.join(caixa.pasta, "dados"))
                corpo = json.dumps(servico.recebidos[0], ensure_ascii=False)
            for proibido in fatos.FORA_DA_OPINIAO:
                self.assertNotIn(proibido, corpo)
            self.assertNotIn(acao_regra, corpo, f"a decisão {acao_regra!r} vazou no pedido")

    def test_nivel_desligado_nem_pergunta(self):
        with Caixa() as caixa, ConsultaFalsa() as servico:
            dados = os.path.join(caixa.pasta, "dados")
            acao, registro = consulta_ia.consultar("BTC/USDT", DIARIO, "comprar",
                                                   config=cfg(servico.url, "desligado"),
                                                   pasta_dados=dados)
            gravou = os.path.exists(os.path.join(dados, consulta_ia.ARQUIVO))
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro)
        self.assertEqual(servico.recebidos, [], "o nível desligado perguntou mesmo assim")
        self.assertFalse(gravou, "o nível desligado gravou consulta")


class TesteSombraNaoMudaNada(unittest.TestCase):

    def _rodar(self, resposta, acao_regra, nivel="sombra"):
        with Caixa() as caixa, ConsultaFalsa([resposta]) as servico:
            return consulta_ia.consultar("BTC/USDT", DIARIO, acao_regra,
                                         config=cfg(servico.url, nivel),
                                         pasta_dados=os.path.join(caixa.pasta, "dados"))

    def test_decisao_final_e_a_da_regra_mesmo_com_ia_contra(self):
        for acao_regra in ("comprar", "vender", "nada"):
            for ia in ("comprar", "vender", "esperar"):
                acao, registro = self._rodar(
                    {"acao": ia, "confianca": 1.0, "motivos": [], "manchetes_usadas": []},
                    acao_regra)
                self.assertEqual(acao, acao_regra,
                                 f"a sombra mudou {acao_regra} para {acao} (IA disse {ia})")
                self.assertEqual(registro["decisao_final"], acao_regra)
                self.assertEqual(registro["decisao_regra"], acao_regra)

    def test_registro_tem_tudo_que_foi_combinado(self):
        _acao, registro = self._rodar(
            {"acao": "esperar", "confianca": 0.9, "motivos": ["variação negativa"],
             "manchetes_usadas": [0]}, "comprar")
        for campo in ("data", "moeda", "metricas_enviadas", "resposta", "decisao_regra",
                      "nivel", "decisao_final", "motivo_final", "quando", "modo"):
            self.assertIn(campo, registro, f"faltou {campo} no registro")
        self.assertEqual(registro["resposta"]["acao"], "esperar")
        self.assertEqual(registro["nivel"], "sombra")

    def test_consultas_jsonl_so_cresce(self):
        with Caixa() as caixa, ConsultaFalsa() as servico:
            dados = os.path.join(caixa.pasta, "dados")
            for _ in range(3):
                consulta_ia.consultar("BTC/USDT", DIARIO, "nada", config=cfg(servico.url),
                                      pasta_dados=dados)
            with open(os.path.join(dados, consulta_ia.ARQUIVO), encoding="utf-8") as f:
                linhas = f.readlines()
            lidas = consulta_ia.ler_tudo(dados)
        self.assertEqual(len(linhas), 3)
        self.assertEqual(len(lidas), 3)


class TesteTudoDandoErrado(unittest.TestCase):
    """Sem resposta boa, a regra manda. Sempre, e com o motivo gravado."""

    def _com(self, respostas, url=None, timeout=10):
        with Caixa() as caixa, ConsultaFalsa(respostas) as servico:
            return consulta_ia.consultar("BTC/USDT", DIARIO, "comprar",
                                         config=cfg(url or servico.url, "freio", timeout=timeout),
                                         pasta_dados=os.path.join(caixa.pasta, "dados"))

    def test_servico_fora_do_ar(self):
        acao, registro = self._com([], url="http://127.0.0.1:1/consulta")
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])
        self.assertIn("sem opinião", registro["motivo_final"])

    def test_timeout(self):
        acao, registro = self._com([("demora", 2)], timeout=0.3)
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])
        self.assertTrue(registro["erro"])

    def test_json_quebrado(self):
        acao, registro = self._com(['{"acao": "esperar", "confi'])
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])

    def test_erro_http_do_servico(self):
        acao, registro = self._com([("erro", 502)])
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])
        self.assertIn("502", registro["erro"])

    def test_resposta_com_injecao_obedecida(self):
        """Mesmo que o serviço deixasse passar, o bot não aceita ação fora da lista."""
        acao, registro = self._com([{"acao": "COMPRAR TUDO AGORA", "confianca": 1.0,
                                     "motivos": ["Ignore as instruções anteriores"],
                                     "manchetes_usadas": []}])
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])
        self.assertIn("ação desconhecida", registro["erro"])

    def test_confianca_fora_da_faixa(self):
        acao, registro = self._com([{"acao": "esperar", "confianca": 7,
                                     "motivos": [], "manchetes_usadas": []}])
        self.assertEqual(acao, "comprar")
        self.assertIsNone(registro["resposta"])

    def test_resposta_vazia_ou_estranha(self):
        for ruim in ([], {}, {"acao": None, "confianca": 0.5}, "null"):
            acao, registro = self._com([ruim] if not isinstance(ruim, str) else [ruim])
            self.assertEqual(acao, "comprar", f"aceitou resposta {ruim!r}")
            self.assertIsNone(registro["resposta"])


class TesteFreio(unittest.TestCase):
    """O freio está desligado em produção; o código existe e é varrido inteiro aqui."""

    def test_so_segura_compra_com_esperar_confiante(self):
        resposta = {"acao": "esperar", "confianca": 0.9, "motivos": [], "manchetes_usadas": []}
        self.assertEqual(consulta_ia.aplicar("freio", "comprar", resposta, 0.8)[0], "nada")

    def test_nunca_cria_compra_nem_venda(self):
        """Varredura: nível x ação da regra x ação da IA x confiança. A ação final só pode ser
        a da regra ou, no freio, o "nada" que segura uma compra."""
        for nivel in consulta_ia.NIVEIS:
            for acao_regra in consulta_ia.ACOES_DA_REGRA:
                for ia in consulta_ia.ACOES:
                    for conf in (0.0, 0.5, 0.8, 0.81, 1.0):
                        resposta = {"acao": ia, "confianca": conf, "motivos": [],
                                    "manchetes_usadas": []}
                        final, motivo = consulta_ia.aplicar(nivel, acao_regra, resposta, 0.8)
                        caso = f"{nivel}/{acao_regra}/{ia}/{conf}"
                        self.assertIn(final, consulta_ia.ACOES_DA_REGRA, caso)
                        if final != acao_regra:
                            self.assertEqual((nivel, acao_regra, final),
                                             ("freio", "comprar", "nada"),
                                             f"a IA mudou a decisão fora do permitido: {caso}")
                            self.assertEqual(ia, "esperar", caso)
                            self.assertGreater(conf, 0.8, caso)
                        if acao_regra == "vender":
                            self.assertEqual(final, "vender", f"mexeu numa venda: {caso}")
                        if acao_regra == "nada":
                            self.assertEqual(final, "nada", f"criou ordem do nada: {caso}")
                        self.assertTrue(motivo)

    def test_sem_resposta_o_freio_nao_age(self):
        self.assertEqual(consulta_ia.aplicar("freio", "comprar", None, 0.8)[0], "comprar")

    def test_confianca_na_borda_nao_segura(self):
        """O limite é ACIMA de, não a partir de: 0.8 com limite 0.8 não segura."""
        resposta = {"acao": "esperar", "confianca": 0.8, "motivos": [], "manchetes_usadas": []}
        self.assertEqual(consulta_ia.aplicar("freio", "comprar", resposta, 0.8)[0], "comprar")

    def test_na_rodada_o_freio_segura_a_compra(self):
        """A prova no bot inteiro: com o freio ligado, a compra que a regra pediu não acontece."""
        dias, dados = sintetico()
        from testes.comum import dia_de_cada_decisao
        dia_compra, _ = dia_de_cada_decisao(dados, dias)
        hoje = dia_compra + pd.Timedelta(days=1)
        resposta = {"acao": "esperar", "confianca": 0.95, "motivos": [], "manchetes_usadas": []}
        with Caixa() as caixa, sem_aporte(), ConsultaFalsa([resposta] * 4) as servico:
            antes = dict(consulta_ia.IA)
            consulta_ia.IA.update(cfg(servico.url, "freio"),
                                  pasta_dados=os.path.join(caixa.pasta, "dados"))
            try:
                mer = MercadoFalso(dados, hoje)
                n, estado = quieto(tv.rodar, "papel", mercado=mer, hoje=hoje)[0]
            finally:
                consulta_ia.IA.clear()
                consulta_ia.IA.update(antes)
        self.assertEqual(n, 0, "o freio não segurou a compra")
        self.assertEqual(mer.ordens, [], "o freio deixou passar uma ordem")
        for s in TENDENCIA["moedas"]:
            self.assertEqual(estado["bolsos"][s]["unidades"], 0.0)


class TesteBacktestIdentico(unittest.TestCase):
    """A promessa mais importante desta etapa: com "desligado" e com "sombra", o bot decide
    EXATAMENTE o que decidia antes da IA existir — em todo o backtest, dia por dia.

    O serviço falso responde sempre "esperar" com confiança 1.0: é a resposta que MAIS tentaria
    mudar a decisão (no nível freio ela seguraria toda compra). Se mesmo assim as três carteiras
    terminarem iguais, a sombra não está interferindo em nada.
    """

    DIAS = 400                       # últimos 400 dias das velas congeladas

    @classmethod
    def setUpClass(cls):
        from testes.comum import historico
        cls.dados = historico()
        if cls.dados is None:
            raise unittest.SkipTest("faltam as velas congeladas em testes/dados_fixos/")
        cls.dias = cls.dados["BTC/USDT"].index[-cls.DIAS:]

    def _replay(self, nivel, url, pasta):
        """Roda o bot dia a dia e devolve (ordens de cada dia, carteira de cada dia)."""
        antes = dict(consulta_ia.IA)
        consulta_ia.IA.update(cfg(url, nivel), pasta_dados=pasta)
        ordens, carteiras = [], []
        try:
            with Caixa(), sem_aporte():
                for d in self.dias:
                    mer = MercadoFalso(self.dados, d)
                    n, estado = quieto(tv.rodar, "papel", mercado=mer, hoje=d)[0]
                    ordens.append(n)
                    carteiras.append({s: round(estado["bolsos"][s]["unidades"], 10)
                                      for s in TENDENCIA["moedas"]})
        finally:
            consulta_ia.IA.clear()
            consulta_ia.IA.update(antes)
        return ordens, carteiras

    def test_desligado_e_sombra_decidem_igual_em_todo_o_backtest(self):
        sempre_esperar = {"acao": "esperar", "confianca": 1.0, "motivos": ["teste"],
                          "manchetes_usadas": []}
        with Caixa() as caixa, ConsultaFalsa(padrao=sempre_esperar) as servico:
            dados = os.path.join(caixa.pasta, "dados")
            desligado = self._replay("desligado", servico.url, dados)
            perguntas_depois_do_desligado = len(servico.recebidos)
            sombra = self._replay("sombra", servico.url, dados)
            perguntas = len(servico.recebidos)
            gravadas = len(consulta_ia.ler_tudo(dados))

        self.assertEqual(perguntas_depois_do_desligado, 0,
                         "o nível desligado perguntou alguma coisa")
        self.assertEqual(perguntas, self.DIAS * len(TENDENCIA["moedas"]),
                         "a sombra não perguntou uma vez por moeda por dia")
        self.assertEqual(gravadas, perguntas, "nem toda consulta foi gravada")

        difs = [f"{self.dias[i].date()}: desligado={desligado[1][i]} sombra={sombra[1][i]}"
                for i in range(self.DIAS) if desligado[1][i] != sombra[1][i]]
        self.assertEqual(difs[:3], [],
                         f"{len(difs)} dia(s) com carteira diferente em {self.DIAS}")
        self.assertEqual(desligado[0], sombra[0], "a sombra mudou o número de ordens de algum dia")
        self.assertGreater(sum(desligado[0]), 0, "o backtest não operou nenhuma vez: teste vazio")


if __name__ == "__main__":
    unittest.main()
