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

# O CAMINHO DA CONSULTA: os módulos que o serviço de consulta carrega pra responder ao bot.
# Nenhum deles pode encostar nos arquivos do bot — nem pra ler. O cérebro recebe números por
# HTTP e lê, no máximo, o arquivo de perfil; de resto ele não sabe nem onde o bot mora.
CAMINHO_DA_CONSULTA = ("cerebro.py", "servidor.py", "perfil.py", "modelo.py", "noticias.py",
                       "protecao.py")
# pedaços de nome que denunciam alguém abrindo estado, log ou csv de ordens do bot
ARQUIVOS_DO_BOT = ("estado_tendencia", "log_tendencia", "operacoes_tendencia",
                   "ler_estado", "ler_log", "caminho_estado", "serie_patrimonio")
# e os dois módulos que SABEM onde esses arquivos ficam (e como falar com a Binance)
MODULOS_QUE_LEEM_O_BOT = ("agente.metricas", "agente.leitura", "tendencia_viva", "consulta_ia")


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

    # ------------------------------------------------- 1b) o cérebro não abre arquivo do bot
    def test_consulta_nao_menciona_arquivo_do_bot(self):
        """Nem o nome do estado, nem o do log, nem o da função que os lê."""
        achados = []
        for nome in CAMINHO_DA_CONSULTA:
            caminho = os.path.join(PASTA, nome)
            with open(caminho, encoding="utf-8") as f:
                arvore = ast.parse(f.read(), caminho)
            for no in ast.walk(arvore):
                alvos = []
                if isinstance(no, ast.Constant) and isinstance(no.value, str):
                    alvos = [no.value]
                elif isinstance(no, ast.Attribute):
                    alvos = [no.attr]
                elif isinstance(no, ast.Name):
                    alvos = [no.id]
                for alvo in alvos:
                    # a docstring que EXPLICA a proibição não conta: ela não abre arquivo nenhum
                    if isinstance(no, ast.Constant) and alvo.count("\n") > 2:
                        continue
                    for proibido in ARQUIVOS_DO_BOT:
                        if proibido in alvo:
                            achados.append(f"{nome}:{no.lineno} {proibido}")
        self.assertEqual(achados, [], "o caminho da consulta fala em arquivo do bot")

    def test_consulta_nao_importa_quem_le_o_bot(self):
        """O cérebro recebe números por HTTP: ele não precisa (e não pode) ler o estado."""
        achados = []
        for nome in CAMINHO_DA_CONSULTA:
            caminho = os.path.join(PASTA, nome)
            with open(caminho, encoding="utf-8") as f:
                arvore = ast.parse(f.read(), caminho)
            for no in ast.walk(arvore):
                if isinstance(no, ast.Import):
                    modulos = [a.name for a in no.names]
                elif isinstance(no, ast.ImportFrom):
                    modulos = [f"{no.module or ''}.{a.name}" for a in no.names] + [no.module or ""]
                else:
                    continue
                for m in modulos:
                    for proibido in MODULOS_QUE_LEEM_O_BOT:
                        if m == proibido or m.startswith(proibido + "."):
                            achados.append(f"{nome}:{no.lineno} importa {m}")
        self.assertEqual(achados, [], "o caminho da consulta importou quem lê os arquivos do bot")

    def test_so_o_perfil_abre_arquivo_fora_da_pasta_de_dados(self):
        """Quem chama open() no caminho da consulta: só o perfil.py e o noticias.py."""
        abrem = set()
        for nome in CAMINHO_DA_CONSULTA:
            caminho = os.path.join(PASTA, nome)
            with open(caminho, encoding="utf-8") as f:
                arvore = ast.parse(f.read(), caminho)
            for no in ast.walk(arvore):
                if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) \
                        and no.func.id == "open":
                    abrem.add(nome)
        self.assertEqual(abrem, {"perfil.py", "noticias.py"},
                         "alguém novo no caminho da consulta começou a abrir arquivo")

    def test_servico_de_consulta_nao_carrega_quem_le_o_bot(self):
        """A prova em tempo de execução: subir o serviço num Python limpo não importa o módulo
        que lê o estado, nem o que fala com a Binance, nem o pandas."""
        import subprocess
        import sys
        codigo = ("import sys\n"
                  "from agente import servidor, cerebro\n"
                  "proibidos = ('agente.metricas', 'agente.leitura', 'tendencia_viva',\n"
                  "             'consulta_ia', 'ccxt', 'pandas')\n"
                  "print(','.join(sorted(m for m in sys.modules if m in proibidos)))\n")
        saida = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True,
                               cwd=os.path.dirname(PASTA))
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(saida.stdout.strip(), "",
                         f"o serviço de consulta carregou: {saida.stdout.strip()}")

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
