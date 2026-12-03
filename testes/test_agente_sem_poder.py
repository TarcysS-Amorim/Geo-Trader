#!/usr/bin/env python3
"""
AGENTE (2) — o agente não tem como mandar ordem, e este teste quebra se um dia tiver.

A ideia é simples: num projeto que mexe com dinheiro, a promessa "o agente só analisa" não pode
viver só no README. Ela é verificada aqui de três jeitos:

  1. LEITURA DO CÓDIGO — o `ast` abre cada arquivo de agente/ e olha o que ele importa e quais
     atributos ele usa. Importar `Mercado`, `credenciais`, `ler_pem`, `executar_compra`,
     `executar_venda`, `gravar_estado` ou tocar em `create_order`/`apiKey`/`BINANCE_*` reprova;
  2. OBJETOS CARREGADOS — depois de importar o pacote, nenhum módulo pode ter, no seu espaço de
     nomes, um objeto chamado como as funções que mandam ordem;
  3. COMPORTAMENTO — com tudo dando errado (Ollama fora, internet fora, ntfy fora), rodar o
     relatório e uma consulta não pode mudar um byte do estado do bot.

Se amanhã alguém "só pra testar" importar o Mercado dentro do agente, este teste cai.
"""
import ast
import hashlib
import io
import json
import os
import unittest
from contextlib import redirect_stdout

from testes.comum_agente import LeituraFalsa
from testes.comum import Caixa
from testes.test_agente_protecao import estado_de_mentira

import agente

PASTA = os.path.dirname(os.path.abspath(agente.__file__))

# nomes que, se importados pelo agente, lhe dariam poder de mexer em dinheiro
PROIBIDO_IMPORTAR = {
    "Mercado",               # sabe comprar e vender
    "credenciais", "ler_pem",  # leem chave e .pem
    "executar_compra", "executar_venda", "parar_tudo", "aportar",
    "gravar_estado", "anotar_ordem", "rodar",   # escrevem estado/ordem do bot
    "teste_ordem",
    "ccxt.pro", "ccxtpro",
}
# trechos que não podem aparecer em lugar nenhum do código do agente
PROIBIDO_NO_TEXTO = [
    "create_order", "create_market_buy", "create_market_sell", "cancel_order",
    "fetch_balance", "sapi_get", "privateGet", "privatePost",
    "apiKey", "BINANCE_KEY", "BINANCE_SECRET", "BINANCE_PEM", "BOT_CONFIRMO_RISCO",
    "load_pem_private_key", ".env",
]
ARQUIVOS = sorted(os.path.join(PASTA, n) for n in os.listdir(PASTA) if n.endswith(".py"))


class TesteAgenteSemPoder(unittest.TestCase):

    def test_tem_arquivos_pra_conferir(self):
        self.assertGreaterEqual(len(ARQUIVOS), 6, "cadê os módulos do agente?")

    # ------------------------------------------------------- 1) o que o código importa
    def test_nenhum_import_proibido(self):
        achados = []
        for arquivo in ARQUIVOS:
            with open(arquivo, encoding="utf-8") as f:
                arvore = ast.parse(f.read(), arquivo)
            for no in ast.walk(arvore):
                if isinstance(no, ast.ImportFrom):
                    for alias in no.names:
                        if alias.name in PROIBIDO_IMPORTAR:
                            achados.append(f"{os.path.basename(arquivo)}:{no.lineno} "
                                           f"from {no.module} import {alias.name}")
                elif isinstance(no, ast.Import):
                    for alias in no.names:
                        if alias.name in PROIBIDO_IMPORTAR:
                            achados.append(f"{os.path.basename(arquivo)}:{no.lineno} "
                                           f"import {alias.name}")
        self.assertEqual(achados, [], "o agente importou algo que mexe em dinheiro")

    def test_nenhum_atributo_de_ordem_no_codigo(self):
        achados = []
        for arquivo in ARQUIVOS:
            with open(arquivo, encoding="utf-8") as f:
                texto = f.read()
            # o próprio texto deste teste e os comentários que EXPLICAM a proibição não contam:
            # por isso olhamos só o código, com os comentários e docstrings já fora
            arvore = ast.parse(texto, arquivo)
            for no in ast.walk(arvore):
                if isinstance(no, ast.Expr) and isinstance(no.value, ast.Constant):
                    continue                                   # docstring solta
                if isinstance(no, ast.Attribute) and no.attr in PROIBIDO_NO_TEXTO:
                    achados.append(f"{os.path.basename(arquivo)}:{no.lineno} .{no.attr}")
                if isinstance(no, ast.Name) and no.id in PROIBIDO_NO_TEXTO:
                    achados.append(f"{os.path.basename(arquivo)}:{no.lineno} {no.id}")
                if isinstance(no, ast.Constant) and isinstance(no.value, str):
                    pai_docstring = no.value.count("\n") > 2
                    if not pai_docstring:
                        for proibido in ("BINANCE_KEY", "BINANCE_SECRET", "BINANCE_PEM",
                                         "BOT_CONFIRMO_RISCO", "apiKey"):
                            if proibido in no.value:
                                achados.append(f"{os.path.basename(arquivo)}:{no.lineno} "
                                               f"texto com {proibido}")
        self.assertEqual(achados, [], "o agente mexe com credencial ou com rota privada")

    # ------------------------------------------------------- 2) o que está carregado na memória
    def test_modulos_carregados_nao_tem_funcao_de_ordem(self):
        import importlib
        proibidos = {"comprar", "vender", "executar_compra", "executar_venda", "credenciais",
                     "ler_pem", "gravar_estado", "Mercado"}
        achados = []
        for arquivo in ARQUIVOS:
            nome = os.path.basename(arquivo)[:-3]
            if nome == "__main__":
                continue
            modulo = importlib.import_module(f"agente.{nome}")
            for atributo in dir(modulo):
                if atributo in proibidos:
                    achados.append(f"agente.{nome}.{atributo}")
        self.assertEqual(achados, [], "sobrou função de ordem no espaço de nomes do agente")

    def test_leitura_nao_sabe_comprar(self):
        from agente.leitura import Leitura
        leitura = Leitura(exchange=object())
        for proibido in ("comprar", "vender", "create_order", "saldo_livre", "minimo"):
            self.assertFalse(hasattr(leitura, proibido),
                             f"a Leitura ganhou um método {proibido}")

    # ------------------------------------------------------- 3) tudo dando errado
    def _impressao_digital(self, pasta):
        """Resumo de tudo que o bot grava, pra provar que nada foi tocado."""
        digital = {}
        for nome in sorted(os.listdir(pasta)):
            caminho = os.path.join(pasta, nome)
            if os.path.isfile(caminho):
                with open(caminho, "rb") as f:
                    digital[nome] = hashlib.sha256(f.read()).hexdigest()
        return digital

    def test_tudo_fora_do_ar_nao_mexe_no_estado(self):
        from agente import cerebro
        from agente import relatorio as rel
        morto = {"modelo": "nao-existe", "url": "http://127.0.0.1:1",   # porta fechada de propósito
                 "timeout_s": 2, "num_thread": 1, "num_ctx": 1024,
                 "keep_alive": "0", "max_manchetes": 5}
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            antes = self._impressao_digital(caixa.pasta)

            with redirect_stdout(io.StringIO()):
                r = rel.rodar("papel", caixa.pasta, leitura=LeituraFalsa(), config=morto,
                              enviar=True, colher_noticias=False,
                              avisador=_AvisadorMorto())
                resposta, _detalhes, erro = cerebro.consultar(
                    {"moeda": "BTC/USDT", "preco": 60000.0}, manchetes=[], config=morto)
            depois = self._impressao_digital(caixa.pasta)

        self.assertEqual(antes, depois, "o agente mexeu em arquivo do bot com tudo fora do ar")
        self.assertEqual(r["origem"], "sem IA")
        self.assertGreaterEqual(len(r["linhas"]), 3, "o relatório sem IA ficou vazio")
        self.assertFalse(r["enviado"])
        self.assertIsNone(resposta, "inventou uma opinião sem resposta do modelo")
        self.assertIn("modelo:", erro)

    def test_estado_e_aberto_so_pra_leitura(self):
        """Prova direta: com o arquivo de estado somente-leitura, tudo continua funcionando."""
        from agente import metricas as met
        with Caixa() as caixa:
            estado_de_mentira(caixa.pasta)
            arquivo = os.path.join(caixa.pasta, "estado_tendencia_papel.json")
            os.chmod(arquivo, 0o444)
            try:
                m, _ = met.calcular("papel", caixa.pasta, LeituraFalsa())
            finally:
                os.chmod(arquivo, 0o644)
        self.assertEqual(m["patrimonio"], 1020.0)

    def test_consultas_jsonl_so_acrescenta_linha(self):
        """O jsonl é histórico: o que já está escrito não pode mudar."""
        import consulta_ia
        with Caixa() as caixa:
            dados = os.path.join(caixa.pasta, "dados")
            consulta_ia.acrescentar({"data": "2026-01-01", "moeda": "BTC/USDT"}, dados)
            with open(consulta_ia.caminho(dados), encoding="utf-8") as f:
                primeira = f.readline()
            consulta_ia.acrescentar({"data": "2026-01-02", "moeda": "BTC/USDT"}, dados)
            with open(consulta_ia.caminho(dados), encoding="utf-8") as f:
                linhas = f.readlines()
        self.assertEqual(len(linhas), 2)
        self.assertEqual(linhas[0], primeira, "a primeira linha do consultas.jsonl foi reescrita")
        self.assertEqual(json.loads(linhas[1])["data"], "2026-01-02")


class _AvisadorMorto:
    """Um ntfy que não existe: todo envio devolve False, como o avisos.py faz de verdade."""
    enviados = 0
    falhas = 1

    def relatorio(self, texto, titulo=None):
        return False


if __name__ == "__main__":
    unittest.main()
