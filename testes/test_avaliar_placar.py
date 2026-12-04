#!/usr/bin/env python3
"""
PLACAR (etapa 4) — o `avaliar` lendo o consultas.jsonl, a simulação do freio e o critério.

Tudo offline: as consultas são escritas à mão numa pasta temporária e a série de preços é um
dicionário, sem Binance nenhuma. Nenhum arquivo de dados de verdade é lido ou escrito.

O que é cobrado:

  acerto de direção ... comprar e o preço subiu = acerto; a janela de 7 e a de 30 dias;
  casos de freio ...... conta os dias em que o freio TERIA agido, mesmo em modo sombra;
  simulação ........... regra+freio contra regra pura nos mesmos dias e preços;
  critério ............ diz "atingido" ou "ainda não", e por quê — e não é atingido por acidente.
"""
import os
import unittest
from datetime import datetime, timedelta

from testes.comum import Caixa

import consulta_ia
from agente import avaliar as av


def dia(n, base="2026-01-01"):
    return (datetime.strptime(base, "%Y-%m-%d") + timedelta(days=n)).strftime("%Y-%m-%d")


def consulta(n, moeda="BTC/USDT", regra="nada", acao="esperar", confianca=0.9, preco=100.0,
             nivel="sombra", resposta=True, final=None, pid=None):
    linha = {"data": dia(n), "quando": f"{dia(n)}T00:10:00", "modo": "papel", "moeda": moeda,
             "nivel": nivel,
             "metricas_enviadas": {"simbolo": moeda, "preco": preco},
             "resposta": ({"acao": acao, "confianca": confianca, "motivos": [],
                           "manchetes_usadas": []} if resposta else None),
             "erro": None if resposta else "modelo: TimeoutError",
             "decisao_regra": regra, "decisao_final": final or regra,
             "motivo_final": "teste", "versao": 1}
    if pid:                                   # linha da v2; sem isto, é uma linha antiga
        linha["prompt_id"] = pid
        linha["versao"] = 2
    return linha


def escrever(pasta, registros):
    for r in registros:
        consulta_ia.acrescentar(r, pasta)


class TesteAcertoDeDirecao(unittest.TestCase):

    def test_comprar_com_preco_subindo_e_acerto(self):
        serie = {dia(n): 100.0 * (1.01 ** n) for n in range(60)}
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, [consulta(0, regra="comprar", acao="comprar")])
            r = av.avaliar(pasta_dados=dados, hoje=dia(59), series={"BTC/USDT": serie})
        self.assertEqual(r["janelas"]["7d"]["consultas_julgadas"], 1)
        self.assertEqual(r["janelas"]["7d"]["acertos"], 1)
        self.assertEqual(r["janelas"]["30d"]["acertos"], 1)

    def test_esperar_com_preco_subindo_e_erro(self):
        serie = {dia(n): 100.0 * (1.01 ** n) for n in range(60)}
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, [consulta(0, acao="esperar")])
            r = av.avaliar(pasta_dados=dados, hoje=dia(59), series={"BTC/USDT": serie})
        self.assertEqual(r["janelas"]["7d"]["acertos"], 0)

    def test_consulta_nova_demais_nao_e_julgada(self):
        serie = {dia(n): 100.0 for n in range(10)}
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, [consulta(5)])
            r = av.avaliar(pasta_dados=dados, hoje=dia(6), series={"BTC/USDT": serie})
        self.assertEqual(r["janelas"]["7d"]["consultas_julgadas"], 0)

    def test_consulta_sem_resposta_nao_entra_no_placar(self):
        serie = {dia(n): 100.0 for n in range(60)}
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, [consulta(0, resposta=False)])
            r = av.avaliar(pasta_dados=dados, hoje=dia(59), series={"BTC/USDT": serie})
        self.assertEqual(r["consultas_sem_resposta"], 1)
        self.assertEqual(r["janelas"]["7d"]["consultas_julgadas"], 0)
        self.assertEqual(r["dias_com_consulta_limpa"], 0)


class TesteCasosDeFreio(unittest.TestCase):

    def test_conta_so_o_que_o_freio_teria_segurado(self):
        registros = [
            consulta(0, regra="comprar", acao="esperar", confianca=0.9),   # caso
            consulta(1, regra="comprar", acao="esperar", confianca=0.5),   # confiança baixa
            consulta(2, regra="comprar", acao="comprar", confianca=1.0),   # IA concorda
            consulta(3, regra="vender", acao="esperar", confianca=1.0),    # venda: nunca
            consulta(4, regra="nada", acao="esperar", confianca=1.0),      # nada: nunca
        ]
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, registros)
            r = av.avaliar(pasta_dados=dados, hoje=dia(90), series={})
        self.assertEqual(r["casos_de_freio"], 1)
        self.assertEqual(r["casos_de_freio_detalhe"][0]["dia"], dia(0))
        self.assertFalse(r["casos_de_freio_detalhe"][0]["segurou_de_verdade"])

    def test_caso_em_modo_freio_aparece_como_segurado(self):
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, [consulta(0, regra="comprar", acao="esperar", confianca=0.95,
                                      nivel="freio", final="nada")])
            r = av.avaliar(pasta_dados=dados, hoje=dia(90), series={})
        self.assertTrue(r["casos_de_freio_detalhe"][0]["segurou_de_verdade"])


class TesteSimulacao(unittest.TestCase):

    def test_freio_ganha_quando_segura_compra_antes_da_queda(self):
        """Compra no dia 0 a 100 e o preço desaba: quem não comprou termina na frente."""
        precos = {dia(0): 100.0, dia(1): 50.0, dia(2): 50.0}
        registros = [consulta(0, regra="comprar", acao="esperar", confianca=0.95, preco=100.0),
                     consulta(1, regra="nada", acao="esperar", confianca=0.1, preco=50.0),
                     consulta(2, regra="vender", acao="esperar", confianca=0.1, preco=50.0)]
        sim = av.simular(registros, {"BTC/USDT": precos}, limite=0.8, taxa=0.0)
        self.assertTrue(sim["vale"])
        self.assertAlmostEqual(sim["regra_pura"], 50.0, places=2)
        self.assertAlmostEqual(sim["regra_mais_freio"], 100.0, places=2)
        self.assertTrue(sim["freio_nao_ficou_pior"])
        self.assertEqual(sim["por_moeda"]["BTC/USDT"]["compras_seguradas"], 1)

    def test_freio_perde_quando_segura_compra_antes_da_alta(self):
        precos = {dia(0): 100.0, dia(1): 200.0, dia(2): 200.0}
        registros = [consulta(0, regra="comprar", acao="esperar", confianca=0.95, preco=100.0),
                     consulta(1, regra="nada", acao="comprar", confianca=0.1, preco=200.0),
                     consulta(2, regra="vender", acao="esperar", confianca=0.1, preco=200.0)]
        sim = av.simular(registros, {"BTC/USDT": precos}, limite=0.8, taxa=0.0)
        self.assertAlmostEqual(sim["regra_pura"], 200.0, places=2)
        self.assertAlmostEqual(sim["regra_mais_freio"], 100.0, places=2)
        self.assertFalse(sim["freio_nao_ficou_pior"])

    def test_sem_caso_de_freio_as_duas_simulacoes_sao_iguais(self):
        precos = {dia(n): 100.0 + n for n in range(5)}
        registros = [consulta(0, regra="comprar", acao="comprar", confianca=1.0, preco=100.0),
                     consulta(3, regra="vender", acao="vender", confianca=1.0, preco=103.0)]
        sim = av.simular(registros, {"BTC/USDT": precos}, limite=0.8, taxa=0.001)
        self.assertEqual(sim["regra_pura"], sim["regra_mais_freio"])
        self.assertTrue(sim["freio_nao_ficou_pior"])

    def test_freio_nunca_mexe_em_venda(self):
        """A IA dizendo "esperar" com confiança 1.0 num dia de venda não segura a venda."""
        precos = {dia(0): 100.0, dia(1): 100.0}
        registros = [consulta(0, regra="comprar", acao="comprar", confianca=1.0, preco=100.0),
                     consulta(1, regra="vender", acao="esperar", confianca=1.0, preco=100.0)]
        sim = av.simular(registros, {"BTC/USDT": precos}, limite=0.8, taxa=0.0)
        self.assertEqual(sim["por_moeda"]["BTC/USDT"]["ordens_regra_pura"],
                         sim["por_moeda"]["BTC/USDT"]["ordens_com_freio"])
        self.assertEqual(sim["regra_pura"], sim["regra_mais_freio"])


class TesteCriterio(unittest.TestCase):

    def _resultado(self, registros, series=None, hoje=None):
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, registros)
            return av.avaliar(pasta_dados=dados, hoje=hoje or dia(400), series=series or {})

    def test_sem_dados_o_criterio_nao_e_atingido(self):
        r = self._resultado([])
        self.assertFalse(r["criterio"]["atingido"])
        self.assertEqual(len(r["criterio"]["itens"]), 4)
        self.assertTrue(all(not i["ok"] for i in r["criterio"]["itens"]))

    def test_historico_longo_mas_sem_caso_de_freio_nao_atinge(self):
        precos = {dia(n): 100.0 for n in range(400)}
        registros = [consulta(n, regra="nada", acao="comprar", confianca=0.1, preco=100.0)
                     for n in range(200)]
        r = self._resultado(registros, {"BTC/USDT": precos})
        self.assertGreaterEqual(r["dias_de_historico"], av.DIAS_DE_HISTORICO)
        self.assertEqual(r["casos_de_freio"], 0)
        self.assertFalse(r["criterio"]["atingido"])
        casos = next(i for i in r["criterio"]["itens"] if "casos de freio" in i["nome"])
        self.assertFalse(casos["ok"], casos)

    def test_criterio_atingido_quando_tudo_bate(self):
        """Histórico de 200 dias, 5 compras seguradas e o preço desabando depois de cada uma."""
        precos, registros = {}, []
        preco = 100.0
        for n in range(200):
            precos[dia(n)] = preco
            if n % 40 == 0 and n < 200:                # 5 compras, cada uma seguida de queda
                registros.append(consulta(n, regra="comprar", acao="esperar", confianca=0.95,
                                          preco=preco))
                preco *= 0.7
            else:
                registros.append(consulta(n, regra="nada", acao="esperar", confianca=0.1,
                                          preco=preco))
        r = self._resultado(registros, {"BTC/USDT": precos})
        self.assertEqual(r["casos_de_freio"], 5)
        self.assertTrue(r["simulacao"]["freio_nao_ficou_pior"], r["simulacao"])
        self.assertTrue(r["criterio"]["atingido"],
                        [i for i in r["criterio"]["itens"] if not i["ok"]])
        self.assertIn("CRITÉRIO ATINGIDO", "\n".join(av.texto(r)))

    def test_texto_diz_ainda_nao_e_por_que(self):
        linhas = "\n".join(av.texto(self._resultado([consulta(0)])))
        self.assertIn("AINDA NÃO", linhas)
        self.assertIn("falta:", linhas)
        self.assertIn("CRITERIO.md", linhas)

    def test_numeros_do_criterio_sao_os_escritos_no_documento(self):
        """Mexer nestes números sem mexer no CRITERIO.md é mudar a régua no meio do jogo."""
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "pesquisa", "agente", "CRITERIO.md"),
                  encoding="utf-8") as f:
            texto = f.read()
        self.assertEqual(av.DIAS_DE_HISTORICO, 180)
        self.assertEqual(av.DIAS_COM_CONSULTA, 150)
        self.assertEqual(av.CASOS_DE_FREIO, 5)
        for numero in ("180", "150", "5"):
            self.assertIn(numero, texto)


class TestePorCerebro(unittest.TestCase):
    """O placar separado por prompt_id, e o critério contando só o cérebro de agora."""

    def _resultado(self, registros, series=None, hoje=None):
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            escrever(dados, registros)
            return av.avaliar(pasta_dados=dados, hoje=hoje or dia(400), series=series or {})

    def test_linha_antiga_sem_prompt_id_vale_como_anterior(self):
        r = self._resultado([consulta(0), consulta(1)])
        self.assertEqual(r["prompt_id_atual"], av.ANTERIOR)
        self.assertEqual(list(r["prompts"]), [av.ANTERIOR])
        self.assertEqual(r["prompts"][av.ANTERIOR]["consultas"], 2)
        self.assertEqual(r["consultas_gravadas"], 2, "a linha antiga parou de ser lida")

    def test_placar_separa_os_cerebros(self):
        registros = [consulta(0), consulta(1, pid="aaaaaaaaaaaa"),
                     consulta(2, pid="bbbbbbbbbbbb"), consulta(3, pid="bbbbbbbbbbbb")]
        r = self._resultado(registros)
        self.assertEqual(set(r["prompts"]), {av.ANTERIOR, "aaaaaaaaaaaa", "bbbbbbbbbbbb"})
        self.assertEqual(r["prompt_id_atual"], "bbbbbbbbbbbb")
        self.assertEqual(r["prompts"]["bbbbbbbbbbbb"]["consultas"], 2)
        self.assertTrue(r["prompts"]["bbbbbbbbbbbb"]["atual"])
        self.assertFalse(r["prompts"]["aaaaaaaaaaaa"]["atual"])
        self.assertEqual(r["consultas_do_prompt_atual"], 2)

    def test_trocar_de_cerebro_recomeca_a_contagem(self):
        """200 dias de um cérebro e 2 dias do novo: o critério volta a zero."""
        precos, velhos = {}, []
        preco = 100.0
        for n in range(200):
            precos[dia(n)] = preco
            if n % 40 == 0:
                velhos.append(consulta(n, regra="comprar", acao="esperar", confianca=0.95,
                                       preco=preco, pid="aaaaaaaaaaaa"))
                preco *= 0.7
            else:
                velhos.append(consulta(n, regra="nada", acao="esperar", confianca=0.1,
                                       preco=preco, pid="aaaaaaaaaaaa"))
        antes = self._resultado(velhos, {"BTC/USDT": precos})
        self.assertTrue(antes["criterio"]["atingido"], "o caso de controle não atinge o critério")

        precos[dia(200)] = preco
        precos[dia(201)] = preco
        novos = velhos + [consulta(200, preco=preco, pid="bbbbbbbbbbbb"),
                          consulta(201, preco=preco, pid="bbbbbbbbbbbb")]
        depois = self._resultado(novos, {"BTC/USDT": precos})
        self.assertEqual(depois["prompt_id_atual"], "bbbbbbbbbbbb")
        self.assertFalse(depois["criterio"]["atingido"],
                         "trocar o cérebro não recomeçou a contagem")
        self.assertEqual(depois["casos_de_freio"], 0, "contou caso de freio do cérebro velho")
        self.assertEqual(depois["dias_com_consulta_limpa"], 2)
        # e o histórico do cérebro velho continua visível no placar
        self.assertEqual(depois["prompts"]["aaaaaaaaaaaa"]["consultas"], 200)
        texto = "\n".join(av.texto(depois))
        self.assertIn("bbbbbbbbbbbb", texto)
        self.assertIn("aaaaaaaaaaaa", texto)
        self.assertIn("Só elas contam pro critério", texto)


if __name__ == "__main__":
    unittest.main()
